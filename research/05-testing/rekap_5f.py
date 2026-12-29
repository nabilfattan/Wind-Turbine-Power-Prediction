"""Cetak CSV ke stdout dari data dashboard. Tidak mengubah data atau model."""
import csv
import json
import math
import sys
from pathlib import Path

source = Path(__file__).resolve().parents[2] / "src/grafik/uji-5f.json"
rows = json.loads(source.read_text(encoding="utf-8"))
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["kelompok", "n", "RMSE_kW", "MAE_kW", "R2"])
for label, group in [
    ("semua_normal", rows),
    ("v<8", [r for r in rows if r[0] < 8]),
    ("8<=v<12", [r for r in rows if 8 <= r[0] < 12]),
    ("v>=12", [r for r in rows if r[0] >= 12]),
]:
    n = len(group)
    mean = sum(r[1] for r in group) / n
    sse = sum((r[2]-r[1])**2 for r in group)
    sst = sum((r[1]-mean)**2 for r in group)
    mae = sum(abs(r[2]-r[1]) for r in group) / n
    out.writerow([label, n, f"{math.sqrt(sse/n):.6f}", f"{mae:.6f}",
                  f"{1-sse/sst:.6f}" if sst else "NA"])
