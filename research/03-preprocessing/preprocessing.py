import pandas as pd
import numpy as np
from pathlib import Path


# ==========================================
# CONFIGURATION
# ==========================================

DATASET_PATH = Path(__file__).parent / "dataset" / "T1.csv"

TOLERANCE = 0.10
MIN_SAMPLES = 30
WIND_BIN_SIZE = 0.5
ZERO_THRESHOLD = 5.0
IQR_MULTIPLIER = 1.5

FEATURE_COLUMNS = [
    "Wind_Speed",
    "Direction_Sin",
    "Direction_Cos",
    "Month_Sin",
    "Month_Cos"
]

TARGET_COLUMN = "Power"

# ==========================================
# 1. LOAD DATASET
# ==========================================

def load_dataset():

    df = pd.read_csv(DATASET_PATH)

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

    if df["Date"].duplicated().any():
        raise ValueError("Terdapat timestamp duplikat")

    return df

# ==========================================
# 2. MONTHLY BLOCK SPLIT
# ==========================================

def split_dataset(df):

    data = df.copy()

    conditions = [
        data["Day"].isin([11, 16, 21]),
        data["Day"].between(12, 15),
        data["Day"].between(17, 20)
    ]

    choices = [
        "Gap",
        "Validation",
        "Testing"
    ]

    data["Split"] = np.select(
        conditions,
        choices,
        default="Training"
    )

    train = data[
        data["Split"] == "Training"
    ].copy()

    val = data[
        data["Split"] == "Validation"
    ].copy()

    test = data[
        data["Split"] == "Testing"
    ].copy()

    gap = data[
        data["Split"] == "Gap"
    ].copy()

    return train, val, test, gap

# ==========================================
# 3. INITIAL CLEANING
# ==========================================

def initial_cleaning(df):

    data = df.copy()

    # Negative power menjadi nol
    data["Power"] = data["Power"].clip(lower=0)

    # Zero power filtering
    zero_mask = (
        (data["Wind_Speed"] >= ZERO_THRESHOLD) &
        (data["Power"] == 0)
    )

    data = data[~zero_mask].copy()

    # Wind speed binning
    data["Wind_Bin"] = (
        np.floor(
            data["Wind_Speed"] / WIND_BIN_SIZE
        ) * WIND_BIN_SIZE
    )

    return data

# ==========================================
# 4. FIT MODIFIED IQR
# ==========================================

def fit_iqr(train):

    stats = train.groupby("Wind_Bin").agg(
        Count=("Power", "count"),
        Q1=("Power", lambda x: x.quantile(0.25)),
        Median=("Power", "median"),
        Q3=("Power", lambda x: x.quantile(0.75))
    )

    stats["IQR"] = (
        stats["Q3"] - stats["Q1"]
    )

    stats["Lower_IQR"] = (
        stats["Q1"] -
        IQR_MULTIPLIER * stats["IQR"]
    ).clip(lower=0)

    stats["Relative_Bound"] = (
        stats["Median"] * (1 - TOLERANCE)
    )

    stats["Final_Bound"] = np.minimum(
        stats["Lower_IQR"],
        stats["Relative_Bound"]
    )

    return stats

# ==========================================
# 5. APPLY MODIFIED IQR
# ==========================================

def apply_iqr(df, stats):

    data = df.copy()

    data = data.join(
        stats[["Count", "Final_Bound"]],
        on="Wind_Bin"
    )

    # Hanya evaluasi bin yang didukung
    # oleh minimal 30 sampel training
    eligible = (
        (data["Wind_Speed"] >= ZERO_THRESHOLD) &
        (data["Count"] >= MIN_SAMPLES) &
        data["Final_Bound"].notna()
    )

    outlier_mask = (
        eligible &
        (data["Power"] < data["Final_Bound"])
    )

    data = data[~outlier_mask].copy()

    data = data.drop(
        columns=[
            "Wind_Bin",
            "Count",
            "Final_Bound"
        ]
    )

    return data

# ==========================================
# 6. FEATURE ENGINEERING
# ==========================================

def feature_engineering(df):

    data = df.copy()

    # Direction encoding
    direction_rad = np.deg2rad(
        data["Wind_Direction"] % 360
    )

    data["Direction_Sin"] = np.sin(direction_rad)
    data["Direction_Cos"] = np.cos(direction_rad)

    # Month encoding
    month_rad = (
        2 * np.pi * (data["Month"] - 1) / 12
    )

    data["Month_Sin"] = np.sin(month_rad)
    data["Month_Cos"] = np.cos(month_rad)

    return data

# ==========================================
# 7. PREPARE DATASET
# ==========================================

def prepare_dataset():

    # Load dataset
    df = load_dataset()

    # Split sebelum cleaning
    train_raw, val_raw, test_raw, gap = (
        split_dataset(df)
    )

    # Initial cleaning
    train_initial = initial_cleaning(train_raw)
    val_initial = initial_cleaning(val_raw)
    test_initial = initial_cleaning(test_raw)

    # FIT IQR HANYA DARI TRAINING
    iqr_stats = fit_iqr(train_initial)

    # Apply batas yang sama
    train = apply_iqr(train_initial, iqr_stats)
    val = apply_iqr(val_initial, iqr_stats)
    test = apply_iqr(test_initial, iqr_stats)

    # Statistik preprocessing
    summary = pd.DataFrame({
        "Dataset": [
            "Training",
            "Validation",
            "Testing"
        ],

        "Raw": [
            len(train_raw),
            len(val_raw),
            len(test_raw)
        ],

        "After_Initial": [
            len(train_initial),
            len(val_initial),
            len(test_initial)
        ],

        "Final": [
            len(train),
            len(val),
            len(test)
        ]
    })

    summary["Zero_Removed"] = (
        summary["Raw"] -
        summary["After_Initial"]
    )

    summary["IQR_Removed"] = (
        summary["After_Initial"] -
        summary["Final"]
    )

    summary["Retention_Percent"] = (
        summary["Final"] /
        summary["Raw"] * 100
    )

    # Feature engineering
    train = feature_engineering(train)
    val = feature_engineering(val)
    test = feature_engineering(test)

    # Dataset seluruh kondisi operasional
    val_all = feature_engineering(val_raw)
    test_all = feature_engineering(test_raw)

    # Menyimpan hasil dalam dictionary
    datasets = {

        "X_train": train[FEATURE_COLUMNS].copy(),
        "y_train": train[TARGET_COLUMN].copy(),

        "X_val": val[FEATURE_COLUMNS].copy(),
        "y_val": val[TARGET_COLUMN].copy(),

        "X_test": test[FEATURE_COLUMNS].copy(),
        "y_test": test[TARGET_COLUMN].copy(),

        "X_val_all": val_all[FEATURE_COLUMNS].copy(),
        "y_val_all": val_all[TARGET_COLUMN].copy(),

        "X_test_all": test_all[FEATURE_COLUMNS].copy(),
        "y_test_all": test_all[TARGET_COLUMN].copy(),

        "train_df": train,
        "val_df": val,
        "test_df": test,

        "summary": summary,
        "iqr_stats": iqr_stats,
        "gap_count": len(gap)
    }

    return datasets

# ==========================================
# 8. MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    data = prepare_dataset()

    print("\n=== PREPROCESSING SUMMARY ===")

    print(
        data["summary"]
        .round(2)
        .to_string(index=False)
    )

    print("\nGap data:", data["gap_count"])

    print("\n=== FINAL DATASET SHAPE ===")

    for key in [
        "X_train",
        "y_train",
        "X_val",
        "y_val",
        "X_test",
        "y_test",
        "X_val_all",
        "y_val_all",
        "X_test_all",
        "y_test_all"
    ]:

        print(f"{key:15} : {data[key].shape}")

    print("\n=== DATA VALIDATION ===")

    for split in [
        "train",
        "val",
        "test",
        "val_all",
        "test_all"
    ]:

        X = data[f"X_{split}"]
        y = data[f"y_{split}"]

        print(f"\n{split.upper()}")

        print(
            "Missing features:",
            X.isna().sum().sum()
        )

        print(
            "Missing target:",
            y.isna().sum()
        )

        print(
            "Features finite:",
            np.isfinite(X.to_numpy()).all()
        )

        print(
            "Target finite:",
            np.isfinite(y.to_numpy()).all()
        )

        print(
            "Matching index:",
            X.index.equals(y.index)
        )

    print("\n=== FINAL DATA DISTRIBUTION ===")

    distribution = []

    for split in ["train", "val", "test"]:

        X = data[f"X_{split}"]
        y = data[f"y_{split}"]

        distribution.append({
            "Dataset": split.upper(),
            "Samples": len(X),
            "Mean_Wind": X["Wind_Speed"].mean(),
            "Median_Wind": X["Wind_Speed"].median(),
            "Mean_Power": y.mean(),
            "Median_Power": y.median(),
            "Max_Power": y.max()
        })

    distribution = pd.DataFrame(distribution)

    print(
        distribution
        .round(3)
        .to_string(index=False)
    )

    print("\n=== FEATURE PREVIEW ===")

    print(
        data["X_train"]
        .head()
        .round(4)
        .to_string(index=False)
    )