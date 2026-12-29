# Ekspor model untuk pengujian lokal

[tahap6.py](tahap6.py) mencocokkan fitur dan target terhadap residual_testing.csv keluaran 5B. Jika model belum ada, skrip melatih Random Forest dari 30.348 sampel dan memeriksa hasil pada 6.594 sampel uji sebelum menyimpan research/.local/model/ristie_rf_5f.joblib. Opsi --rebuild akan mengganti model kerja bila verifikasi berhasil. Hanya muat model lokal yang tepercaya.

Uji tiga masukan dengan 10 m/s, 90° dan bulan 5. Nilai acuan 2.234,55 kW. Ketik q untuk keluar. Model lokal ini terpisah dari api/model/forest-5f.gz yang digunakan oleh aplikasi 6F. Integrasi riset tidak mengganti model aplikasi.
