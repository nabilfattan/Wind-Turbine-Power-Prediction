# Prediksi Daya Turbin Angin

Aplikasi ini memakai Random Forest 5F untuk memperkirakan daya turbin saat beroperasi normal. Hasil ditampilkan dalam kilowatt (kW), persentase terhadap daya nominal 3.600 kW, dan kurva daya berisi 251 titik.

## Menggunakan aplikasi

Pada tab **Prediksi**, isi kecepatan angin (0–25 m/s, maksimal satu desimal), arah asal angin (bilangan bulat 0–360°), dan bulan. Turbin 3D langsung mengikuti kecepatan dan arah yang valid. Klik **Prediksi daya** untuk memperbarui angka dan kurva bersama-sama. Jika permintaan gagal, aplikasi mempertahankan hasil terakhir hingga permintaan berikutnya berhasil.

**Fokus 8–12 m/s** memperbesar bagian kurva hingga 12 m/s tanpa menghitung ulang. Di ponsel, kode grafik baru dimuat saat area kurva mendekati layar.

## Evaluasi dan batas penggunaan

Tab **Evaluasi Model** membandingkan daya terukur dengan prediksi. Residual positif berarti model memperkirakan daya terlalu rendah. Setelah penyaringan kondisi operasi, 6.594 dari 6.866 pengamatan uji digunakan.

| Kelompok data uji | Pengamatan | RMSE (kW) | MAE (kW) | R² |
| --- | ---: | ---: | ---: | ---: |
| Semua yang lolos penyaringan | 6.594 | 98,05 | 62,16 | 0,9949 |
| 8 ≤ kecepatan < 12 m/s | 1.796 | 146,24 | 110,14 | 0,9343 |

MAE menunjukkan rata-rata besar kesalahan. RMSE memberi bobot lebih besar pada kesalahan yang besar. R² mengukur seberapa baik model menjelaskan variasi daya. Kesalahan cenderung lebih besar pada rentang filter. Angka ini merangkum data uji dan tidak menjamin akurasi setiap prediksi, terutama saat terjadi gangguan, perawatan, atau pembatasan daya.

Pada seluruh 6.866 pengamatan uji, termasuk 272 yang disisihkan, RMSE mencapai 310,80 kW. Penyaringan memakai daya aktual, sehingga tiga masukan aplikasi saja tidak dapat memastikan kondisi operasi normal. Lihat [dokumentasi penelitian](research/README.md) untuk metode, grafik, dan [hasil evaluasi lengkap](research/05-testing/README.md).

## Menjalankan aplikasi lokal

Gunakan Node.js 20.19+ pada seri 20 atau Node.js 22.12+ dengan npm, serta Python 3.10+ untuk API dan alat verifikasi. API memakai pustaka standar Python.

**Setelah clone**, ambil model 5F secara terpisah dari paket 6F dan simpan di `api/model/forest-5f.gz`. Git mengabaikan model ini. Pasang dependensi frontend dengan `npm.cmd ci` dari root proyek. Buka dua terminal PowerShell di direktori tersebut dan biarkan keduanya berjalan.

1. `python api/predict.py` menjalankan API pada `127.0.0.1:8765`.
2. `npm.cmd run dev` menjalankan frontend. Buka URL lokal yang ditampilkan Vite, biasanya [localhost:5173](http://localhost:5173).

Vite meneruskan `POST /api/predict` ke API. Mulai ulang API setelah mengganti model agar cache kurva diperbarui.

## Struktur proyek

| Lokasi | Isi |
| --- | --- |
| `src/App.tsx`, `src/angin/` | Antarmuka, validasi masukan, dan permintaan prediksi |
| `src/turbin3d/` | Turbin Three.js, animasi angin, dan kontrol kamera |
| `src/grafik/` | Kurva daya, grafik evaluasi ECharts, dan data uji |
| `api/` | Server Python dan model lokal |
| `tests/`, `tools/` | Tes API dan browser, verifikasi kurva, audit, dan alat ekspor model |
| [research/](research/README.md) | Enam tahap riset, [data sumber](research/data/README.md), [rekap metrik 5F](research/05-testing/metrik_5f.csv), dan [catatan reproduksi](research/REPRODUKSI.md) |
| `docs/figures/` | Grafik pilihan untuk dokumentasi riset |

## Pengujian dan build

Jalankan dari root proyek. Audit memeriksa nama dan lokasi berkas, ukuran JS di `dist/`, dan metrik evaluasi. Tinjau juga isi perubahan sebelum commit karena audit tidak memeriksa seluruh kemungkinan kredensial.

```powershell
python -m unittest discover -s tests -p test_api_5f.py -v
python research/run.py
python research/verify.py
python research/05-testing/rekap_5f.py
npm.cmd run lint
npm.cmd run build
python tools/audit_6g.py
git diff --check
git diff --cached --check
git status --short
```

Tanpa argumen, `run.py` menampilkan daftar skrip. `verify.py` memeriksa metrik dashboard terhadap acuan 5F dan membandingkan setiap baris bila hasil lokal 5B tersedia. Bandingkan keluaran `rekap_5f.py` dengan `research/05-testing/metrik_5f.csv`. Ketiga perintah ini tidak melatih ulang model.

Jika tersedia cadangan 12 tabel lama, jalankan `python tools/cek_kurva.py "jalur-folder-cadangan"` untuk membandingkan 1.084.320 titik dengan model. Simpan cadangan di luar repositori.

### Uji browser dengan Playwright

Setelah build, biarkan API di terminal pertama aktif. Di terminal kedua, jalankan `npm.cmd run preview -- --host 127.0.0.1 --port 4173 --strictPort`. Vite meneruskan permintaan prediksi dari preview ke API lokal.

Di terminal ketiga, siapkan lingkungan uji terpisah sekali saja dari root proyek.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
```

Jalankan `.\.venv\Scripts\python.exe tests/e2e_6h.py`. Tes memakai Chromium pada 1366 × 768, 390 × 844, dan 320 × 600 dengan animasi dikurangi. Prediksi yang berhasil berasal dari API lokal. Tes menyimulasikan respons 503 di browser untuk memeriksa pesan galat dan pemulihan. Jika port preview berubah, atur `$env:RISTIE_URL` ke URL preview lokal yang sesuai.

Untuk memeriksa animasi, buka [preview lokal](http://127.0.0.1:4173/) dengan animasi aktif. Ubah arah angin sebelum menekan **Prediksi daya** dan amati aliran angin serta putaran rotor. Coba kontrol kamera, jeda, layar penuh, dan navigasi dengan Tab serta tombol panah pada kompas.

## Sebelum publikasi

Sediakan model 5F secara privat untuk server Python sebelum deployment. Jangan masukkan model atau berkas pelatihan ke bundel frontend. Data uji `src/grafik/uji-5f.json` ikut dalam bundel Evaluasi Model dan dapat diakses pengunjung jika aplikasi dipublikasikan. Pastikan izin publikasi data sudah sesuai.
