"""RisTIE. Jalankan python tahap6.py. Gunakan hanya file joblib lokal yang tepercaya."""
import argparse
import os
from pathlib import Path
import tempfile
import joblib
import numpy as np
import sklearn

ROOT = Path(__file__).resolve().parent
PATH = ROOT / "model" / "ristie_rf_5f.joblib"
FEATURES = ["Wind_Speed","Direction_Sin","Direction_Cos","Month_Sin","Month_Cos"]


def encode(speed, direction, month):
    v, d, m = np.broadcast_arrays(*[np.asarray(x, dtype=float) for x in (speed,direction,month)])
    if not all(np.isfinite(x).all() for x in (v,d,m)):
        raise ValueError("Masukkan angka yang berhingga.")
    if np.any(v<0) or np.any((d<0)|(d>360)) or np.any((m<1)|(m>12)|(m!=np.floor(m))):
        raise ValueError("Kecepatan >= 0 m/s, arah 0–360°, bulan bilangan bulat 1–12.")
    a = np.deg2rad(d%360)
    b = 2*np.pi*(m-1)/12
    return np.column_stack([x.ravel() for x in (v,np.sin(a),np.cos(a),np.sin(b),np.cos(b))])


def export():
    import pandas as pd
    from sklearn.ensemble import RandomForestRegressor
    from preprocessing import prepare_dataset
    data = prepare_dataset()
    x = np.asarray(data["X_train"],dtype=float)
    y = np.asarray(data["y_train"],dtype=float).ravel()
    xt = np.asarray(data["X_test"],dtype=float)
    yt = np.asarray(data["y_test"],dtype=float).ravel()
    ref = pd.read_csv(ROOT/"output"/"tahap5b"/"residual_testing.csv")
    if x.shape!=(30348,5) or xt.shape!=(6594,5) or len(ref)!=6594:
        raise ValueError("Jumlah sampel berbeda dari 5F. Periksa preprocessing.py dan CSV 5B.")
    manual = encode(ref.Wind_Speed,ref.Wind_Direction,ref.Month)
    if not np.allclose(manual,xt,atol=1e-6,rtol=0) or not np.allclose(yt,ref.Actual,atol=1e-6,rtol=0):
        raise ValueError("Urutan fitur atau target tidak sesuai dengan 5B.")
    print("Melatih ulang model 5F hanya pada 30.348 sampel training...")
    rf = RandomForestRegressor(n_estimators=200,max_depth=None,min_samples_leaf=10,
         max_features=0.8,bootstrap=True,random_state=42,n_jobs=-1)
    rf.fit(x,y)
    pred = rf.predict(xt)
    delta = np.max(np.abs(pred-ref.Predicted.to_numpy()))
    rmse = np.sqrt(np.mean((pred-yt)**2))
    print(f"RMSE testing = {rmse:.6f} kW | selisih maksimum dari 5B = {delta:.8f} kW")
    if not np.isfinite([delta,rmse]).all() or delta>1e-4 or abs(rmse-98.053757)>1e-4:
        raise ValueError("Prediksi berbeda dari 5F. Ekspor dibatalkan.")
    bundle = dict(model=rf,features=FEATURES,sklearn_version=sklearn.__version__,rated_kw=3600,
                  speed_range=(x[:,0].min(),x[:,0].max()),test_rmse_kw=rmse)
    PATH.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=PATH.parent,delete=False) as f:
        temp = Path(f.name)
    try:
        joblib.dump(bundle,temp,compress=3)
        saved = joblib.load(temp)
        restored = saved["model"].predict(manual)
        if not np.allclose(restored,pred,atol=1e-4,rtol=0):
            raise ValueError("Prediksi melalui tiga input setelah pemuatan ulang berbeda. Ekspor dibatalkan.")
        os.replace(temp,PATH)
    finally:
        temp.unlink(missing_ok=True)
    print("Verifikasi 6.594 prediksi melalui tiga input berhasil.")
    print("Model tersimpan di",PATH)


def main():
    os.chdir(ROOT)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rebuild",action="store_true",help="Latih ulang dan ganti model setelah verifikasi.")
    args=ap.parse_args()
    if args.rebuild or not PATH.exists():
        export()
    bundle=joblib.load(PATH)
    if bundle["features"]!=FEATURES or bundle["sklearn_version"]!=sklearn.__version__:
        raise ValueError("Versi atau fitur berbeda. Periksa environment sebelum menjalankan --rebuild.")
    lo,hi=bundle["speed_range"]
    print(f"Rentang kecepatan training {lo:.3f} sampai {hi:.3f} m/s.")
    print("Ketik q untuk keluar. Gunakan koma atau titik desimal.")
    def number(prompt):
        s=input(prompt).strip().lower()
        if s in ("q","keluar","exit"):
            raise EOFError
        return float(s.replace(",","."))
    while True:
        try:
            speed=number("\nKecepatan angin (m/s) > ")
            direction=number("Arah angin (derajat) > ")
            month=number("Bulan (1–12) > ")
            features=encode(speed,direction,month)
            if not lo<=speed<=hi:
                print("Di luar rentang training. Prediksi tidak ditampilkan.")
                continue
            kw=bundle["model"].predict(features)[0]
            print(f"Estimasi daya potensial = {kw:.2f} kW ({100*kw/bundle['rated_kw']:.2f}% dari daya nominal)")
            if 8<=speed<12:
                print("Pada testing 5C, error cenderung lebih besar di rentang 8–12 m/s.")
        except ValueError as err:
            print("Periksa input.",err)
        except (EOFError, KeyboardInterrupt):
            break


if __name__=="__main__":
    main()
