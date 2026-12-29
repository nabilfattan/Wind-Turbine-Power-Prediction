import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Variabel
wind = df["Wind Speed (m/s)"]
actual = df["LV ActivePower (kW)"]
theoretical = df["Theoretical_Power_Curve (KWh)"]

# Membuat bin setiap 0.5 m/s
bin_width = 0.5

df["Wind_Bin"] = (
    np.floor(wind / bin_width) * bin_width
)

# Titik tengah bin
df["Wind_Center"] = (
    df["Wind_Bin"] + bin_width / 2
)

# Zero power sesuai Tahap 2B
df["Zero_Power"] = (
    (wind >= 4) &
    (actual <= 0) &
    (theoretical > 0)
)

# Kandidat data untuk menghitung IQR
# Zero power dipisahkan agar tidak menarik kuartil
reference = df[
    (wind >= 4) &
    (actual > 0)
].copy()

# Statistik setiap bin
stats = reference.groupby("Wind_Bin").agg(
    Count=("LV ActivePower (kW)", "count"),
    Mean=("LV ActivePower (kW)", "mean"),
    Median=("LV ActivePower (kW)", "median"),
    Std=("LV ActivePower (kW)", "std"),

    Q1=(
        "LV ActivePower (kW)",
        lambda x: x.quantile(0.25)
    ),

    Q3=(
        "LV ActivePower (kW)",
        lambda x: x.quantile(0.75)
    )
)

# Perhitungan IQR
stats["IQR"] = stats["Q3"] - stats["Q1"]

stats["Lower"] = (
    stats["Q1"] - 1.5 * stats["IQR"]
)

stats["Upper"] = (
    stats["Q3"] + 1.5 * stats["IQR"]
)

# Minimum 30 sampel untuk evaluasi awal
stats["Valid_Bin"] = (
    (stats["Count"] >= 30) &
    (stats["IQR"] > 0)
)

print("\n=== WIND SPEED BINNING ===")
print(stats.round(2).to_string())

# Menggabungkan statistik ke dataset
df = df.join(
    stats[["Lower", "Upper", "Valid_Bin"]],
    on="Wind_Bin"
)

# Kandidat outlier
df["IQR_Outlier"] = (
    df["Valid_Bin"].eq(True) &
    (df["LV ActivePower (kW)"] > 0) &
    (
        (df["LV ActivePower (kW)"] < df["Lower"]) |
        (df["LV ActivePower (kW)"] > df["Upper"])
    )
)

# Gabungan kandidat anomali
df["Anomaly"] = (
    df["Zero_Power"] | df["IQR_Outlier"]
)

# Ringkasan
print("\n=== HASIL DETEKSI OUTLIER ===")

print("Total dataset:", len(df))
print("Zero power:", df["Zero_Power"].sum())
print("IQR outlier:", df["IQR_Outlier"].sum())
print("Total kandidat anomali:", df["Anomaly"].sum())

print(
    "Persentase kandidat anomali:",
    round(df["Anomaly"].mean() * 100, 2),
    "%"
)

print(
    "Data tidak ditandai:",
    (~df["Anomaly"]).sum()
)

# Memilih kelompok data
normal = df[~df["Anomaly"]]
zero = df[df["Zero_Power"]]
outlier = df[df["IQR_Outlier"]]

# Statistik untuk visualisasi
valid_stats = stats[stats["Valid_Bin"]]

center = valid_stats.index + bin_width / 2

fig, ax = plt.subplots(
    2, 1,
    figsize=(15, 13)
)

# Grafik pertama - Distribusi dan batas IQR
ax[0].scatter(
    wind,
    actual,
    s=7,
    alpha=0.15,
    color="royalblue",
    label="Actual Power"
)

ax[0].plot(
    center,
    valid_stats["Median"],
    color="black",
    linewidth=2,
    label="Median"
)

ax[0].plot(
    center,
    valid_stats["Lower"],
    color="red",
    linestyle="--",
    label="Lower Bound"
)

ax[0].plot(
    center,
    valid_stats["Upper"],
    color="green",
    linestyle="--",
    label="Upper Bound"
)

ax[0].fill_between(
    center,
    valid_stats["Q1"],
    valid_stats["Q3"],
    color="orange",
    alpha=0.35,
    label="Interquartile Range"
)

ax[0].set_title("Wind Speed Binning and IQR Boundaries")
ax[0].set_xlabel("Wind Speed (m/s)")
ax[0].set_ylabel("Active Power (kW)")
ax[0].legend()
ax[0].grid(alpha=0.3)

# Grafik kedua - Hasil deteksi
ax[1].scatter(
    normal["Wind Speed (m/s)"],
    normal["LV ActivePower (kW)"],
    color="royalblue",
    alpha=0.2,
    s=7,
    label="Unflagged Data"
)

ax[1].scatter(
    outlier["Wind Speed (m/s)"],
    outlier["LV ActivePower (kW)"],
    color="orange",
    alpha=0.6,
    s=12,
    label="IQR Outlier"
)

ax[1].scatter(
    zero["Wind Speed (m/s)"],
    zero["LV ActivePower (kW)"],
    color="red",
    alpha=0.7,
    s=12,
    label="Zero Power"
)

ax[1].set_title("Candidate Anomaly Detection")
ax[1].set_xlabel("Wind Speed (m/s)")
ax[1].set_ylabel("Active Power (kW)")
ax[1].legend()
ax[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("output/Wind Speed Binning")
plt.show()