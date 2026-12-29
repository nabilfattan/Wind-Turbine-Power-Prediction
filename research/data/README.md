# Data SCADA turbin angin

Berk Erisen menerbitkan [Wind Turbine Scada Dataset](https://www.kaggle.com/datasets/berkerisen/wind-turbine-scada-dataset) di Kaggle. Penelitian ini menggunakan versi 3, terbit 7 Maret 2019. File T1.csv berisi 50.530 pengamatan dari satu turbin di Turki sepanjang 2018.

## Menyiapkan data

1. Unduh [versi 3 dari Kaggle](https://www.kaggle.com/datasets/berkerisen/wind-turbine-scada-dataset/versions/3) lalu ekstrak T1.csv.
2. Simpan di `research/data/T1.csv`. Git mengabaikan file ini. Biarkan nama kolom dan format waktu tetap seperti file asli.
3. Jalankan perintah berikut dari root repo di PowerShell untuk memeriksa kecocokan file dan statistik awal.

```powershell
Get-FileHash research/data/T1.csv -Algorithm SHA256
python research/01-exploration/audit.py
```

SHA-256 file CSV asli setelah ekstraksi adalah `f92c33c1cc199756b759fec251eeddc506f35d6a9e47ede034fc3e339a7c46d5`. Perubahan format baris atau encoding dapat mengubah hash.

| Kolom asli | Pemakaian |
| --- | --- |
| Date/Time | Bulan dan pembagian data berdasarkan tanggal |
| LV ActivePower (kW) | Target prediksi |
| Wind Speed (m/s) | Kecepatan angin |
| Wind Direction (°) | Arah asal angin |
| Theoretical_Power_Curve (KWh) | Acuan visual untuk analisis |

## Status lisensi

[Metadata Kaggle](https://www.kaggle.com/api/v1/datasets/view/berkerisen/wind-turbine-scada-dataset) mencantumkan `licenseName` sebagai `Unknown`. Izin distribusi ulang belum terkonfirmasi. Repo ini menyertakan grafik, ringkasan statistik dan [6.594 baris evaluasi](../../src/grafik/uji-5f.json) berisi kecepatan, daya aktual, prediksi dan bulan. Periksa izin dengan pemilik data sebelum mendistribusikan ulang atau menerbitkan dashboard.

[Panduan reproduksi penelitian](../README.md)
