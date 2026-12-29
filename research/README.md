# RisTIE · Prediksi daya turbin angin

Turbin memiliki daya nominal 3.600 kW. Untuk memperkirakan daya saat operasi normal, model menerima kecepatan angin (m/s), arah (derajat) dan bulan. Kecepatan serta pasangan sinus dan kosinus untuk arah dan bulan membentuk lima fitur. Targetnya LV ActivePower dalam kW.

| Langkah | Hasil utama |
| --- | --- |
| [01 · Eksplorasi](01-exploration/README.md) | 50.530 rekaman SCADA tahun 2018 |
| [02 · Analisis](02-analysis/README.md) | Hubungan kecepatan, arah dan daya |
| [03 · Preprocessing](03-preprocessing/README.md) | 30.348 baris pelatihan, 6.188 validasi, 6.594 uji |
| [04 · Pemilihan model](04-training/README.md) | Random Forest menghasilkan RMSE validasi 94,06 kW |
| [05 · Evaluasi](05-testing/README.md) | RMSE uji 98,05 kW pada operasi normal dan 310,80 kW pada seluruh blok uji |
| [06 · Ekspor](06-export/README.md) | Pencocokan prediksi setelah konversi tiga masukan menjadi lima fitur |

![Perbandingan model pada data validasi](../docs/figures/perbandingan-model.png)

## Memeriksa hasil tanpa melatih ulang

Jalankan dari root [repositori aplikasi](../README.md) dengan Python standar.

```powershell
python research/run.py
python research/verify.py
python research/05-testing/rekap_5f.py
```

Perintah pertama menampilkan daftar tahap. Perintah kedua menghitung MAE, RMSE dan R² dari `src/grafik/uji-5f.json` dan memeriksanya terhadap [metrik acuan 5F](05-testing/results/final_metrics.csv). Jika arsip 5B tersedia di `research/.local/output/tahap5b/residual_testing.csv`, verifikasi juga membandingkan kecepatan, daya aktual, prediksi, dan bulan untuk setiap baris.

Bandingkan keluaran perintah terakhir dengan [rekap 6H](05-testing/metrik_5f.csv). R² dihitung sebelum pembulatan. Rekap ini khusus untuk data uji operasi normal. Lihat [inventaris grafik](inventaris-grafik.csv) untuk menelusuri 22 grafik pilihan dari 56 PNG asli dan [catatan reproduksi](REPRODUKSI.md) untuk hasil pemeriksaan.

## Menyiapkan data dan preprocessing

Gunakan terminal dari root repo dan lingkungan Python khusus riset. Pengujian menggunakan Python 3.12.16. [Daftar pustaka](requirements.txt) memuat versi yang dipakai untuk reproduksi 5F. Versi scikit-learn 1.10.0 sesuai dengan metadata model. Versi 1.8.0 menghasilkan RMSE 98,058852 kW dan gagal melewati pemeriksaan ekspor.

Letakkan [data sumber](data/README.md) di `research/data/T1.csv`. Perintah berikut untuk PowerShell di Windows. Bila lingkungan yang sesuai sudah tersedia, gunakan Python dari lingkungan tersebut.

```powershell
py -3.12 -m venv research/.venv
$py = ".\research\.venv\Scripts\python.exe"
& $py -m pip install -r research/requirements.txt
$env:MPLBACKEND = "Agg"
& $py research/run.py tahap1
& $py research/run.py preprocessing
```

Pembagian waktu dilakukan sebelum penyaringan. Hanya data pelatihan yang digunakan untuk menentukan ambang IQR. Periksa jumlah akhir 30.348 baris pelatihan, 6.188 validasi, dan 6.594 uji.

## Reproduksi dengan pelatihan ulang

Tahap 5B melatih konfigurasi terpilih dari awal. Jalankan rangkaian berikut hanya untuk reproduksi penuh di lingkungan riset. Pertahankan arsip model asli secara terpisah. Aplikasi menggunakan `api/model/forest-5f.gz` dan tidak memerlukan pelatihan ulang.

```powershell
& $py research/run.py tahap5b
& $py research/run.py tahap5c
& $py research/run.py tahap5def
& $py research/verify.py
& $py research/run.py tahap6
```

Jalankan berurutan dan periksa setiap hasil. Tahap 5C membutuhkan keluaran 5B, lalu 5DEF memeriksa keduanya. Tahap 6 menerima input interaktif. Ketik q untuk keluar. Untuk menampilkan grafik interaktif, hapus variabel MPLBACKEND dari sesi PowerShell.

Jalankan `python research/run.py` untuk daftar seluruh tahap. Contoh `python research/run.py tahap4d` menguji 96 konfigurasi Random Forest. Setiap pemanggilan menyalin skrip yang dipilih, preprocessing.py dan CSV ke research/.local/ agar jalur relatif pada 26 skrip asli tetap berfungsi. Hasil baru dapat menggantikan keluaran sebelumnya di folder kerja ini. Jalankan satu tahap per waktu. Grafik yang hanya ditampilkan dengan plt.show tidak disimpan otomatis.
