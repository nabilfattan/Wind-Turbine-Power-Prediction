# Kurva daya pada data mentah

| Kecepatan (m/s) | Baris | Median daya (kW) |
| --- | ---: | ---: |
| 0 hingga <3 | 7.749 | 0,00 |
| 3 hingga <5 | 7.995 | 76,71 |
| 5 hingga <8 | 13.702 | 699,59 |
| 8 hingga <12 | 13.405 | 2.239,97 |
| 12 hingga <15 | 4.900 | 3.551,10 |
| ≥15 | 2.779 | 3.601,71 |

Median meningkat tajam pada kecepatan menengah dan mendekati daya nominal 3.600 kW pada kecepatan tinggi. Di rentang 12 hingga <15 m/s, rata-rata 3.376,74 kW berada di bawah median. Sebagian pengamatan menghasilkan daya rendah meski angin kuat. [Audit daya](../03-preprocessing/README.md) menunjukkan pengamatan yang ditinjau sebelum pelatihan.

![Daya terukur dan kurva teoretis](../../docs/figures/kurva-teoretis.png)

Titik berdaya rendah pada angin kuat membuat satu kecepatan dapat berkaitan dengan banyak nilai daya. Kurva teoretis menjadi acuan visual dan tidak masuk ke lima fitur model.

Grafik tambahan mencakup [distribusi arah](figures/arah-angin.png), [pola anomali menurut waktu](figures/anomali-waktu.png) dan [pengelompokan kecepatan](figures/kelompok-kecepatan.png). Skrip asli tersedia dari tahap2 hingga tahap2h.
