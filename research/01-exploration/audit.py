"""Audit T1 asli dan ringkasan menurut interval kecepatan."""
import sys
from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parents[1]
df = pd.read_csv(Path(sys.argv[1]) if len(sys.argv)>1 else root/"data/T1.csv")
t = pd.to_datetime(df["Date/Time"], format="%d %m %Y %H:%M").sort_values()
v, p = df["Wind Speed (m/s)"], df["LV ActivePower (kW)"]
print("Ukuran", df.shape, "rentang", t.min(), t.max())
print("Kosong", df.isna().sum().sum(), "waktu duplikat", t.duplicated().sum())
print("Slot 10 menit tanpa data", len(pd.date_range(t.min(),t.max(),freq="10min").difference(t)))
print("Daya negatif", (p<0).sum(), "daya nonpositif pada v >= 5", ((p<=0)&(v>=5)).sum())
bins = pd.cut(v, [0,3,5,8,12,15,float("inf")], right=False)
print(p.groupby(bins,observed=True).agg(["size","median","mean"]).round(2))
