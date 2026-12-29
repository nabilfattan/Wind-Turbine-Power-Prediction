# Kelengkapan SCADA

T1.csv memuat 50.530 pengamatan dan lima kolom. Rentang waktu berjalan dari 1 Januari 2018 pukul 00.00 sampai 31 Desember 2018 pukul 23.50. Tidak ada sel kosong atau timestamp duplikat. Pada interval 10 menit, 2.030 dari 52.560 slot waktu tidak memiliki rekaman.

Ditemukan 57 nilai daya negatif. Ada 1.450 pengamatan dengan daya ≤ 0 kW saat angin ≥ 5 m/s. Dua kelompok ini bisa beririsan. Penyebab setiap kejadian tidak dapat ditentukan dari angka daya saja.

[audit.py](audit.py) menghitung statistik ini dan ringkasan tahap 02.

[tahap1.py](tahap1.py) adalah skrip eksplorasi asli. Jalankan melalui `python research/run.py tahap1`. Skrip audit tambahan dijalankan langsung dengan `python research/01-exploration/audit.py`.
