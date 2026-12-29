import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Menyederhanakan nama kolom
df.columns = [
    "Date",
    "Power",
    "Wind_Speed",
    "Theoretical_Power",
    "Wind_Direction"
]

# Mengubah format waktu
df["Date"] = pd.to_datetime(
    df["Date"],
    format="%d %m %Y %H:%M"
)

# Ekstraksi bulan
df["Month"] = df["Date"].dt.month

# Membuat interval kecepatan angin 0.5 m/s
df["Wind_Bin"] = (
    np.floor(df["Wind_Speed"] * 2) / 2
)

# Analisis statistik
summary = df.groupby("Wind_Bin").agg(
    Total_Data=("Power", "count"),
    Min_Power=("Power", "min"),
    Max_Power=("Power", "max"),
    Mean_Power=("Power", "mean"),
    Median_Power=("Power", "median"),
    Zero_Power=("Power", lambda x: (x == 0).sum()),
    Negative_Power=("Power", lambda x: (x < 0).sum())
)

# Persentase daya nol
summary["Zero_Percent"] = (
    summary["Zero_Power"] /
    summary["Total_Data"] * 100
)

print("\n=== STATISTIK DAYA PER WIND SPEED ===")
print(summary.round(2).to_string())

plt.figure(figsize=(12, 6))

plt.bar(
    summary.index,
    summary["Zero_Percent"],
    width=0.4,
    color="steelblue",
    edgecolor="black",
    linewidth=0.5
)

plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Zero Power Percentage (%)")
plt.title("Zero Power Percentage vs Wind Speed")

plt.xticks(np.arange(0, 27, 1))
plt.ylim(0, 105)

plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig("output/Tahap 3/Zero Power Percentage")
plt.show()

# ==========================================
# TAHAP 3A.2 - INITIAL DATA CLEANING
# ==========================================

# Membuat salinan dataset
df_clean = df.copy()

# Jumlah data awal
total_before = len(df_clean)

# Identifikasi daya negatif
negative_mask = df_clean["Power"] < 0

print("\n=== NEGATIVE POWER ===")
print("Jumlah data negatif:", negative_mask.sum())

# Mengubah daya negatif menjadi nol
df_clean["Power"] = df_clean["Power"].clip(lower=0)

# Identifikasi indikasi gangguan operasional
abnormal_mask = (
    (df_clean["Wind_Speed"] >= 5) &
    (df_clean["Power"] == 0)
)

# Menyimpan data abnormal dalam DataFrame
df_abnormal = df_clean[abnormal_mask].copy()

# Mengeluarkan data abnormal
df_clean = df_clean[~abnormal_mask].copy()

# Statistik hasil filtering
total_after = len(df_clean)
removed = total_before - total_after

print("\n=== HASIL FILTERING AWAL ===")

print("Total data awal    :", total_before)
print("Data dihapus       :", removed)
print("Total data akhir   :", total_after)

print(
    "Persentase dihapus :",
    round(removed / total_before * 100, 2),
    "%"
)

print(
    "Persentase tersisa :",
    round(total_after / total_before * 100, 2),
    "%"
)

# ==========================================
# VISUALISASI HASIL FILTERING
# ==========================================

fig, axes = plt.subplots(
    1, 2,
    figsize=(16, 6),
    sharex=True,
    sharey=True
)

# Sebelum filtering
axes[0].scatter(
    df["Wind_Speed"],
    df["Power"],
    s=3,
    alpha=0.3,
    color="steelblue"
)

axes[0].set_title(
    f"Before Filtering (N={len(df)})"
)

axes[0].set_xlabel("Wind Speed (m/s)")
axes[0].set_ylabel("Active Power (kW)")
axes[0].grid(alpha=0.3)

# Sesudah filtering
axes[1].scatter(
    df_clean["Wind_Speed"],
    df_clean["Power"],
    s=3,
    alpha=0.3,
    color="seagreen"
)

axes[1].set_title(
    f"After Filtering (N={len(df_clean)})"
)

axes[1].set_xlabel("Wind Speed (m/s)")
axes[1].grid(alpha=0.3)

for ax in axes:
    ax.axvline(
        x=5,
        color="red",
        linestyle="--",
        linewidth=1.2,
        label="Filtering Threshold"
    )

    ax.legend()

plt.suptitle(
    "Wind Turbine Power Curve - Initial Cleaning",
    fontsize=15,
    fontweight="bold"
)

plt.tight_layout()
plt.savefig("output/Tahap 3/Zero Power Percentage after Filtering")
plt.show()

df_iqr = df_clean.copy()

# Menghitung statistik setiap wind bin
iqr_summary = df_iqr.groupby("Wind_Bin").agg(
    Total_Data=("Power", "count"),
    Q1=("Power", lambda x: x.quantile(0.25)),
    Median=("Power", "median"),
    Q3=("Power", lambda x: x.quantile(0.75))
)

# Menghitung IQR
iqr_summary["IQR"] = (
    iqr_summary["Q3"] - iqr_summary["Q1"]
)

# Menghitung batas bawah
iqr_summary["Lower_Bound"] = (
    iqr_summary["Q1"] -
    1.5 * iqr_summary["IQR"]
)

# Menghitung batas atas
iqr_summary["Upper_Bound"] = (
    iqr_summary["Q3"] +
    1.5 * iqr_summary["IQR"]
)

# Batas bawah minimum 0 kW
iqr_summary["Lower_Bound"] = (
    iqr_summary["Lower_Bound"].clip(lower=0)
)

print("\n=== IQR STATISTICS ===")
print(iqr_summary.round(2).to_string())

# Menggabungkan batas IQR ke dataset
df_iqr = df_iqr.join(
    iqr_summary[
        ["Lower_Bound", "Upper_Bound", "Total_Data"]
    ],
    on="Wind_Bin"
)

# Hanya evaluasi bin dengan minimal 30 data
# dan kecepatan angin minimal 5 m/s
eligible = (
    (df_iqr["Wind_Speed"] >= 5) &
    (df_iqr["Total_Data"] >= 30)
)

# Deteksi lower outlier
df_iqr["Lower_Outlier"] = (
    eligible &
    (df_iqr["Power"] < df_iqr["Lower_Bound"])
)

# Deteksi upper outlier
df_iqr["Upper_Outlier"] = (
    eligible &
    (df_iqr["Power"] > df_iqr["Upper_Bound"])
)

# Gabungan kandidat outlier
df_iqr["Outlier"] = (
    df_iqr["Lower_Outlier"] |
    df_iqr["Upper_Outlier"]
)

# Statistik outlier
outlier_summary = df_iqr.groupby("Wind_Bin").agg(
    Total=("Power", "count"),
    Evaluated=("Total_Data", "size"),
    Lower=("Lower_Outlier", "sum"),
    Upper=("Upper_Outlier", "sum"),
    Outlier=("Outlier", "sum")
)

outlier_summary["Evaluated"] = (
    eligible.groupby(df_iqr["Wind_Bin"]).sum()
)

outlier_summary["Outlier_Percent"] = (
    outlier_summary["Outlier"] /
    outlier_summary["Evaluated"].replace(0, np.nan)
    * 100
)

print("\n=== OUTLIER PER WIND BIN ===")
print(outlier_summary.round(2).to_string())

print("\n=== TOTAL OUTLIER ===")
print("Total data     :", len(df_iqr))
print("Data dievaluasi:", eligible.sum())
print("Lower outlier  :", df_iqr["Lower_Outlier"].sum())
print("Upper outlier  :", df_iqr["Upper_Outlier"].sum())
print("Total outlier  :", df_iqr["Outlier"].sum())

print(
    "Persentase outlier dari data dievaluasi:",
    round(
        df_iqr["Outlier"].sum() /
        eligible.sum() * 100, 2
    ),
    "%"
)

# ==========================================
# VISUALISASI IQR OUTLIER
# ==========================================

plt.figure(figsize=(14, 7))

normal = df_iqr[eligible & ~df_iqr["Outlier"]]

lower = df_iqr[df_iqr["Lower_Outlier"]]

upper = df_iqr[df_iqr["Upper_Outlier"]]

unchecked = df_iqr[~eligible]

# Data yang belum dievaluasi
plt.scatter(
    unchecked["Wind_Speed"],
    unchecked["Power"],
    s=4,
    alpha=0.3,
    color="gray",
    label="Not Evaluated"
)

# Data dalam batas IQR
plt.scatter(
    normal["Wind_Speed"],
    normal["Power"],
    s=4,
    alpha=0.3,
    color="seagreen",
    label="Within IQR Bounds"
)

# Lower outlier
plt.scatter(
    lower["Wind_Speed"],
    lower["Power"],
    s=8,
    alpha=0.6,
    color="red",
    label="Lower Outlier"
)

# Upper outlier
plt.scatter(
    upper["Wind_Speed"],
    upper["Power"],
    s=8,
    alpha=0.6,
    color="darkorange",
    label="Upper Outlier"
)

# Bin yang memenuhi syarat
valid_bins = iqr_summary[
    (iqr_summary.index >= 5) &
    (iqr_summary["Total_Data"] >= 30)
]

# Garis batas bawah
plt.plot(
    valid_bins.index + 0.25,
    valid_bins["Lower_Bound"],
    color="darkred",
    linewidth=1.5,
    linestyle="--",
    label="Lower Bound"
)

# Garis batas atas
plt.plot(
    valid_bins.index + 0.25,
    valid_bins["Upper_Bound"],
    color="darkorange",
    linewidth=1.5,
    linestyle="--",
    label="Upper Bound"
)

# Garis median
plt.plot(
    iqr_summary.index + 0.25,
    iqr_summary["Median"],
    color="navy",
    linewidth=2,
    label="Median Power"
)

plt.title(
    "Wind Turbine Power Curve - IQR Outlier Detection",
    fontsize=15,
    fontweight="bold"
)

plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Active Power (kW)")

plt.xticks(np.arange(0, 27, 1))
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig("output/Tahap 3/Analisis IQR Preprocessing Data")
plt.show()