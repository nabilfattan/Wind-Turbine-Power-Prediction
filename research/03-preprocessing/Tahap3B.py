import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


# ==========================================
# 1. LOAD DATASET
# ==========================================

df = pd.read_csv("dataset/T1.csv")

df.columns = [
    "Date",
    "Power",
    "Wind_Speed",
    "Theoretical_Power",
    "Wind_Direction"
]

df["Date"] = pd.to_datetime(
    df["Date"],
    format="%d %m %Y %H:%M"
)

df["Month"] = df["Date"].dt.month

df["Wind_Bin"] = (
    np.floor(df["Wind_Speed"] * 2) / 2
)

print("Total dataset awal:", len(df))

# ==========================================
# 2. INITIAL CLEANING
# ==========================================

df_clean = df.copy()

# Mengubah daya negatif menjadi nol
df_clean["Power"] = (
    df_clean["Power"].clip(lower=0)
)

# Menghapus indikasi gangguan operasional
abnormal_mask = (
    (df_clean["Wind_Speed"] >= 5) &
    (df_clean["Power"] == 0)
)

df_clean = df_clean[~abnormal_mask].copy()

print("Data abnormal:", abnormal_mask.sum())
print("Dataset setelah cleaning:", len(df_clean))

# ==========================================
# 3. STANDARD IQR
# ==========================================

iqr_summary = df_clean.groupby("Wind_Bin").agg(
    Total_Data=("Power", "count"),
    Q1=("Power", lambda x: x.quantile(0.25)),
    Median=("Power", "median"),
    Q3=("Power", lambda x: x.quantile(0.75))
)

# Menghitung IQR
iqr_summary["IQR"] = (
    iqr_summary["Q3"] -
    iqr_summary["Q1"]
)

# Lower bound
iqr_summary["Lower_Bound"] = (
    iqr_summary["Q1"] -
    1.5 * iqr_summary["IQR"]
).clip(lower=0)

# Upper bound
iqr_summary["Upper_Bound"] = (
    iqr_summary["Q3"] +
    1.5 * iqr_summary["IQR"]
)

# Menggabungkan statistik ke dataset
df_iqr = df_clean.join(
    iqr_summary[
        [
            "Total_Data",
            "Median",
            "Lower_Bound",
            "Upper_Bound"
        ]
    ],
    on="Wind_Bin"
)

# Persyaratan evaluasi
eligible = (
    (df_iqr["Wind_Speed"] >= 5) &
    (df_iqr["Total_Data"] >= 30)
)

# Deteksi lower outlier standar
df_iqr["Lower_Outlier"] = (
    eligible &
    (df_iqr["Power"] < df_iqr["Lower_Bound"])
)

# Deteksi upper outlier standar
df_iqr["Upper_Outlier"] = (
    eligible &
    (df_iqr["Power"] > df_iqr["Upper_Bound"])
)

# Bin yang memenuhi persyaratan
valid_bins = iqr_summary[
    (iqr_summary.index >= 5) &
    (iqr_summary["Total_Data"] >= 30)
]

print("\n=== STANDARD IQR ===")
print("Total data     :", len(df_iqr))
print("Data evaluasi  :", eligible.sum())
print("Lower outlier  :", df_iqr["Lower_Outlier"].sum())
print("Upper outlier  :", df_iqr["Upper_Outlier"].sum())

# ==========================================
# 4. MODIFIED IQR
# ==========================================

df_modified = df_iqr.copy()

# Variasi toleransi
tolerances = [0.05, 0.10, 0.15, 0.20]

results = []

for tolerance in tolerances:

    # Batas relatif terhadap median
    relative_bound = (
        df_modified["Median"] *
        (1 - tolerance)
    )

    # Kombinasi IQR dan toleransi
    modified_bound = np.minimum(
        df_modified["Lower_Bound"],
        relative_bound
    ).clip(lower=0)

    # Identifikasi kandidat outlier
    mask = (
        eligible &
        (df_modified["Power"] < modified_bound)
    )

    # Menyimpan hasil setiap eksperimen
    name = f"Outlier_{int(tolerance * 100)}"

    df_modified[name] = mask

    total_outlier = mask.sum()

    results.append({
        "Tolerance": f"{tolerance:.0%}",

        "Lower_Outlier": total_outlier,

        "Data_Retained": (
            len(df_modified) - total_outlier
        ),

        "Outlier_Percent": (
            total_outlier / eligible.sum() * 100
        ),

        "Recovered_From_IQR": (
            df_modified["Lower_Outlier"].sum()
            - total_outlier
        )
    })

comparison = pd.DataFrame(results)

print("\n=== MODIFIED IQR COMPARISON ===")

print(
    comparison.round(2).to_string(index=False)
)

# ==========================================
# 5. OUTLIER COMPARISON PER WIND BIN
# ==========================================

bin_comparison = (
    df_modified[eligible]
    .groupby("Wind_Bin")
    .agg(
        Total=("Power", "count"),
        Standard_IQR=("Lower_Outlier", "sum"),
        Tol_5=("Outlier_5", "sum"),
        Tol_10=("Outlier_10", "sum"),
        Tol_15=("Outlier_15", "sum"),
        Tol_20=("Outlier_20", "sum")
    )
)

print("\n=== OUTLIER PER WIND BIN ===")

print(bin_comparison.to_string())

# ==========================================
# 6. VISUALIZATION
# ==========================================

fig, axes = plt.subplots(
    2, 2,
    figsize=(17, 11),
    sharex=True,
    sharey=True
)

axes = axes.flatten()

for ax, tolerance in zip(axes, tolerances):

    name = f"Outlier_{int(tolerance * 100)}"

    mask = df_modified[name]

    retained = df_modified[eligible & ~mask]
    rejected = df_modified[mask]
    unchecked = df_modified[~eligible]

    # Data tidak dievaluasi
    ax.scatter(
        unchecked["Wind_Speed"],
        unchecked["Power"],
        s=3,
        alpha=0.3,
        color="gray",
        label="Not Evaluated"
    )

    # Data dipertahankan
    ax.scatter(
        retained["Wind_Speed"],
        retained["Power"],
        s=3,
        alpha=0.3,
        color="seagreen",
        label="Retained"
    )

    # Kandidat outlier
    ax.scatter(
        rejected["Wind_Speed"],
        rejected["Power"],
        s=7,
        alpha=0.6,
        color="red",
        label="Lower Outlier"
    )

    # Garis batas IQR standar
    ax.plot(
        valid_bins.index + 0.25,
        valid_bins["Lower_Bound"],
        linestyle="--",
        linewidth=1.5,
        color="orange",
        label="Original IQR"
    )

    # Garis batas Modified IQR
    final_bound = np.minimum(
        valid_bins["Lower_Bound"],
        valid_bins["Median"] * (1 - tolerance)
    ).clip(lower=0)

    ax.plot(
        valid_bins.index + 0.25,
        final_bound,
        linewidth=2,
        color="navy",
        label="Modified IQR"
    )

    ax.set_title(
        f"Tolerance {tolerance:.0%} | "
        f"Outlier: {mask.sum()}"
    )

    ax.set_xlabel("Wind Speed (m/s)")
    ax.set_ylabel("Active Power (kW)")

    ax.grid(alpha=0.3)

    ax.legend(
        fontsize=8,
        loc="upper left"
    )

plt.suptitle(
    "Modified IQR - Tolerance Sensitivity Analysis",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.savefig("output/Tahap 3/IQR Modified Preprocessing Data")
plt.show()