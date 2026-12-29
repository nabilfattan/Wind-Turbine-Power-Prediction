# Perbandingan pada 6.188 sampel validasi

| Skrip | Model | RMSE (kW) |
| --- | --- | ---: |
| Tahap4A | [Linear Regression](figures/linear.png) | 384,91 |
| Tahap4B dan 4B2 | [Polynomial derajat 11](figures/polynomial.png) | 104,85 |
| Tahap4C dan 4C2 | [Decision Tree](figures/decision-tree.png) | 100,97 |
| Tahap4D | [Random Forest](figures/parameter-rf.png) | 94,06 |

Pada [eksperimen Decision Tree](figures/ablasi-fitur.png) dengan kedalaman 9 dan minimal 10 sampel per daun, RMSE turun dari 116,08 kW saat hanya memakai kecepatan menjadi 100,97 kW setelah menambah arah dan bulan. Temuan ini khusus Decision Tree.

Random Forest terpilih memakai 200 pohon, kedalaman tanpa batas eksplisit, minimal 10 sampel per daun, max_features 0,8, bootstrap aktif dan random_state 42. Lihat [perbandingan galat per rentang angin](figures/rmse-regional.png).

![Kontribusi fitur Random Forest](figures/kontribusi-fitur.png)

Skor kepentingan fitur menunjukkan dominasi kecepatan angin. Skor ini tidak mengukur akurasi. Tahap4D memuat angka pembanding model sebelumnya sebagai konstanta. Jika melatih ulang dengan data berbeda, perbarui angka tersebut dari keluaran 4A, 4B2 dan 4C2.
