"""Jalankan salinan skrip asli di lingkungan kerja lokal terpisah."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent
scripts = {p.stem.lower():p for p in root.glob("0?-*/*.py")
           if p.stem.lower().startswith("tahap") or p.stem=="preprocessing"}
if len(sys.argv)<2 or sys.argv[1].lower() not in scripts:
    print("python research/run.py <nama> [argumen]")
    print("Pilihan", ", ".join(sorted(scripts)))
    sys.exit(1 if len(sys.argv)>1 else 0)
source = root/"data/T1.csv"
if not source.is_file():
    sys.exit("Letakkan T1.csv di research/data/ terlebih dahulu.")
work=root/".local"
for folder in ("dataset","output/Tahap 3","output/Tahap 4"):
    (work/folder).mkdir(parents=True, exist_ok=True)
shutil.copyfile(source,work/"dataset/T1.csv")
script=scripts[sys.argv[1].lower()]
for p in {script,scripts["preprocessing"]}:
    shutil.copyfile(p,work/p.name)
env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
sys.exit(subprocess.call([sys.executable,script.name,*sys.argv[2:]],cwd=work,env=env))
