import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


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

print("Dataset awal:", df.shape)

# ==========================================
# 2. PREPROCESSING FUNCTION
# ==========================================

def preprocessing(data):

    data = data.copy()

    # Konversi daya negatif menjadi nol
    data["Power"] = data["Power"].clip(lower=0)

    # Zero power filtering
    zero_mask = (
        (data["Wind_Speed"] >= ZERO_THRESHOLD) &
        (data["Power"] == 0)
    )

    data = data[~zero_mask].copy()

    # Wind bin
    data["Wind_Bin"] = (
        np.floor(
            data["Wind_Speed"] / WIND_BIN_SIZE
        ) * WIND_BIN_SIZE
    )

    # Statistik IQR
    stats = data.groupby("Wind_Bin").agg(
        Count=("Power", "count"),
        Q1=("Power", lambda x: x.quantile(0.25)),
        Median=("Power", "median"),
        Q3=("Power", lambda x: x.quantile(0.75))
    )

    stats["IQR"] = stats["Q3"] - stats["Q1"]

    stats["Lower_IQR"] = (
        stats["Q1"] -
        IQR_MULTIPLIER * stats["IQR"]
    ).clip(lower=0)

    # Modified IQR
    stats["Relative_Bound"] = (
        stats["Median"] * (1 - TOLERANCE)
    )

    stats["Final_Bound"] = np.minimum(
        stats["Lower_IQR"],
        stats["Relative_Bound"]
    )

    data = data.join(
        stats[["Count", "Final_Bound"]],
        on="Wind_Bin"
    )

    # Deteksi lower outlier
    outlier_mask = (
        (data["Wind_Speed"] >= ZERO_THRESHOLD) &
        (data["Count"] >= MIN_SAMPLES) &
        (data["Power"] < data["Final_Bound"])
    )

    data = data[~outlier_mask].copy()

    # Menghapus kolom bantu
    data = data.drop(
        columns=["Count", "Final_Bound", "Wind_Bin"]
    )

    return data.reset_index(drop=True)


# Preprocessing eksploratif
df_clean = preprocessing(df)

print("Dataset setelah preprocessing:", df_clean.shape)

# ==========================================
# 3. FEATURE ENGINEERING FUNCTION
# ==========================================

def feature_engineering(data):

    data = data.copy()

    # Wind Direction Encoding
    direction_rad = np.deg2rad(
        data["Wind_Direction"] % 360
    )

    data["Direction_Sin"] = np.sin(direction_rad)

    data["Direction_Cos"] = np.cos(direction_rad)

    # Month Encoding
    month_rad = (
        2 * np.pi * (data["Month"] - 1) / 12
    )

    data["Month_Sin"] = np.sin(month_rad)

    data["Month_Cos"] = np.cos(month_rad)

    return data


df_features = feature_engineering(df_clean)

print("\n=== FEATURE ENGINEERING RESULT ===")

print(
    df_features[
        [
            "Wind_Speed",
            "Wind_Direction",
            "Direction_Sin",
            "Direction_Cos",
            "Month",
            "Month_Sin",
            "Month_Cos",
            "Power"
        ]
    ].head(10).round(4).to_string(index=False)
)

# ==========================================
# 4. FEATURE AND TARGET SELECTION
# ==========================================

feature_columns = [
    "Wind_Speed",
    "Direction_Sin",
    "Direction_Cos",
    "Month_Sin",
    "Month_Cos"
]

target_column = "Power"

X = df_features[feature_columns].copy()

y = df_features[target_column].copy()

print("\n=== FEATURE INFORMATION ===")

print("X shape:", X.shape)
print("y shape:", y.shape)

print("\nInput features:")

for i, column in enumerate(feature_columns, start=1):
    print(f"{i}. {column}")

print("\nTarget:", target_column)

print("\n=== FEATURE STATISTICS ===")

print(X.describe().round(4).to_string())

print("\n=== MISSING VALUES ===")

print(X.isnull().sum())
print("Target missing:", y.isnull().sum())

# ==========================================
# 5. ENCODING VALIDATION
# ==========================================

direction_check = (
    X["Direction_Sin"] ** 2 +
    X["Direction_Cos"] ** 2
)

month_check = (
    X["Month_Sin"] ** 2 +
    X["Month_Cos"] ** 2
)

print("\n=== ENCODING VALIDATION ===")

print(
    "Direction encoding valid:",
    np.allclose(direction_check, 1.0)
)

print(
    "Month encoding valid:",
    np.allclose(month_check, 1.0)
)

print(
    "All features finite:",
    np.isfinite(X.to_numpy()).all()
)

print(
    "Direction range valid:",
    df_features["Wind_Direction"].between(0, 360).all()
)

print(
    "Month range valid:",
    df_features["Month"].between(1, 12).all()
)

# ==========================================
# 6. CYCLICAL ENCODING VISUALIZATION
# ==========================================

fig, axes = plt.subplots(
    2, 2,
    figsize=(15, 12)
)

# ------------------------------------------
# Grafik 1 - Direction Sin dan Cos
# ------------------------------------------

angles = np.arange(0, 361)

axes[0, 0].plot(
    angles,
    np.sin(np.deg2rad(angles)),
    label="Direction Sin",
    color="steelblue",
    linewidth=2
)

axes[0, 0].plot(
    angles,
    np.cos(np.deg2rad(angles)),
    label="Direction Cos",
    color="indianred",
    linewidth=2
)

axes[0, 0].set_title("Wind Direction Encoding")
axes[0, 0].set_xlabel("Wind Direction (Degree)")
axes[0, 0].set_ylabel("Encoded Value")
axes[0, 0].set_xticks(np.arange(0, 361, 45))
axes[0, 0].legend()


# ------------------------------------------
# Grafik 2 - Wind Direction Circular
# ------------------------------------------

sectors = [
    "N", "NNE", "NE", "ENE",
    "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW",
    "W", "WNW", "NW", "NNW"
]

theta = np.linspace(0, 2 * np.pi, 360)

axes[0, 1].plot(
    np.sin(theta),
    np.cos(theta),
    color="gray",
    linestyle="--",
    alpha=0.6
)

for i, sector in enumerate(sectors):

    angle = np.deg2rad(i * 22.5)

    x = np.sin(angle)
    y_coord = np.cos(angle)

    axes[0, 1].scatter(
        x,
        y_coord,
        s=70,
        color="steelblue"
    )

    axes[0, 1].text(
        x * 1.17,
        y_coord * 1.17,
        sector,
        ha="center",
        va="center",
        fontweight="bold"
    )

axes[0, 1].set_title("Circular Wind Direction")
axes[0, 1].set_xlabel("Direction Sin")
axes[0, 1].set_ylabel("Direction Cos")
axes[0, 1].set_aspect("equal")
axes[0, 1].set_xlim(-1.35, 1.35)
axes[0, 1].set_ylim(-1.35, 1.35)


# ------------------------------------------
# Grafik 3 - Month Sin dan Cos
# ------------------------------------------

months = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec"
]

month_number = np.arange(1, 13)

month_angle = (
    2 * np.pi * (month_number - 1) / 12
)

axes[1, 0].plot(
    month_number,
    np.sin(month_angle),
    marker="o",
    color="steelblue",
    linewidth=2,
    label="Month Sin"
)

axes[1, 0].plot(
    month_number,
    np.cos(month_angle),
    marker="o",
    color="indianred",
    linewidth=2,
    label="Month Cos"
)

axes[1, 0].set_xticks(month_number)
axes[1, 0].set_xticklabels(months)

axes[1, 0].set_title("Month Encoding")
axes[1, 0].set_xlabel("Month")
axes[1, 0].set_ylabel("Encoded Value")
axes[1, 0].legend()


# ------------------------------------------
# Grafik 4 - Month Circular
# ------------------------------------------

axes[1, 1].plot(
    np.sin(theta),
    np.cos(theta),
    color="gray",
    linestyle="--",
    alpha=0.6
)

for i, month in enumerate(months):

    angle = 2 * np.pi * i / 12

    x = np.sin(angle)
    y_coord = np.cos(angle)

    axes[1, 1].scatter(
        x,
        y_coord,
        s=80,
        color="seagreen"
    )

    axes[1, 1].text(
        x * 1.17,
        y_coord * 1.17,
        month,
        ha="center",
        va="center",
        fontweight="bold"
    )

axes[1, 1].set_title("Circular Month Representation")
axes[1, 1].set_xlabel("Month Sin")
axes[1, 1].set_ylabel("Month Cos")
axes[1, 1].set_aspect("equal")
axes[1, 1].set_xlim(-1.35, 1.35)
axes[1, 1].set_ylim(-1.35, 1.35)


# ------------------------------------------
# Layout
# ------------------------------------------

for ax in axes.flatten():
    ax.grid(alpha=0.3)
    ax.axhline(0, color="black", linewidth=0.5)

plt.suptitle(
    "Feature Engineering - Cyclical Encoding",
    fontsize=17,
    fontweight="bold"
)

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.savefig("output/Tahap 3/Feature Engineering")
plt.show()