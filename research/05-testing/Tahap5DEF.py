import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score

ROOT = Path(__file__).resolve().parent
RATED = 3600.0
MONTHS = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def read_split(data, name, n):
    x = np.asarray(data["X_" + name], dtype=float)
    y = np.asarray(data["y_" + name], dtype=float).ravel()
    if x.shape != (n, 5) or y.size != n:
        raise ValueError(f"{name} berbeda dari Tahap 3. X={x.shape}, y={y.shape}")
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError(f"Nilai tidak valid pada {name}")
    return x, y


def frame(model, split):
    x, y = split
    pred = model.predict(x)
    month = np.rint(np.arctan2(x[:, 3], x[:, 4]) * 6/np.pi).astype(int) % 12 + 1
    return pd.DataFrame(dict(Month=month, Wind_Speed=x[:, 0],
        Wind_Direction=np.degrees(np.arctan2(x[:, 1], x[:, 2])) % 360,
        Actual=y, Predicted=pred, Error=pred-y, Absolute_Error=np.abs(pred-y)))


def metrics(d):
    e = d.Error.to_numpy()
    ae = np.abs(e)
    mae = ae.mean()
    rmse = np.sqrt(np.mean(e**2))
    return dict(N=len(d), MAE=mae, RMSE=rmse, MBE=e.mean(),
                R2=r2_score(d.Actual, d.Predicted) if d.Actual.nunique()>1 else np.nan,
                NMAE_pct=100*mae/RATED, NRMSE_pct=100*rmse/RATED,
                P95_kW=np.percentile(ae, 95), Within100_pct=100*np.mean(ae<=100),
                SSE=np.dot(e,e))


def align_by_time(test_split, all_split):
    # 5C sudah memulihkan waktu dari T1. Gunakan Row5B untuk urutan data terfilter.
    f = ROOT / "output" / "tahap5c" / "testing_with_time.csv"
    if not f.exists():
        raise FileNotFoundError(f"Jalankan tahap5c.py untuk membuat {f}")
    ref = pd.read_csv(f, usecols=["Row5B","Time"]).sort_values("Row5B")
    x, y = test_split
    xa, ya = all_split
    if not np.array_equal(ref.Row5B.to_numpy(),np.arange(len(y))):
        raise ValueError("Row5B di hasil 5C tidak lengkap atau duplikat.")
    t = pd.DatetimeIndex(pd.to_datetime(ref.Time))
    raw = pd.read_csv(ROOT / "dataset" / "T1.csv")
    raw["Time"] = pd.to_datetime(raw["Date/Time"], format="%d %m %Y %H:%M")
    raw = raw[raw.Time.dt.day.between(17,20)].sort_values("Time")
    times = pd.DatetimeIndex(raw.Time)
    if len(times)!=len(ya) or not times.is_unique or t.hasnans or not t.is_unique:
        raise ValueError("Periksa jumlah atau keunikan timestamp T1 dan 5C.")
    pos = times.get_indexer(t)
    if (pos<0).any():
        raise ValueError("Ada waktu 5C di luar blok testing T1.")
    angle = np.deg2rad(raw["Wind Direction (°)"].to_numpy())
    month = 2*np.pi*(times.month.to_numpy()-1)/12
    features = np.column_stack([raw["Wind Speed (m/s)"],np.sin(angle),
        np.cos(angle),np.sin(month),np.cos(month)])
    power = raw["LV ActivePower (kW)"].to_numpy(dtype=float)
    target = np.maximum(power,0)
    if not np.allclose(x,features[pos],atol=1e-6,rtol=0) or not np.allclose(y,target[pos],atol=1e-6,rtol=0):
        raise ValueError("Fitur atau daya pada timestamp 5C berbeda dari testing terfilter.")
    # Gunakan fitur asli Tahap 3. Jika urutan test_all berbeda, susun ulang lewat
    # pasangan fitur dan daya dari T1 dengan pemeriksaan jumlah duplikat.
    def ordered(a,b):
        return np.allclose(a,features,atol=1e-6,rtol=0) and np.allclose(
            np.maximum(b,0),target,atol=1e-6,rtol=0)
    if not ordered(xa,ya):
        def key(a,b):
            w=pd.DataFrame(np.column_stack([a,np.maximum(b,0)])).round(6)
            w["occ"]=w.groupby(list(w.columns),sort=False).cumcount()
            return pd.MultiIndex.from_frame(w)
        order=key(xa,ya).get_indexer(key(features,target))
        if (order<0).any() or not ordered(xa[order],ya[order]):
            raise ValueError(f"test_all berbeda dari T1 pada {(order<0).sum()} kunci. Periksa preprocessing.py.")
        xa,ya=xa[order],ya[order]
    if not (np.allclose(ya,power,rtol=0,atol=1e-6) or np.allclose(ya,target,rtol=0,atol=1e-6)):
        raise ValueError("Target test_all tidak sesuai daya mentah maupun daya setelah clipping.")
    print(f"Pasangan waktu valid = {len(pos)}/{len(y)}. Di luar filter = {len(ya)-len(pos)}.")
    print(f"Target negatif test_all sebelum penyamaan = {np.sum(ya<0)}.")
    return pos, times, (xa,target), power, ya


def check_5b(test):
    prev = pd.read_csv(ROOT / "output" / "tahap5b" / "residual_testing.csv")
    if len(prev) != len(test):
        raise ValueError("Jumlah baris 5B berbeda. Periksa residual_testing.csv.")
    for col in ["Wind_Speed", "Wind_Direction", "Month", "Actual"]:
        delta = prev[col].to_numpy() - test[col].to_numpy()
        if col == "Wind_Direction":
            delta = (delta+180)%360-180
        if not np.allclose(delta, 0, atol=1e-5):
            raise ValueError(f"Data atau urutan {col} berbeda dari 5B. Periksa preprocessing.py.")
    diff = np.max(np.abs(prev.Predicted.to_numpy()-test.Predicted.to_numpy()))
    print(f"Selisih prediksi maksimum terhadap 5B = {diff:.8f} kW")
    if not np.isfinite(diff) or diff > 1e-4:
        raise ValueError("Prediksi tidak sama dengan 5B. Periksa parameter RF, versi sklearn dan urutan training.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-show", action="store_true", help="Simpan grafik tanpa jendela.")
    args = parser.parse_args()
    os.chdir(ROOT)
    from preprocessing import prepare_dataset
    data = prepare_dataset()
    splits = {k:read_split(data,k,n) for k,n in
              [("train",30348),("val",6188),("test",6594),("test_all",6866)]}

    pos,times,aligned,power,original_y = align_by_time(splits["test"],splits["test_all"])
    # Konfigurasi 5A tetap. Tidak ada tuning atau fit pada validation/testing.
    print("Melatih ulang satu kali dengan konfigurasi 5A...")
    model = RandomForestRegressor(n_estimators=200, max_depth=None, min_samples_leaf=10,
              max_features=0.8, bootstrap=True, random_state=42, n_jobs=-1)
    model.fit(*splits["train"])
    test = frame(model, splits["test"])
    check_5b(test)
    full = frame(model, aligned)
    full["Time"] = times
    full["Raw_kW"] = power
    full["Original_test_all_kW"] = original_y
    if not np.allclose(full.Predicted.to_numpy()[pos], test.Predicted, atol=1e-4,rtol=0):
        raise ValueError("Prediksi pada sampel yang sama berbeda.")
    full["Group"] = "Excluded"
    full.loc[pos,"Group"] = "Filtered"
    excluded = full[full.Group=="Excluded"].copy()
    out = ROOT / "output" / "tahap5def"
    out.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(out / (name+".png"), dpi=170, bbox_inches="tight")
        if not args.no_show:
            plt.show(block=True)
        plt.close(fig)

    # 5D. Setiap bulan hanya mencakup blok testing tanggal 17 sampai 20.
    monthly = []
    for name,group in [("Filtered",test),("All",full)]:
        for m,part in group.groupby("Month", sort=True):
            monthly.append(dict(Group=name,Month=m,**metrics(part)))
    mon = pd.DataFrame(monthly)
    mon["SSE_pct"] = 100*mon.SSE/mon.groupby("Group").SSE.transform("sum")
    mon.to_csv(out/"monthly.csv",index=False)
    a,b = [mon[mon.Group==k].set_index("Month").reindex(range(1,13)) for k in ["Filtered","All"]]
    table = a[["N","MAE","RMSE","MBE","P95_kW","SSE_pct"]].copy()
    table["N_all"] = b.N
    table["Excluded"] = b.N-a.N.fillna(0)
    table["RMSE_all"] = b.RMSE
    print("\n=== 5D | BULANAN (metrik utama terfilter, kW) ===")
    print(table.round(2).to_string())
    for label,i in [("terendah",a.RMSE.idxmin()),("tertinggi",a.RMSE.idxmax())]:
        print(f"RMSE terfilter {label} pada {MONTHS[i-1]} = {a.RMSE.loc[i]:.2f} kW")

    # 5E. All mencakup Filtered dan Excluded, keduanya saling lepas.
    comparison = pd.DataFrame({k:metrics(g) for k,g in
                 [("Filtered",test),("Excluded",excluded),("All",full)]}).T
    comparison["N"] = comparison.N.astype(int)
    if not np.isclose(comparison.SSE.iloc[:2].sum(),comparison.loc["All","SSE"]):
        raise ValueError("Pemeriksaan total SSE gagal.")
    comparison["SSE_all_pct"] = 100*comparison.SSE/comparison.loc["All","SSE"]
    comparison.to_csv(out/"comparison.csv",index_label="Group")
    full.to_csv(out/"predictions_all.csv",index=False)
    print("\n=== 5E | TESTING TERFILTER DAN SELURUH KONDISI ===")
    print(comparison.drop(columns="SSE").round(5).to_string())
    print(f"Sebanyak {len(excluded)} sampel di luar filter ({100*len(excluded)/len(full):.2f}%) "
          f"menyumbang {comparison.loc['Excluded','SSE_all_pct']:.2f}% dari SSE seluruh testing.")

    # 5F. Hasil utama untuk estimasi daya potensial pada data terfilter.
    final = pd.DataFrame({k:metrics(v) for k,v in [
        ("Training",frame(model,splits["train"])),("Validation",frame(model,splits["val"])),
        ("Testing",test)]}).T.drop(columns="SSE")
    final["N"] = final.N.astype(int)
    final.to_csv(out/"final_metrics.csv",index_label="Dataset")
    print("\n=== 5F | RANDOM FOREST TERFILTER ===")
    print(final.round(6).to_string())
    gap = final.loc["Testing","RMSE"]-final.loc["Validation","RMSE"]
    print(f"RMSE testing dikurangi validation = {gap:+.4f} kW ({100*gap/final.loc['Validation','RMSE']:+.2f}%)")
    print("Error = prediksi dikurangi aktual. Normalisasi terhadap 3600 kW.")
    print("Daya negatif dijadikan nol untuk semua kelompok seperti pada 5B. Sampel di luar filter belum tentu gangguan.")
    print("CSV tersimpan di",out)

    teal, gold = "#126783","#cf6428"
    x=np.arange(12)
    fig,ax=plt.subplots(2,1,figsize=(12,7),sharex=True)
    ax[0].bar(x-.19,a.RMSE,.38,label="RMSE",color=teal)
    ax[0].bar(x+.19,a.MAE,.38,label="MAE",color=gold)
    ax[0].legend()
    ax[0].set(title="Testing terfilter per bulan | tanggal 17–20",ylabel="kW")
    ax[1].bar(x,a.MBE,color=np.where(a.MBE<0,teal,gold))
    ax[1].axhline(0,color="black",lw=.7)
    ax[1].set(ylabel="MBE (kW)",xlabel="Bulan 2018")
    ax[1].set_xticks(x,MONTHS)
    save(fig,"5D_monthly")

    fig,ax=plt.subplots(2,1,figsize=(12,7),sharex=True)
    ax[0].bar(x-.19,a.RMSE,.38,label="Terfilter",color=teal)
    ax[0].bar(x+.19,b.RMSE,.38,label="Semua",color=gold)
    ax[0].legend()
    ax[0].set(title="Pengaruh pemilihan sampel pada RMSE testing",ylabel="RMSE (kW)")
    ax[1].bar(x,table.Excluded,color=gold)
    ax[1].set(ylabel="Sampel di luar filter",xlabel="Bulan 2018")
    ax[1].set_xticks(x,MONTHS)
    save(fig,"5E_comparison")

    fig,axes=plt.subplots(1,3,figsize=(12,4.6))
    for ax,metric in zip(axes,["MAE","RMSE","MBE"]):
        bars=ax.bar(final.index,final[metric],color=["#93b7c5",teal,gold])
        ax.bar_label(bars,fmt="%.2f",padding=4)
        ax.set_title(metric+" (kW)")
        ax.margins(y=.23)
        ax.axhline(0,color="gray",lw=.7)
    fig.suptitle("Random Forest | evaluasi akhir pada data terfilter")
    save(fig,"5F_final")
    print("Selesai. Tiga grafik tersimpan di",out)

if __name__ == "__main__":
    main()
