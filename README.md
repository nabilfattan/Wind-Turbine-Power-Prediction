# Wind-Turbine-Power-Prediction
Wind turbine power prediction using Random Forest with interactive 3D visualization, power curve analysis, and model evaluation.

## Menjalankan aplikasi lokal

Simpan model 5F dari sumber tepercaya di `api/model/forest-5f.gz`. Git mengabaikan file ini sehingga clone baru memerlukan salinan model terpisah. API hanya memakai pustaka standar Python.

Setelah memasang dependensi frontend dengan `npm ci`, jalankan kedua perintah berikut di terminal terpisah dari root proyek.

1. `python api/predict.py` menjalankan API pada `127.0.0.1:8765`.
2. `npm run dev` menjalankan frontend. Buka URL lokal yang ditampilkan Vite.

Vite meneruskan `POST /api/predict` ke API. Mulai ulang API setelah mengganti model agar cache kurva diperbarui.

## Verifikasi prediksi

Gunakan `python -m unittest discover -s tests -p test_api_5f.py -v` untuk menguji API. Untuk membandingkan semua titik dengan 12 tabel lama, jalankan `python tools/cek_kurva.py public/pratinjau-5f` dengan Python 3.10 atau lebih baru. Tabel tersebut hanya digunakan untuk verifikasi dan tidak disalin ke hasil build Vite.
