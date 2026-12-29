# Hasil uji Random Forest 5F

![Kurva daya pengujian](../../docs/figures/kurva-uji.png)

Pada 6.594 sampel terfilter, MAE mencapai 62,16 kW, RMSE 98,05 kW dan R² 0,9949. Sebanyak 5.184 prediksi (78,62%) memiliki galat absolut paling besar 100 kW. Rata-rata prediksi dikurangi aktual sebesar −9,93 kW.

| Kecepatan (m/s) | Jumlah | RMSE (kW) | MAE (kW) |
| --- | ---: | ---: | ---: |
| <8 | 3.538 | 68,57 | 37,07 |
| 8 hingga <12 | 1.796 | 146,24 | 110,14 |
| ≥12 | 1.260 | 81,44 | 64,24 |

[Residual](figures/residual.png), [distribusi kumulatif](figures/distribusi-kumulatif.png), [galat per rentang](figures/galat-kecepatan.png) dan [galat bulanan](figures/galat-bulanan.png) membantu menjelaskan perbedaan antar kondisi.

## Dampak pemilihan data

![Dampak filter nilai daya](../../docs/figures/dampak-filter.png)

Sebanyak 272 observasi yang disisihkan menyumbang 90,44% jumlah kuadrat galat seluruh blok uji. Ketika seluruh 6.866 observasi dihitung, RMSE mencapai 310,80 kW. Filter menggunakan daya aktual sehingga status operasi normal tidak dapat dipastikan hanya dari tiga masukan pengguna. Penyebab tiap pengamatan yang disisihkan belum diketahui.

## Tabel hasil

| Cakupan | Berkas agregat |
| --- | --- |
| Metrik dan penyaringan | [Hasil 5F](results/final_metrics.csv), [perbandingan 5E](results/comparison.csv) |
| Kelompok pengamatan | [Kecepatan](results/speed.csv), [arah](results/direction.csv), [bulan](results/monthly.csv) |
| Sebaran galat | [Toleransi 5B](results/error_tolerance.csv), [kontribusi galat ekstrem](results/extreme_contribution.csv) |

Jalankan `python research/05-testing/rekap_5f.py` dari root repo untuk menghitung ulang [rekap rentang 6H](metrik_5f.csv) dari data dashboard.
