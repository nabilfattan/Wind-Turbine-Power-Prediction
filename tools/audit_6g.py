"""Jalankan dari root repo setelah build. Hanya membaca file dan status Git."""
import gzip
import json
import math
from pathlib import Path
import subprocess
import sys

problems = []


def check(ok, message):
    if not ok:
        problems.append(message)


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8", "replace")


def excluded(path):
    path = Path(path.lower())
    return (path.name.endswith((".joblib", ".bin", ".pyc", ".pkl", ".pem", ".key"))
            or path.name in {"forest-5f.gz", "t1.csv"}
            or "research/.local/" in path.as_posix()
            or (path.as_posix().startswith("api/model/") and path.name != ".gitkeep")
            or (path.name.startswith(".env") and path.name != ".env.example")
            or bool(set(path.parts) & {"node_modules", ".venv", "__pycache__", "pratinjau-5f"}))


def repository():
    check(not git("rev-parse", "--show-prefix").strip(), "Jalankan dari root repo.")
    branch = git("branch", "--show-current").strip()
    print("Branch", branch)
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    for name in filter(None, names):
        check(not excluded(name) and not name.lower().startswith("dist/"),
              "Periksa file terlacak atau belum diabaikan Git: " + name)
    print("File yang sudah di-stage", len(git("diff", "--cached", "--name-only", "-z").split("\0")) - 1)
    for name in ["api/model/forest-5f.gz", "api/predict.py", "package-lock.json", "package.json"]:
        check(Path(name).is_file(), "File lokal tidak ditemukan: " + name)
    for folder in ["public", "dist"]:
        for path in Path(folder).rglob("*"):
            if path.is_file():
                check(not excluded(path.as_posix()), "Tidak boleh disajikan ke browser: " + str(path))


def build():
    files = sorted(Path("dist").rglob("*.js"))
    check(bool(files) and Path("dist/index.html").is_file(), "Build Vite belum tersedia.")
    total = 0
    for file in files:
        data = file.read_bytes()
        total += len(data)
        print(f"{file.name:38} {len(data)/1000:7.2f} kB   gzip {len(gzip.compress(data, 6))/1000:7.2f} kB")
        check(len(data) <= 500000, f"Tinjau ukuran {file.name} di atas 500 kB.")
        check(b'pratinjau-5f/' not in data, "Referensi tabel lama di " + file.name)
    print(f"Total JS semua tab sebelum kompresi {total/1000:.2f} kB")


def evaluation():
    rows = json.loads(Path("src/grafik/uji-5f.json").read_text(encoding="utf-8"))
    for row in rows:
        if len(row) != 4 or not all(type(v) in (int, float) and math.isfinite(v) for v in row):
            raise ValueError("Baris data uji tidak valid.")
    for label, group, target in [
        ("Semua", rows, (6594, 98.05, 62.16, 0.9949)),
        ("8 hingga <12", [r for r in rows if 8 <= r[0] < 12], (1796, 146.24, 110.14, 0.9343)),
    ]:
        n = len(group)
        if n == 0:
            raise ValueError("Data kosong.")
        mean = sum(r[1] for r in group) / n
        ss = sum((r[1]-r[2])**2 for r in group)
        mae = sum(abs(r[1]-r[2]) for r in group)/n
        r2 = 1 - ss/sum((r[1]-mean)**2 for r in group)
        result = (n, round(math.sqrt(ss/n), 2), round(mae, 2), round(r2, 4))
        print(label, "jumlah, RMSE, MAE, R²", result)
        check(result == target, "Metrik evaluasi berubah untuk " + label)


if __name__ == "__main__":
    for task in [repository, build, evaluation]:
        try:
            task()
        except (OSError, ValueError, TypeError, ArithmeticError, subprocess.CalledProcessError) as exc:
            problems.append(f"{task.__name__}: {exc}")
    for issue in problems:
        print("TINJAU", issue)
    if not problems:
        print("Pemeriksaan otomatis 6G lulus. Tinjau diff secara manual sebelum commit.")
    sys.exit(1 if problems else 0)
