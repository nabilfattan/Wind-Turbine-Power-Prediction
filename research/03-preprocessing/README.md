# Pengolahan data

Tahap 3A–3E mencatat eksperimen. [preprocessing.py](preprocessing.py) menyediakan fungsi prepare_dataset yang digunakan saat pelatihan dan evaluasi.

![Pembagian menurut waktu](figures/pembagian-data.png)

Setiap bulan, tanggal 12–15 untuk validasi, 17–20 untuk uji, sedangkan 11, 16 dan 21 menjadi jeda sebanyak 5.025 baris. Tanggal lainnya untuk pelatihan. Karena bulan yang sama muncul di ketiga kelompok, hasil uji belum mengukur generalisasi ke tahun baru.

| Kelompok | Awal | Nol disisihkan | IQR disisihkan | Akhir |
| --- | ---: | ---: | ---: | ---: |
| Training | 32.104 | 1.081 | 675 | 30.348 |
| Validation | 6.535 | 158 | 189 | 6.188 |
| Testing | 6.866 | 144 | 128 | 6.594 |

Daya negatif menjadi nol. Mulai 5 m/s, [daya nol disisihkan](figures/filter-daya-nol.png). Untuk interval 0,5 m/s dengan sedikitnya 30 sampel training tersisa, ambang bawah dipilih dari nilai terkecil antara 90% median dan maksimum dari nol serta Q1 − 1,5 × IQR. Statistik berasal dari training saja. [Eksperimen Modified IQR](figures/modified-iqr.png) memperlihatkan pengaruh pilihan batas.

[Transformasi siklis](figures/fitur-siklis.png) menghasilkan sinus dan kosinus arah serta bulan. Bulan Januari dimulai dari sudut nol. Kecepatan tetap dalam m/s.
