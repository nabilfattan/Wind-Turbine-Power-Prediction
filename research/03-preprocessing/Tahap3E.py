import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch


# ==========================================
# CONFIGURATION
# ==========================================

TOLERANCE = 0.10
MIN_SAMPLES = 30
WIND_BIN_SIZE = 0.5
ZERO_THRESHOLD = 5.0
IQR_MULTIPLIER = 1.5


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

df = df.sort_values("Date").reset_index(drop=True)

df["Month"] = df["Date"].dt.month
df["Day"] = df["Date"].dt.day

print("=== RAW DATASET ===")
print("Total data:", len(df))
print("Start date:", df["Date"].min())
print("End date  :", df["Date"].max())

# ==========================================
# 2. MONTHLY BLOCK SPLIT
# ==========================================

conditions = [
    df["Day"].isin([11, 16, 21]),
    df["Day"].between(12, 15),
    df["Day"].between(17, 20)
]

choices = [
    "Gap",
    "Validation",
    "Testing"
]

df["Split"] = np.select(
    conditions,
    choices,
    default="Training"
)

# Membagi dataset
train_raw = df[df["Split"] == "Training"].copy()

val_raw = df[df["Split"] == "Validation"].copy()

test_raw = df[df["Split"] == "Testing"].copy()

gap_data = df[df["Split"] == "Gap"].copy()


# ==========================================
# 3. SPLIT STATISTICS
# ==========================================

total_used = (
    len(train_raw) +
    len(val_raw) +
    len(test_raw)
)

print("\n=== DATASET SPLIT ===")

print("Total raw data :", len(df))
print("Training       :", len(train_raw))
print("Validation     :", len(val_raw))
print("Testing        :", len(test_raw))
print("Gap            :", len(gap_data))
print("Total used     :", total_used)

print("\n=== SPLIT PERCENTAGE ===")

print(
    "Training   :",
    round(len(train_raw) / total_used * 100, 2),
    "%"
)

print(
    "Validation :",
    round(len(val_raw) / total_used * 100, 2),
    "%"
)

print(
    "Testing    :",
    round(len(test_raw) / total_used * 100, 2),
    "%"
)

print(
    "Gap dari raw dataset:",
    round(len(gap_data) / len(df) * 100, 2),
    "%"
)

# ==========================================
# 4. MONTHLY SPLIT DISTRIBUTION
# ==========================================

monthly_split = pd.crosstab(
    df["Month"],
    df["Split"]
)

monthly_split = monthly_split.reindex(
    columns=[
        "Training",
        "Validation",
        "Testing",
        "Gap"
    ],
    fill_value=0
)

monthly_split["Total"] = monthly_split.sum(axis=1)

print("\n=== MONTHLY SPLIT DISTRIBUTION ===")

print(monthly_split.to_string())

# ==========================================
# 5. SPLIT VALIDATION
# ==========================================

train_dates = set(train_raw["Date"].dt.date)
val_dates = set(val_raw["Date"].dt.date)
test_dates = set(test_raw["Date"].dt.date)

print("\n=== DATA LEAKAGE CHECK ===")

print(
    "Train - Validation overlap:",
    len(train_dates & val_dates)
)

print(
    "Train - Test overlap:",
    len(train_dates & test_dates)
)

print(
    "Validation - Test overlap:",
    len(val_dates & test_dates)
)

print(
    "All data accounted:",
    total_used + len(gap_data) == len(df)
)

print(
    "Training months:",
    train_raw["Month"].nunique()
)

print(
    "Validation months:",
    val_raw["Month"].nunique()
)

print(
    "Testing months:",
    test_raw["Month"].nunique()
)

# Pemeriksaan jeda aktual antarblok
used_data = df[df["Split"] != "Gap"].copy()

time_difference = used_data["Date"].diff()

split_change = (
    used_data["Split"] !=
    used_data["Split"].shift()
)

boundary_gaps = time_difference[
    split_change
].dropna()

print("\n=== TIME GAP VALIDATION ===")

print(
    "Minimum time gap:",
    boundary_gaps.min()
)

print(
    "All gaps >= 24 hours:",
    (boundary_gaps >= pd.Timedelta(days=1)).all()
)

# ==========================================
# 6. SPLIT VISUALIZATION
# ==========================================

months = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec"
]

split_mapping = {
    "Training": 0,
    "Validation": 1,
    "Testing": 2,
    "Gap": 3
}

df["Split_Code"] = df["Split"].map(split_mapping)

calendar_matrix = df.pivot_table(
    index="Month",
    columns="Day",
    values="Split_Code",
    aggfunc="first"
)

calendar_matrix = calendar_matrix.reindex(
    index=range(1, 13),
    columns=range(1, 32)
)

colors = [
    "#3498DB",  # Training
    "#F1C40F",  # Validation
    "#E74C3C",  # Testing
    "#BDC3C7"   # Gap
]

cmap = ListedColormap(colors)
cmap.set_bad("white")

fig, axes = plt.subplots(
    2, 1,
    figsize=(17, 11),
    gridspec_kw={"height_ratios": [1.4, 1]}
)

# Calendar heatmap
axes[0].imshow(
    calendar_matrix.values,
    cmap=cmap,
    aspect="auto",
    interpolation="nearest",
    vmin=-0.5,
    vmax=3.5
)

axes[0].set_xticks(np.arange(31))
axes[0].set_xticklabels(np.arange(1, 32))

axes[0].set_yticks(np.arange(12))
axes[0].set_yticklabels(months)

axes[0].set_xlabel("Day of Month")
axes[0].set_ylabel("Month")

axes[0].set_title(
    "Monthly Block Split - 1 Day Gap",
    fontsize=15,
    fontweight="bold"
)

# Garis setiap kotak kalender
axes[0].set_xticks(
    np.arange(-0.5, 31, 1),
    minor=True
)

axes[0].set_yticks(
    np.arange(-0.5, 12, 1),
    minor=True
)

axes[0].grid(
    which="minor",
    color="white",
    linewidth=1.5
)

axes[0].tick_params(
    which="minor",
    bottom=False,
    left=False
)

legend_elements = [
    Patch(facecolor=colors[0], label="Training"),
    Patch(facecolor=colors[1], label="Validation"),
    Patch(facecolor=colors[2], label="Testing"),
    Patch(facecolor=colors[3], label="Gap"),
    Patch(
        facecolor="white",
        edgecolor="gray",
        label="No Data"
    )
]

axes[0].legend(
    handles=legend_elements,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.13),
    ncol=5
)


# ------------------------------------------
# Monthly stacked bar chart
# ------------------------------------------

x = np.arange(12)

bottom = np.zeros(12)

for column, color in zip(
    ["Training", "Validation", "Testing", "Gap"],
    colors
):

    values = monthly_split[
        column
    ].reindex(range(1, 13), fill_value=0).values

    axes[1].bar(
        x,
        values,
        bottom=bottom,
        color=color,
        label=column,
        width=0.7
    )

    bottom += values

axes[1].set_xticks(x)
axes[1].set_xticklabels(months)

axes[1].set_ylabel("Number of Samples")
axes[1].set_xlabel("Month")

axes[1].set_title(
    "Monthly Sample Distribution",
    fontsize=14,
    fontweight="bold"
)

axes[1].legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.15),
    ncol=4
)

axes[1].grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.savefig("output/Tahap 3/Monthly Data Distribution.")
plt.show()

# ==========================================
# 7. DATASET DISTRIBUTION CHECK
# ==========================================

distribution = df[
    df["Split"] != "Gap"
].groupby("Split").agg(

    Total_Data=("Power", "count"),

    Min_Wind=("Wind_Speed", "min"),
    Mean_Wind=("Wind_Speed", "mean"),
    Median_Wind=("Wind_Speed", "median"),
    Max_Wind=("Wind_Speed", "max"),
    Std_Wind=("Wind_Speed", "std"),

    Mean_Power=("Power", "mean"),
    Median_Power=("Power", "median"),
    Max_Power=("Power", "max")
)

print("\n=== DATASET DISTRIBUTION ===")

print(distribution.round(3).to_string())

# ==========================================
# 8. WIND SPEED DISTRIBUTION
# ==========================================

plt.figure(figsize=(13, 6))

bins = np.arange(0, 27, 0.5)

datasets = [
    (train_raw, "Training", "#3498DB"),
    (val_raw, "Validation", "#E5A000"),
    (test_raw, "Testing", "#E74C3C")
]

for data, label, color in datasets:

    plt.hist(
        data["Wind_Speed"],
        bins=bins,
        density=True,
        histtype="step",
        linewidth=2,
        color=color,
        label=label
    )

plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Probability Density")

plt.title(
    "Wind Speed Distribution Across Dataset Splits",
    fontsize=14,
    fontweight="bold"
)

plt.xticks(np.arange(0, 27, 1))

plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("output/Tahap 3/Wind Speed data split distribution.")
plt.show()