"""API prediksi turbin. Jalankan dari root dengan python api/predict.py."""
from bisect import bisect_right
from functools import lru_cache
import gzip
import json
import math
from pathlib import Path
from struct import Struct
from wsgiref.simple_server import make_server

MODEL = Path(__file__).resolve().parent / "model" / "forest-5f.gz"
FLOAT = Struct("<f")
INT = Struct("<I")
NODE = Struct("<bId")


def f32(x):
    # scikit-learn mengonversi fitur masukan ke float32 sebelum menelusuri pohon.
    return FLOAT.unpack(FLOAT.pack(x))[0]


SPEEDS = tuple(f32(i / 10) for i in range(251))


@lru_cache(maxsize=1)
def forest():
    with gzip.open(MODEL, "rb") as source:
        if source.read(8) != b"WTRF5F01" or INT.unpack(source.read(4))[0] != 200:
            raise ValueError("Format model salah.")
        trees = []
        for _ in range(200):
            n = INT.unpack(source.read(4))[0]
            if not 0 < n < 100000:
                raise ValueError("Ukuran pohon salah.")
            data = source.read(n * NODE.size)
            if len(data) != n * NODE.size:
                raise ValueError("Data pohon tidak lengkap.")
            trees.append(data)
        if source.read(1):
            raise ValueError("Ada data tambahan.")
        return tuple(trees)


@lru_cache(maxsize=64)
def curve(arah, bulan):
    a = math.radians(arah)
    b = math.tau * (bulan - 1) / 12
    x = (None, f32(math.sin(a)), f32(math.cos(a)), f32(math.sin(b)), f32(math.cos(b)))
    sums = [0.0] * len(SPEEDS)
    trees = forest()
    # Arah dan bulan tetap untuk satu kurva. Bagi rentang indeks kecepatan
    # hanya ketika simpul pohon menguji kecepatan. Cabang kiri mencakup nilai sama.
    for tree in trees:
        stack = [(0, 0, len(sums))]
        while stack:
            i, lo, hi = stack.pop()
            while True:
                feature, right, value = NODE.unpack_from(tree, i * NODE.size)
                if feature == -1:
                    for k in range(lo, hi):
                        sums[k] += value
                    break
                if feature != 0:
                    i = i + 1 if x[feature] <= value else right
                    continue
                split = bisect_right(SPEEDS, value, lo, hi)
                if split == lo:
                    i = right
                else:
                    if split < hi:
                        stack.append((right, split, hi))
                    i += 1
                    hi = split
    return tuple(v / len(trees) for v in sums)


def validate(p):
    if type(p) is not dict or set(p) != {"kecepatan", "arah", "bulan"}:
        raise ValueError("Lengkapi kecepatan, arah, dan bulan.")
    v, a, m = p["kecepatan"], p["arah"], p["bulan"]
    if type(v) not in (int, float) or not 0 <= v <= 25 or v != round(v, 1):
        raise ValueError("Kecepatan harus 0–25 m/s dengan maksimal satu desimal.")
    if type(a) is not int or not 0 <= a <= 360:
        raise ValueError("Arah harus bilangan bulat 0–360°.")
    if type(m) is not int or not 1 <= m <= 12:
        raise ValueError("Bulan harus bilangan bulat 1–12.")
    return round(v * 10), a % 360, m


def predict(index, arah, bulan):
    values = curve(arah, bulan)
    power = values[index]
    return dict(kecepatan=index / 10, arah=arah, bulan=bulan, kurva=values,
                indeks=index, daya=power, persen=power / 3600 * 100)


def app(environ, start_response):
    def reply(status, payload, extra=()):
        body = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode()
        start_response(status, [("Content-Type", "application/json; charset=utf-8"),
                                ("Content-Length", str(len(body))),
                                ("Cache-Control", "no-store"), *extra])
        return [body]

    if environ["PATH_INFO"] not in ("/api/predict", "/api/predict/", "/"):
        return reply("404 Not Found", {"galat": "Alamat tidak ditemukan."})
    if environ["REQUEST_METHOD"] != "POST":
        return reply("405 Method Not Allowed", {"galat": "Gunakan POST."}, [("Allow", "POST")])
    if environ.get("CONTENT_TYPE", "").split(";")[0].strip().lower() != "application/json":
        return reply("415 Unsupported Media Type", {"galat": "Gunakan JSON."})
    try:
        size = int(environ.get("CONTENT_LENGTH") or 0)
        if size > 1024:
            return reply("413 Payload Too Large", {"galat": "Masukan terlalu panjang."})
        if size <= 0:
            raise ValueError
        data = json.loads(environ["wsgi.input"].read(size).decode("utf-8"))
    except (ValueError, RecursionError):
        return reply("400 Bad Request", {"galat": "JSON tidak valid."})
    try:
        params = validate(data)
    except ValueError as exc:
        return reply("422 Unprocessable Entity", {"galat": str(exc)})
    try:
        return reply("200 OK", predict(*params))
    except Exception:
        import logging
        logging.exception("Model 5F gagal menghitung prediksi")
        return reply("503 Service Unavailable", {"galat": "Model belum tersedia."})


if __name__ == "__main__":
    forest()
    with make_server("127.0.0.1", 8765, app) as server:
        print("API lokal aktif di http://127.0.0.1:8765/api/predict", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
