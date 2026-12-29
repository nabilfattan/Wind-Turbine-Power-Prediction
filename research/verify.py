"""Cek data dashboard dan bila tersedia hasil lokal Tahap5B terhadap acuan 5F."""
import csv
import json
import math
from pathlib import Path

root=Path(__file__).resolve().parent
def read(p):
    with p.open(encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))

ref=next(x for x in read(root/'05-testing/results/final_metrics.csv') if x['Dataset']=='Testing')
rows=json.loads((root.parent/'src/grafik/uji-5f.json').read_text(encoding='utf8'))
if len(rows)!=int(ref['N']) or len(rows)!=6594:
    raise ValueError("Jumlah data uji tidak cocok.")
if any(len(row)!=4 or not all(math.isfinite(x) for x in row) for row in rows):
    raise ValueError("Periksa kolom data uji.")
def check(data, name):
    n=len(data)
    avg=sum(y for _,y,p,m in data)/n
    sse=sum((y-p)**2 for _,y,p,m in data)
    stats={'MAE':sum(abs(y-p) for _,y,p,m in data)/n,'RMSE':math.sqrt(sse/n),
           'R2':1-sse/sum((y-avg)**2 for _,y,p,m in data)}
    for key,value in stats.items():
        if abs(value-float(ref[key]))>1e-6:
            raise ValueError(f'{name} {key} berbeda, nilai {value}')
    print(name, n, stats)
check(rows,'Dashboard')
path=root/'.local/output/tahap5b/residual_testing.csv'
if path.exists():
    local=[[float(x[k]) for k in ['Wind_Speed','Actual','Predicted','Month']] for x in read(path)]
    if len(local)!=len(rows) or not all(math.isfinite(v) for r in local for v in r):
        raise ValueError('Periksa hasil 5B.')
    check(local,'5B lokal')
    if any(abs(a-b)>1e-6 for r,s in zip(local,rows) for a,b in zip(r,s)):
        raise ValueError('Baris 5B berbeda dari dashboard.')
    print('Semua baris 5B sesuai dengan dashboard.')
else:
    print('Belum membandingkan hasil lokal. Jalankan tahap5b terlebih dahulu.')
