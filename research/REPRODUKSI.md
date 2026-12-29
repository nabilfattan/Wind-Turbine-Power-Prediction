# Catatan reproduksi 6I

## Hasil pengujian dalam paket 6I Final

Pengujian terpisah yang dilaporkan dalam paket memakai Python 3.12.16 dan backend grafik Agg. Seluruh 26 skrip asli selesai dijalankan. Tahap 1–3 dan preprocessing menghasilkan pembagian 30.348 / 6.188 / 6.594. Tahap 4–6 diuji dengan scikit-learn 1.10.0.

| Pemeriksaan | Hasil |
| --- | --- |
| Tahap 4D, 96 konfigurasi | RMSE validasi 94,063634 kW |
| Tahap 5B, 6.594 prediksi pelatihan ulang terhadap CSV arsip | Selisih absolut maksimum kurang dari 0,000001 kW |
| Tahap 5C dan 5DEF | Pencocokan urutan, target dan pemeriksaan internal lulus |
| Tahap 5F | RMSE 98,053757 kW, MAE 62,163496 kW, R² 0,994850 |
| Tahap 6 | Model ekspor dimuat ulang dan 6.594 prediksi berhasil diverifikasi |
| Mei, 10 m/s, 90° | 2.234,55 kW |
| Dashboard 6H | Kecepatan, daya aktual, prediksi dan bulan cocok per baris dalam toleransi 0,000001 |

## Pemeriksaan integrasi di Windows

Preprocessing lokal dengan Python 3.14.4, NumPy 2.5.5 dan pandas 3.1.2 menghasilkan jumlah baris yang sama untuk ketiga kelompok. Pemeriksaan terhadap arsip 5B mencocokkan seluruh 6.594 baris dengan dashboard dalam toleransi 0,000001. Keempat baris rekap 6H cocok hingga enam desimal. Integrasi ini tidak menjalankan pelatihan ulang atau mengganti model API.

Hasil ini berlaku untuk data yang sama. Penilaian untuk turbin atau tahun lain memerlukan data uji tambahan.
