"""Bandingkan seluruh kurva dengan tabel pratinjau asli tahap 6E-2."""
import argparse
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api.predict import curve


def check(base):
    worst = 0
    for m in range(1, 13):
        data = (base / f"{m}.bin").read_bytes()
        if len(data) != 360 * 251 * 8:
            raise ValueError(f"Tabel bulan {m} tidak lengkap.")
        for a, expected in enumerate(struct.iter_unpack("<251d", data)):
            values = curve(a, m)
            error = max(abs(x - y) for x, y in zip(expected, values, strict=True))
            if not error <= 1e-8:
                raise ValueError(f"Bulan {m}, arah {a}, selisih {error} kW")
            worst = max(worst, error)
        print(f"Bulan {m} OK. Selisih maksimum sejauh ini {worst:.12g} kW", flush=True)
    print("Lulus untuk 1.084.320 titik.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    check(parser.parse_args().folder)
