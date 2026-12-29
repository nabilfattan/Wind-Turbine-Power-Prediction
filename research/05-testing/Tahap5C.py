import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from preprocessing import prepare_dataset

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
OUT = ROOT / "output" / "tahap5c"
OUT.mkdir(parents=True, exist_ok=True)
BINS = [0, 3, 5, 8, 10, 12, 15, np.inf]
REG = ["0-3", "3-5", "5-8", "8-10", "10-12", "12-15", "15+"]
SEC = "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()
MIN_N = 30  # Penanda sampel sedikit untuk grafik, tidak menghapus data
def export(name, frame):
    frame.to_csv(OUT / (name + ".csv"), index=False)

def plot(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / (name + ".png"), dpi=170, bbox_inches="tight")
    if "--no-show" not in sys.argv:
        plt.show(block=True)
    plt.close(fig)

def decode(x, y):
    v, sn, cs, sm, cm = np.asarray(x, dtype=float).T
    return pd.DataFrame(dict(Wind_Speed=v, Wind_Direction=np.degrees(np.arctan2(sn,cs))%360,
        Month=np.rint(np.arctan2(sm,cm)*6/np.pi).astype(int)%12+1,
        Actual=np.asarray(y).ravel()))

def classify(d):
    # Interval kiri tertutup. Utara mencakup 348,75 sampai 11,25 derajat.
    d["Region"] = pd.cut(d.Wind_Speed, BINS, labels=REG, right=False)
    ix = ((d.Wind_Direction + 11.25)%360 // 22.5).astype(int)
    d["Sector"] = pd.Categorical(np.array(SEC)[ix], categories=SEC, ordered=True)

def key(d):
    # Kunci untuk mencocokkan observasi dengan T1.csv tanpa menebak posisi baris.
    return pd.MultiIndex.from_arrays([d.Month.astype(int), d.Wind_Speed.round(6),
        d.Wind_Direction.round(6)%360, d.Actual.round(6)])

d = pd.read_csv(ROOT / "output" / "tahap5b" / "residual_testing.csv")
d["Row5B"] = np.arange(len(d))
data = prepare_dataset()
train = decode(data["X_train"], data["y_train"])
test = decode(data["X_test"], data["y_test"])
if len(d)!=6594 or len(train)!=30348 or len(test)!=len(d):
    raise ValueError("Periksa jumlah sampel 5B dan preprocessing.py.")
for col in test:
    delta = d[col]-test[col]
    if col=="Wind_Direction":
        delta = (delta+180)%360-180
    if not np.isfinite(delta).all() or delta.abs().max()>1e-5:
        raise ValueError("Urutan atau nilai 5B berbeda dari preprocessing.py pada "+col)
if not np.isfinite(d.Predicted).all() or not np.allclose(d.Error,d.Predicted-d.Actual,atol=1e-6):
    raise ValueError("Periksa kolom Predicted dan Error di CSV 5B.")
d["Absolute_Error"] = d.Error.abs()
d["SE"] = d.Error**2
p99 = d.Absolute_Error.quantile(.99)
d["Extreme"] = d.Absolute_Error >= p99
for frame in (d,train):
    classify(frame)
print(f"Testing N={len(d)}, RMSE={np.sqrt(d.SE.mean()):.4f} kW, P99={p99:.4f} kW")

def summary(keys):
    a = d.groupby(keys, observed=True).agg(
        N_test=("Error","size"), MAE=("Absolute_Error","mean"), MSE=("SE","mean"),
        MBE=("Error","mean"), N_extreme=("Extreme","sum"), SSE=("SE","sum"))
    a["RMSE"] = np.sqrt(a.pop("MSE"))
    a["Extreme_pct"] = 100*a.N_extreme/a.N_test
    a["SSE_pct"] = 100*a.pop("SSE")/d.SE.sum()
    a["N_train"] = train.groupby(keys, observed=True).size().reindex(a.index,fill_value=0)
    return a.reset_index()

speed, direction, cells, monthly = [summary(k) for k in [
    ["Region"],["Sector"],["Region","Sector"],["Region","Sector","Month"]]]
for name, table in [("speed",speed),("direction",direction),("cells",cells),("coverage_month",monthly)]:
    export(name,table)
    if name in ["speed","direction"]:
        print("\n",name.upper(),"| kW")
        print(table.round(2).to_string(index=False))
print("\n10 KOMBINASI DENGAN KONTRIBUSI SSE TERBESAR")
print(cells.nlargest(10,"SSE_pct").round(2).to_string(index=False))

# Pulihkan waktu dari data mentah. Jika kunci ambigu, waktu tetap kosong.
raw = pd.read_csv("dataset/T1.csv").rename(columns={"Date/Time":"Time",
    "Wind Speed (m/s)":"Wind_Speed","Wind Direction (°)":"Wind_Direction",
    "LV ActivePower (kW)":"Actual"})
raw.Time = pd.to_datetime(raw.Time, format="%d %m %Y %H:%M")
raw = raw.loc[raw.Time.dt.day.between(17,20)].copy()
raw["Month"] = raw.Time.dt.month
raw["Actual"] = raw.Actual.clip(lower=0)
times = pd.Series(raw.Time.to_numpy(), index=key(raw))
times = times[~times.index.duplicated(keep=False)]
d["Time"] = times.reindex(key(d)).to_numpy()
print(f"\nTimestamp unik {d.Time.notna().sum()}/{len(d)}. Waktu ambigu atau tidak cocok dibiarkan kosong.")
export("testing_with_time",d)

# Cakupan lokal untuk setiap sampel ekstrem, termasuk arah melintasi 360 derajat.
ext = d[d.Extreme].copy()
def local(row):
    angle = ((train.Wind_Direction-row.Wind_Direction+180)%360-180).abs()
    near = train[(angle<=11.25)&((train.Wind_Speed-row.Wind_Speed).abs()<=.5)]
    same = near[near.Month==row.Month]
    return pd.Series(dict(N_near=len(near), N_same_month=len(same),
        Median_train=near.Actual.median(),Median_same_month=same.Actual.median()))
ext = ext.join(ext.apply(local,axis=1)).sort_values("Absolute_Error",ascending=False)
export("extreme_coverage",ext)
print("\n20 ERROR TERBESAR | training dalam ±0.5 m/s dan ±11.25 derajat")
print(ext.head(20)[["Row5B","Time","Wind_Speed","Wind_Direction","Sector","Error",
    "N_near","N_same_month","Median_train","Median_same_month"]].round(2).to_string(index=False))

# Episode = sampel ekstrem dengan tanda sama dan selang tepat 10 menit.
z = ext.dropna(subset=["Time"]).sort_values("Time").copy()
new = z.Time.diff().ne(pd.Timedelta(minutes=10)) | np.sign(z.Error).diff().ne(0)
episodes = z.groupby(new.cumsum()).agg(Start=("Time","min"),End=("Time","max"),
    N=("Time","size"),MBE=("Error","mean"),Peak_abs=("Absolute_Error","max"),
    First_row=("Row5B","first"),Last_row=("Row5B","last")).reset_index(drop=True)
episodes = episodes.sort_values(["N","Peak_abs"],ascending=False)
export("episodes",episodes)
print("\nEPISODE P99 BERURUTAN | interval 10 menit dan tanda error sama")
print(episodes[episodes.N>=2].round(2).to_string(index=False))

fig, axes = plt.subplots(2,1,figsize=(12,7))
for ax,t,k,label in zip(axes,[speed,direction],["Region","Sector"],["Kecepatan angin (m/s)","Sektor angin"]):
    x = np.arange(len(t))
    ax.bar(x-.2,t.RMSE,.4,label="RMSE",color="#146B85")
    ax.bar(x+.2,t.MBE,.4,label="MBE",color="#E48337")
    ax.set_xticks(x,[f"{v}\nn={n}" for v,n in zip(t[k],t.N_test)],fontsize=8)
    ax.axhline(0,color="gray",lw=.7)
    ax.set(ylabel="kW",title=label)
    ax.legend(ncol=2)
plot(fig,"regional")

fig,axes=plt.subplots(3,1,figsize=(14,10))
for ax,col,cmap in zip(axes,["RMSE","N_test","N_train"],["YlOrRd","Blues","Greens"]):
    source = cells if col=="RMSE" else (d if col=="N_test" else train)
    if col=="RMSE":
        matrix = source.pivot(index="Region",columns="Sector",values=col)
    else:
        matrix = pd.crosstab(source.Region,source.Sector)
    values=matrix.reindex(index=REG,columns=SEC).to_numpy(dtype=float)
    if col!="RMSE":
        values=np.nan_to_num(values)
    im=ax.imshow(values,cmap=cmap,aspect="auto",vmin=0)
    ax.set_xticks(range(16),SEC)
    ax.set_yticks(range(7),REG)
    ax.set_ylabel("m/s")
    ax.set_title("RMSE (kW) | * jumlah testing < 30, kosong tanpa data" if col=="RMSE" else col)
    for i,j in np.ndindex(values.shape):
        val=values[i,j]
        if np.isfinite(val):
            star = col=="RMSE" and ((d.Region==REG[i])&(d.Sector==SEC[j])).sum()<MIN_N
            ax.text(j,i,f"{val:.0f}"+("*" if star else ""),ha="center",va="center",
                fontsize=8,color="white" if im.norm(val)>.58 else "black")
    fig.colorbar(im,ax=ax,pad=.01)
plot(fig,"heatmap")

fig, axes=plt.subplots(3,1,figsize=(12,8))
for ax,idx in zip(axes,[5742,5820,6513]):
    center=d.loc[idx,"Time"]
    if pd.isna(center):
        ax.set_title(f"Baris {idx} | waktu tidak dapat dipastikan")
        continue
    w=d[(d.Time-center).abs()<=pd.Timedelta(hours=2)].sort_values("Time").copy()
    mins=(w.Time-center).dt.total_seconds()/60
    ax.scatter(mins,w.Actual,label="Aktual",color="#146B85")
    ax.scatter(mins,w.Predicted,label="Prediksi",marker="x",color="#DA612E")
    ax.vlines(mins,w.Actual,w.Predicted,color="gray",alpha=.4)
    ax.axvline(0,color="gray",ls="--")
    ax.set(title=f"Baris 5B {idx} | {center}",ylabel="Daya (kW)",xlim=(-125,125))
    ax.legend(ncol=2,fontsize=8)
axes[-1].set_xlabel("Menit relatif terhadap sampel acuan")
plot(fig,"timeline")
print("\nHasil tersimpan di",OUT)
