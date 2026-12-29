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

# Wind bin 0.5 m/s
df["Wind_Bin"] = (
    np.floor(df["Wind_Speed"] * 2) / 2
)

# Pembagian 16 sektor arah angin
sectors = [
    "N", "NNE", "NE", "ENE",
    "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW",
    "W", "WNW", "NW", "NNW"
]

sector_index = (
    ((df["Wind_Direction"] + 11.25) % 360)
    // 22.5
).astype(int)

df["Sector"] = pd.Categorical(
    np.array(sectors)[sector_index],
    categories=sectors,
    ordered=True
)

print("Dataset awal:", len(df))

# ==========================================
# 2. INITIAL CLEANING
# ==========================================

df_clean = df.copy()

# Konversi daya negatif
df_clean["Power"] = (
    df_clean["Power"].clip(lower=0)
)

# Zero power filtering
zero_mask = (
    (df_clean["Wind_Speed"] >= 5) &
    (df_clean["Power"] == 0)
)

df_clean = df_clean[~zero_mask].copy()

print("Setelah initial cleaning:", len(df_clean))


# ==========================================
# 3. MODIFIED IQR - 10%
# ==========================================

TOLERANCE = 0.10

stats = df_clean.groupby("Wind_Bin").agg(
    Count=("Power", "count"),
    Q1=("Power", lambda x: x.quantile(0.25)),
    Median=("Power", "median"),
    Q3=("Power", lambda x: x.quantile(0.75))
)

stats["IQR"] = stats["Q3"] - stats["Q1"]

stats["Lower_IQR"] = (
    stats["Q1"] - 1.5 * stats["IQR"]
).clip(lower=0)

stats["Relative_Bound"] = (
    stats["Median"] * (1 - TOLERANCE)
)

stats["Final_Bound"] = np.minimum(
    stats["Lower_IQR"],
    stats["Relative_Bound"]
)

df_clean = df_clean.join(
    stats[["Count", "Final_Bound"]],
    on="Wind_Bin"
)

df_clean["Eligible"] = (
    (df_clean["Wind_Speed"] >= 5) &
    (df_clean["Count"] >= 30)
)

df_clean["Outlier"] = (
    df_clean["Eligible"] &
    (df_clean["Power"] < df_clean["Final_Bound"])
)

# Dataset setelah modified IQR
df_final = df_clean[
    ~df_clean["Outlier"]
].copy()

print("Modified IQR removed:", df_clean["Outlier"].sum())
print("Dataset final sementara:", len(df_final))

# ==========================================
# 4. MONTHLY FILTERING ANALYSIS
# ==========================================

month_summary = pd.DataFrame()

month_summary["Original"] = (
    df.groupby("Month").size()
)

month_summary["Initial_Clean"] = (
    df_clean.groupby("Month").size()
)

month_summary["Final"] = (
    df_final.groupby("Month").size()
    .reindex(month_summary.index, fill_value=0)
)

month_summary["Zero_Removed"] = (
    month_summary["Original"] -
    month_summary["Initial_Clean"]
)

month_summary["IQR_Removed"] = (
    month_summary["Initial_Clean"] -
    month_summary["Final"]
)

month_summary["Total_Removed"] = (
    month_summary["Original"] -
    month_summary["Final"]
)

month_summary["Removed_Percent"] = (
    month_summary["Total_Removed"] /
    month_summary["Original"] * 100
)

month_summary["Retention_Percent"] = (
    month_summary["Final"] /
    month_summary["Original"] * 100
)

print("\n=== MONTHLY FILTERING ANALYSIS ===")
print(month_summary.round(2).to_string())

# ==========================================
# 5. DIRECTION FILTERING ANALYSIS
# ==========================================

direction_summary = pd.DataFrame()

direction_summary["Original"] = (
    df.groupby("Sector", observed=False).size()
)

direction_summary["Initial_Clean"] = (
    df_clean.groupby("Sector", observed=False).size()
)

direction_summary["Final"] = (
    df_final.groupby("Sector", observed=False).size()
)

direction_summary["Zero_Removed"] = (
    direction_summary["Original"] -
    direction_summary["Initial_Clean"]
)

direction_summary["IQR_Removed"] = (
    direction_summary["Initial_Clean"] -
    direction_summary["Final"]
)

direction_summary["Total_Removed"] = (
    direction_summary["Original"] -
    direction_summary["Final"]
)

direction_summary["Removed_Percent"] = (
    direction_summary["Total_Removed"] /
    direction_summary["Original"].replace(0, np.nan)
    * 100
)

direction_summary["Retention_Percent"] = (
    direction_summary["Final"] /
    direction_summary["Original"].replace(0, np.nan)
    * 100
)

print("\n=== DIRECTION FILTERING ANALYSIS ===")
print(direction_summary.round(2).to_string())

# ==========================================
# 6. FILTERING VISUALIZATION
# ==========================================

fig, axes = plt.subplots(
    2, 2,
    figsize=(17, 10)
)

months = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec"
]

width = 0.38

# ------------------------------------------
# Grafik 1 - Distribusi per bulan
# ------------------------------------------

x = np.arange(len(month_summary))

axes[0, 0].bar(
    x - width / 2,
    month_summary["Original"],
    width,
    color="steelblue",
    label="Before"
)

axes[0, 0].bar(
    x + width / 2,
    month_summary["Final"],
    width,
    color="seagreen",
    label="After"
)

axes[0, 0].set_xticks(x)
axes[0, 0].set_xticklabels(
    [months[m - 1] for m in month_summary.index]
)

axes[0, 0].set_title("Monthly Data Distribution")
axes[0, 0].set_ylabel("Number of Samples")
axes[0, 0].legend()


# ------------------------------------------
# Grafik 2 - Persentase penghapusan per bulan
# ------------------------------------------

axes[0, 1].bar(
    x,
    month_summary["Removed_Percent"],
    color="indianred"
)

axes[0, 1].set_xticks(x)
axes[0, 1].set_xticklabels(
    [months[m - 1] for m in month_summary.index]
)

axes[0, 1].set_title("Monthly Removal Percentage")
axes[0, 1].set_ylabel("Removed Data (%)")


# ------------------------------------------
# Grafik 3 - Distribusi arah angin
# ------------------------------------------

x = np.arange(len(direction_summary))

axes[1, 0].bar(
    x - width / 2,
    direction_summary["Original"],
    width,
    color="steelblue",
    label="Before"
)

axes[1, 0].bar(
    x + width / 2,
    direction_summary["Final"],
    width,
    color="seagreen",
    label="After"
)

axes[1, 0].set_xticks(x)
axes[1, 0].set_xticklabels(sectors, rotation=45)

axes[1, 0].set_title("Wind Direction Distribution")
axes[1, 0].set_ylabel("Number of Samples")
axes[1, 0].legend()


# ------------------------------------------
# Grafik 4 - Persentase penghapusan arah angin
# ------------------------------------------

axes[1, 1].bar(
    x,
    direction_summary["Removed_Percent"],
    color="indianred"
)

axes[1, 1].set_xticks(x)
axes[1, 1].set_xticklabels(sectors, rotation=45)

axes[1, 1].set_title("Wind Direction Removal Percentage")
axes[1, 1].set_ylabel("Removed Data (%)")


# Garis rata-rata penghapusan keseluruhan
overall_removed = (
    (len(df) - len(df_final)) /
    len(df) * 100
)

for ax in [axes[0, 1], axes[1, 1]]:

    ax.axhline(
        overall_removed,
        color="black",
        linestyle="--",
        linewidth=1.5,
        label=f"Overall: {overall_removed:.2f}%"
    )

    ax.legend()

for ax in axes.flatten():
    ax.grid(axis="y", alpha=0.3)

plt.suptitle(
    "Impact of Data Preprocessing on Input Distribution",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.savefig("output/Tahap 3/Monthly Wind Direction Analysis")
plt.show()

# ==========================================
# 7. MONTH VS WIND DIRECTION
# ==========================================

# Jumlah data asli
original_matrix = pd.crosstab(
    df["Month"],
    df["Sector"]
).reindex(columns=sectors, fill_value=0)

# Jumlah data setelah filtering
final_matrix = pd.crosstab(
    df_final["Month"],
    df_final["Sector"]
).reindex(
    index=original_matrix.index,
    columns=sectors,
    fill_value=0
)

# Jumlah data yang dihapus
removed_matrix = (
    original_matrix - final_matrix
)

# Persentase penghapusan keseluruhan
removed_percent = (
    removed_matrix /
    original_matrix.replace(0, np.nan)
    * 100
)

print("\n=== ORIGINAL DATA DISTRIBUTION ===")
print(original_matrix.to_string())

print("\n=== TOTAL REMOVAL PERCENTAGE ===")
print(removed_percent.round(2).to_string())

# ==========================================
# 8. MODIFIED IQR ANALYSIS
# ==========================================

# Data yang memenuhi persyaratan IQR
eligible_data = df_clean[
    df_clean["Eligible"]
].copy()

# Data yang dihapus oleh IQR
iqr_removed_data = df_clean[
    df_clean["Outlier"]
].copy()

# Jumlah data eligible
eligible_matrix = pd.crosstab(
    eligible_data["Month"],
    eligible_data["Sector"]
).reindex(
    index=original_matrix.index,
    columns=sectors,
    fill_value=0
)

# Jumlah outlier IQR
iqr_matrix = pd.crosstab(
    iqr_removed_data["Month"],
    iqr_removed_data["Sector"]
).reindex(
    index=original_matrix.index,
    columns=sectors,
    fill_value=0
)

# Persentase penghapusan IQR
iqr_percent = (
    iqr_matrix /
    eligible_matrix.replace(0, np.nan)
    * 100
)

print("\n=== MODIFIED IQR REMOVAL PERCENTAGE ===")
print(iqr_percent.round(2).to_string())

# ==========================================
# 9. HEATMAP VISUALIZATION
# ==========================================

fig, axes = plt.subplots(
    3, 1,
    figsize=(17, 19)
)

matrices = [
    original_matrix,
    removed_percent,
    iqr_percent
]

sample_counts = [
    original_matrix,
    original_matrix,
    eligible_matrix
]

titles = [
    "Original Data Distribution",
    "Total Data Removal Percentage (%)",
    "Modified IQR Removal Percentage (%)"
]

colors = [
    "Blues",
    "YlOrRd",
    "YlOrRd"
]

for i, ax in enumerate(axes):

    matrix = matrices[i].copy()

    # Sembunyikan persentase dengan sampel kecil
    if i > 0:
        matrix = matrix.where(sample_counts[i] >= 30)

    cmap = plt.get_cmap(colors[i]).copy()
    cmap.set_bad("lightgray")

    im = ax.imshow(
        matrix.values,
        aspect="auto",
        cmap=cmap,
        vmin=0
    )

    ax.set_xticks(np.arange(len(sectors)))
    ax.set_xticklabels(sectors)

    ax.set_yticks(np.arange(len(matrix.index)))
    ax.set_yticklabels(
        [months[m - 1] for m in matrix.index]
    )

    ax.set_xlabel("Wind Direction")
    ax.set_ylabel("Month")

    ax.set_title(
        titles[i],
        fontsize=13,
        fontweight="bold"
    )

    max_value = np.nanmax(matrix.values)

    for row in range(matrix.shape[0]):
        for col in range(matrix.shape[1]):

            value = matrix.iloc[row, col]

            if pd.isna(value):
                label = "-"
                text_color = "gray"

            else:
                if i == 0:
                    label = f"{value:.0f}"
                else:
                    label = f"{value:.1f}"

                text_color = (
                    "white"
                    if value > max_value * 0.55
                    else "black"
                )

            ax.text(
                col,
                row,
                label,
                ha="center",
                va="center",
                color=text_color,
                fontsize=8
            )

    fig.colorbar(
        im,
        ax=ax,
        fraction=0.025,
        pad=0.02
    )

plt.suptitle(
    "Month and Wind Direction - Filtering Analysis",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
# ==========================================
# 9. HEATMAP VISUALIZATION
# ==========================================

fig, axes = plt.subplots(
    3, 1,
    figsize=(17, 19)
)

matrices = [
    original_matrix,
    removed_percent,
    iqr_percent
]

sample_counts = [
    original_matrix,
    original_matrix,
    eligible_matrix
]

titles = [
    "Original Data Distribution",
    "Total Data Removal Percentage (%)",
    "Modified IQR Removal Percentage (%)"
]

colors = [
    "Blues",
    "YlOrRd",
    "YlOrRd"
]

for i, ax in enumerate(axes):

    matrix = matrices[i].copy()

    # Sembunyikan persentase dengan sampel kecil
    if i > 0:
        matrix = matrix.where(sample_counts[i] >= 30)

    cmap = plt.get_cmap(colors[i]).copy()
    cmap.set_bad("lightgray")

    im = ax.imshow(
        matrix.values,
        aspect="auto",
        cmap=cmap,
        vmin=0
    )

    ax.set_xticks(np.arange(len(sectors)))
    ax.set_xticklabels(sectors)

    ax.set_yticks(np.arange(len(matrix.index)))
    ax.set_yticklabels(
        [months[m - 1] for m in matrix.index]
    )

    ax.set_xlabel("Wind Direction")
    ax.set_ylabel("Month")

    ax.set_title(
        titles[i],
        fontsize=13,
        fontweight="bold"
    )

    max_value = np.nanmax(matrix.values)

    for row in range(matrix.shape[0]):
        for col in range(matrix.shape[1]):

            value = matrix.iloc[row, col]

            if pd.isna(value):
                label = "-"
                text_color = "gray"

            else:
                if i == 0:
                    label = f"{value:.0f}"
                else:
                    label = f"{value:.1f}"

                text_color = (
                    "white"
                    if value > max_value * 0.55
                    else "black"
                )

            ax.text(
                col,
                row,
                label,
                ha="center",
                va="center",
                color=text_color,
                fontsize=8
            )

    fig.colorbar(
        im,
        ax=ax,
        fraction=0.025,
        pad=0.02
    )

plt.suptitle(
    "Month and Wind Direction - Filtering Analysis",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.savefig("output/Tahap 3/Heatmap Monthly Wind Direction Analysis")
plt.show()

# ==========================================
# 10. VALIDASI POWER CURVE PER MONTH
# ==========================================

selected_sector = "NNE"

selected_months = [1, 7, 8, 12]

fig, axes = plt.subplots(
    2, 2,
    figsize=(16, 11),
    sharex=True,
    sharey=True
)

axes = axes.flatten()

for ax, month in zip(axes, selected_months):

    # Dataset sebelum Modified IQR
    subset = df_clean[
        (df_clean["Month"] == month) &
        (df_clean["Sector"] == selected_sector)
    ]

    # Data dipertahankan
    retained = subset[
        ~subset["Outlier"]
    ]

    # Data dihapus Modified IQR
    rejected = subset[
        subset["Outlier"]
    ]

    # Data zero power yang sebelumnya dihapus
    zero_removed = df[
        (df["Month"] == month) &
        (df["Sector"] == selected_sector) &
        (df["Wind_Speed"] >= 5) &
        (df["Power"] <= 0)
    ]

    # Scatter data dipertahankan
    ax.scatter(
        retained["Wind_Speed"],
        retained["Power"],
        s=12,
        alpha=0.6,
        color="seagreen",
        label=f"Retained ({len(retained)})"
    )

    # Scatter Modified IQR
    ax.scatter(
        rejected["Wind_Speed"],
        rejected["Power"],
        s=16,
        alpha=0.7,
        color="red",
        label=f"IQR Removed ({len(rejected)})"
    )

    # Scatter zero power
    ax.scatter(
        zero_removed["Wind_Speed"],
        zero_removed["Power"],
        s=15,
        alpha=0.6,
        color="darkorange",
        label=f"Zero Removed ({len(zero_removed)})"
    )

    # Median global sebelum Modified IQR
    ax.plot(
        stats.index + 0.25,
        stats["Median"],
        color="navy",
        linewidth=2,
        label="Global Median"
    )

    # Modified IQR Bound
    valid_stats = stats[
        (stats.index >= 5) &
        (stats["Count"] >= 30)
    ]

    ax.plot(
        valid_stats.index + 0.25,
        valid_stats["Final_Bound"],
        color="black",
        linestyle="--",
        linewidth=1.5,
        label="Modified IQR Bound"
    )

    ax.set_title(
        f"{months[month - 1]} - {selected_sector}",
        fontsize=13,
        fontweight="bold"
    )

    ax.set_xlabel("Wind Speed (m/s)")
    ax.set_ylabel("Active Power (kW)")

    ax.set_xlim(0, 26)
    ax.set_ylim(-100, 3900)

    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")

plt.suptitle(
    "Monthly Power Curve Comparison - NNE Sector",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.show()

# ==========================================
# 11. MEDIAN POWER COMPARISON
# ==========================================

for month in selected_months:

    before = df_clean[
        (df_clean["Month"] == month) &
        (df_clean["Sector"] == selected_sector)
    ]

    after = df_final[
        (df_final["Month"] == month) &
        (df_final["Sector"] == selected_sector)
    ]

    comparison = pd.DataFrame()

    comparison["N_Before"] = (
        before.groupby("Wind_Bin").size()
    )

    comparison["N_After"] = (
        after.groupby("Wind_Bin").size()
        .reindex(comparison.index, fill_value=0)
    )

    comparison["Median_Before"] = (
        before.groupby("Wind_Bin")["Power"].median()
    )

    comparison["Median_After"] = (
        after.groupby("Wind_Bin")["Power"].median()
    )

    comparison["Change_kW"] = (
        comparison["Median_After"] -
        comparison["Median_Before"]
    )

    comparison["Change_Percent"] = (
        comparison["Change_kW"] /
        comparison["Median_Before"].replace(0, np.nan)
        * 100
    )

    # Fokus pada bin dengan minimal 10 data awal
    comparison = comparison[
        (comparison["N_Before"] >= 10) &
        (comparison.index >= 5)
    ]

    print(
        f"\n=== {months[month - 1]} "
        f"- {selected_sector} ==="
    )

    print(comparison.round(2).to_string())