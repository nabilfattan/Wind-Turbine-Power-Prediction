import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from preprocessing import prepare_dataset


# ==================================================
# 1. LOAD DATASET
# ==================================================

data = prepare_dataset()

X_train = data["X_train"]
y_train = data["y_train"]

X_val = data["X_val"]
y_val = data["y_val"]

X_test = data["X_test"]
y_test = data["y_test"]

RATED_POWER = 3600


print("\n=== DATASET INFORMATION ===")

print("Training   :", X_train.shape)
print("Validation :", X_val.shape)
print("Testing    :", X_test.shape)


# ==================================================
# 2. FINAL MODEL
# ==================================================

model = RandomForestRegressor(
    n_estimators=200,
    max_depth=None,
    min_samples_leaf=10,
    max_features=0.8,
    bootstrap=True,
    random_state=42,
    n_jobs=-1
)


# ==================================================
# 3. TRAINING
# ==================================================

print("\nTraining Random Forest...")

model.fit(X_train, y_train)

print("Training Completed")


# ==================================================
# 4. PREDICTION
# ==================================================

pred_train = model.predict(X_train)
pred_val = model.predict(X_val)
pred_test = model.predict(X_test)


# ==================================================
# 5. EVALUATION FUNCTION
# ==================================================

def evaluate_model(y_actual, y_pred):

    y_actual = np.asarray(y_actual).ravel()
    y_pred = np.asarray(y_pred).ravel()

    mae = mean_absolute_error(
        y_actual,
        y_pred
    )

    rmse = np.sqrt(
        mean_squared_error(y_actual, y_pred)
    )

    r2 = r2_score(
        y_actual,
        y_pred
    )

    nmae = (mae / RATED_POWER) * 100

    nrmse = (rmse / RATED_POWER) * 100

    mbe = np.mean(y_pred - y_actual)

    return {
        "MAE (kW)": mae,
        "RMSE (kW)": rmse,
        "R2": r2,
        "NMAE (%)": nmae,
        "NRMSE (%)": nrmse,
        "MBE (kW)": mbe
    }


# ==================================================
# 6. MODEL EVALUATION
# ==================================================

results = pd.DataFrame({

    "Training": evaluate_model(
        y_train,
        pred_train
    ),

    "Validation": evaluate_model(
        y_val,
        pred_val
    ),

    "Testing": evaluate_model(
        y_test,
        pred_test
    )

}).T


print("\n=== FINAL MODEL EVALUATION ===")

print(results.round(6).to_string())


# ==================================================
# 7. GENERALIZATION ANALYSIS
# ==================================================

train_rmse = results.loc["Training", "RMSE (kW)"]
val_rmse = results.loc["Validation", "RMSE (kW)"]
test_rmse = results.loc["Testing", "RMSE (kW)"]

gap_train_test = test_rmse - train_rmse

gap_val_test = test_rmse - val_rmse

relative_gap = (
    (test_rmse - val_rmse) / val_rmse
) * 100


print("\n=== GENERALIZATION ANALYSIS ===")

print(f"Train - Test RMSE Gap : {gap_train_test:.4f} kW")
print(f"Val - Test RMSE Gap   : {gap_val_test:.4f} kW")
print(f"Relative RMSE Change  : {relative_gap:.4f} %")


# ==================================================
# 8. ERROR STATISTICS
# ==================================================

actual = np.asarray(y_test).ravel()

error = pred_test - actual

absolute_error = np.abs(error)


print("\n=== TESTING ERROR STATISTICS ===")

print(f"Minimum Error  : {error.min():.4f} kW")
print(f"Maximum Error  : {error.max():.4f} kW")
print(f"Mean Error     : {error.mean():.4f} kW")
print(f"Std Error      : {error.std():.4f} kW")

print(f"Median AE      : {np.median(absolute_error):.4f} kW")
print(f"Maximum AE     : {absolute_error.max():.4f} kW")

print(f"P90 Error      : {np.percentile(absolute_error, 90):.4f} kW")
print(f"P95 Error      : {np.percentile(absolute_error, 95):.4f} kW")
print(f"P99 Error      : {np.percentile(absolute_error, 99):.4f} kW")

# ==================================================
# 9. RESIDUAL DATA PREPARATION
# ==================================================

from scipy import stats
from scipy.stats import gaussian_kde

X_test_array = np.asarray(X_test)

wind_speed = X_test_array[:, 0]

direction_sin = X_test_array[:, 1]
direction_cos = X_test_array[:, 2]

month_sin = X_test_array[:, 3]
month_cos = X_test_array[:, 4]


# Mengembalikan arah angin ke derajat

wind_direction = (
    np.degrees(
        np.arctan2(direction_sin, direction_cos)
    ) + 360
) % 360


# Mengembalikan encoding bulan ke angka 1-12

month = (
    np.rint(
        np.arctan2(month_sin, month_cos)
        * 12 / (2 * np.pi)
    ).astype(int) % 12
) + 1


# Membuat dataframe untuk investigasi

residual_df = pd.DataFrame({

    "Wind_Speed": wind_speed,
    "Wind_Direction": wind_direction,
    "Month": month,
    "Actual": actual,
    "Predicted": pred_test,
    "Error": error,
    "Absolute_Error": absolute_error,
    "Squared_Error": error ** 2

})


print("\n=== RESIDUAL DATAFRAME ===")

print(
    residual_df.head(10)
    .round(3)
    .to_string()
)

# ==================================================
# 10. RESIDUAL STATISTICAL ANALYSIS
# ==================================================

mean_error = np.mean(error)

median_error = np.median(error)

std_error = np.std(error)

skewness = stats.skew(error)

kurtosis = stats.kurtosis(error)


print("\n=== RESIDUAL STATISTICS ===")

print(f"Mean Error     : {mean_error:.6f} kW")
print(f"Median Error   : {median_error:.6f} kW")
print(f"Std Deviation  : {std_error:.6f} kW")
print(f"Skewness       : {skewness:.6f}")
print(f"Kurtosis       : {kurtosis:.6f}")


# Normality Test

normal_stat, normal_p = stats.normaltest(error)

print("\n=== NORMALITY TEST ===")

print(f"Statistic : {normal_stat:.6f}")
print(f"P-Value   : {normal_p:.6e}")

if normal_p < 0.05:

    print("Normality assumption rejected")

else:

    print("Normality assumption not rejected")

# ==================================================
# 11. PREDICTION BIAS ANALYSIS
# ==================================================

over = residual_df[
    residual_df["Error"] > 0
]

under = residual_df[
    residual_df["Error"] < 0
]

perfect = residual_df[
    residual_df["Error"] == 0
]

total = len(residual_df)


print("\n=== PREDICTION BIAS ANALYSIS ===")

print(f"Total Data          : {total}")

print(
    f"Overprediction      : {len(over)} "
    f"({len(over)/total*100:.2f}%)"
)

print(
    f"Underprediction     : {len(under)} "
    f"({len(under)/total*100:.2f}%)"
)

print(
    f"Perfect Prediction  : {len(perfect)} "
    f"({len(perfect)/total*100:.2f}%)"
)

print(
    f"Mean Overprediction : "
    f"{over['Error'].mean():.4f} kW"
)

print(
    f"Mean Underprediction: "
    f"{under['Error'].mean():.4f} kW"
)

# ==================================================
# 12. ERROR TOLERANCE ANALYSIS
# ==================================================

thresholds = [
    10, 25, 50, 75, 100,
    150, 200, 250, 300,
    400, 500
]

tolerance_results = []

for threshold in thresholds:

    count = np.sum(
        absolute_error <= threshold
    )

    percentage = count / total * 100

    tolerance_results.append({

        "Tolerance_kW": threshold,
        "Count": count,
        "Percentage": percentage,
        "Rated_Percent": (
            threshold / RATED_POWER * 100
        )

    })


tolerance_df = pd.DataFrame(
    tolerance_results
)


print("\n=== ERROR TOLERANCE ANALYSIS ===")

print(
    tolerance_df.round(4)
    .to_string(index=False)
)

# ==================================================
# 13. EXTREME ERROR CONTRIBUTION
# ==================================================

sorted_df = residual_df.sort_values(
    by="Absolute_Error",
    ascending=False
)

total_squared_error = (
    residual_df["Squared_Error"].sum()
)

extreme_results = []

for percentage in [1, 2, 5, 10, 20]:

    n = int(
        np.ceil(total * percentage / 100)
    )

    extreme_data = sorted_df.iloc[:n]

    remaining_data = sorted_df.iloc[n:]

    contribution = (
        extreme_data["Squared_Error"].sum()
        / total_squared_error
        * 100
    )

    remaining_rmse = np.sqrt(
        remaining_data["Squared_Error"].mean()
    )

    remaining_mae = (
        remaining_data["Absolute_Error"].mean()
    )

    extreme_results.append({

        "Worst_Percent": percentage,
        "Data_Count": n,
        "SSE_Contribution": contribution,
        "Remaining_RMSE": remaining_rmse,
        "Remaining_MAE": remaining_mae

    })


extreme_df = pd.DataFrame(
    extreme_results
)


print("\n=== EXTREME ERROR CONTRIBUTION ===")

print(
    extreme_df.round(4)
    .to_string(index=False)
)

# ==================================================
# 14. WORST PREDICTION ANALYSIS
# ==================================================

print("\n=== TOP 20 WORST PREDICTIONS ===")

print(

    sorted_df[[
        "Wind_Speed",
        "Wind_Direction",
        "Month",
        "Actual",
        "Predicted",
        "Error",
        "Absolute_Error"
    ]]

    .head(20)
    .round(3)
    .to_string()

)


print("\n=== TOP 10 OVERPREDICTIONS ===")

print(

    residual_df.nlargest(
        10, "Error"
    )[[
        "Wind_Speed",
        "Wind_Direction",
        "Month",
        "Actual",
        "Predicted",
        "Error"
    ]]

    .round(3)
    .to_string()

)


print("\n=== TOP 10 UNDERPREDICTIONS ===")

print(

    residual_df.nsmallest(
        10, "Error"
    )[[
        "Wind_Speed",
        "Wind_Direction",
        "Month",
        "Actual",
        "Predicted",
        "Error"
    ]]

    .round(3)
    .to_string()

)

# ==================================================
# 15. RESIDUAL ANALYSIS VISUALIZATION
# ==================================================

fig, axes = plt.subplots(
    2, 2,
    figsize=(16, 10)
)


plots = [

    (
        pred_test,
        "Predicted Power (kW)",
        "Residual vs Predicted",
        "royalblue"
    ),

    (
        actual,
        "Actual Power (kW)",
        "Residual vs Actual",
        "seagreen"
    ),

    (
        wind_speed,
        "Wind Speed (m/s)",
        "Residual vs Wind Speed",
        "darkorange"
    ),

    (
        wind_direction,
        "Wind Direction (°)",
        "Residual vs Wind Direction",
        "mediumpurple"
    )

]


for ax, (x, xlabel, title, color) in zip(
    axes.flatten(), plots
):

    ax.scatter(
        x,
        error,
        s=10,
        alpha=0.35,
        color=color
    )

    ax.axhline(
        0,
        color="red",
        linestyle="--",
        linewidth=1.5,
        label="Zero Error"
    )

    ax.axhline(
        mean_error,
        color="black",
        linestyle=":",
        linewidth=1.5,
        label="Mean Error"
    )

    ax.set_xlabel(xlabel)
    ax.set_ylabel("Prediction Error (kW)")

    ax.set_title(
        title,
        fontweight="bold"
    )

    ax.grid(alpha=0.3)
    ax.legend()


fig.suptitle(
    "Random Forest - Residual Analysis",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.show(block=True)

# ==================================================
# 16. RESIDUAL DISTRIBUTION
# ==================================================

fig, axes = plt.subplots(
    1, 2,
    figsize=(16, 6)
)


# Histogram

axes[0].hist(
    error,
    bins=80,
    density=True,
    alpha=0.55,
    color="royalblue",
    edgecolor="white",
    label="Residual Histogram"
)


# Kernel Density Estimation

kde = gaussian_kde(error)

x_range = np.linspace(
    error.min(),
    error.max(),
    1000
)

axes[0].plot(
    x_range,
    kde(x_range),
    color="darkorange",
    linewidth=2,
    label="KDE"
)


# Normal Distribution Comparison

normal_curve = stats.norm.pdf(
    x_range,
    mean_error,
    std_error
)

axes[0].plot(
    x_range,
    normal_curve,
    color="red",
    linestyle="--",
    linewidth=2,
    label="Normal Distribution"
)

axes[0].axvline(
    0,
    color="black",
    linestyle=":"
)

axes[0].set_title(
    "Residual Distribution",
    fontweight="bold"
)

axes[0].set_xlabel("Error (kW)")
axes[0].set_ylabel("Probability Density")

axes[0].legend()
axes[0].grid(alpha=0.3)


# Q-Q Plot

stats.probplot(
    error,
    dist="norm",
    plot=axes[1]
)

axes[1].set_title(
    "Normal Q-Q Plot",
    fontweight="bold"
)

axes[1].grid(alpha=0.3)


fig.suptitle(
    "Random Forest - Error Distribution",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.show(block=True)

# ==================================================
# 17. CUMULATIVE ERROR DISTRIBUTION
# ==================================================

sorted_error = np.sort(
    absolute_error
)

cumulative_probability = (
    np.arange(1, len(sorted_error) + 1)
    / len(sorted_error)
    * 100
)


plt.figure(figsize=(12, 7))

plt.plot(
    sorted_error,
    cumulative_probability,
    color="royalblue",
    linewidth=2.5,
    label="Empirical CDF"
)


percentiles = [50, 80, 90, 95, 99]

colors = [
    "green",
    "orange",
    "red",
    "purple",
    "black"
]


for p, color in zip(percentiles, colors):

    value = np.percentile(
        absolute_error, p
    )

    plt.vlines(
        value,
        0,
        p,
        color=color,
        linestyle="--",
        alpha=0.7
    )

    plt.hlines(
        p,
        0,
        value,
        color=color,
        linestyle="--",
        alpha=0.7
    )

    plt.scatter(
        value,
        p,
        color=color,
        s=55,
        label=f"P{p} = {value:.2f} kW"
    )


plt.xlabel("Absolute Error (kW)")
plt.ylabel("Cumulative Probability (%)")

plt.title(
    "Random Forest - Cumulative Error Distribution",
    fontweight="bold"
)

plt.xlim(left=0)
plt.ylim(0, 103)

plt.grid(alpha=0.3)
plt.legend(loc="lower right")

plt.tight_layout()
plt.show(block=True)

# ==================================================
# 18. EXTREME ERROR POWER CURVE
# ==================================================

threshold_95 = np.percentile(
    absolute_error, 95
)

threshold_99 = np.percentile(
    absolute_error, 99
)


normal_mask = absolute_error < threshold_95

high_mask = (
    (absolute_error >= threshold_95)
    &
    (absolute_error < threshold_99)
)

extreme_mask = absolute_error >= threshold_99


plt.figure(figsize=(14, 8))


plt.scatter(
    wind_speed[normal_mask],
    actual[normal_mask],
    s=10,
    alpha=0.2,
    color="steelblue",
    label="Below P95"
)


plt.scatter(
    wind_speed[high_mask],
    actual[high_mask],
    s=25,
    alpha=0.75,
    color="darkorange",
    label="P95 - P99"
)


plt.scatter(
    wind_speed[extreme_mask],
    actual[extreme_mask],
    s=45,
    alpha=0.9,
    color="red",
    edgecolor="black",
    linewidth=0.4,
    label="Above P99"
)


# Garis penghubung aktual dengan prediksi
# untuk 1% error terbesar

plt.vlines(
    wind_speed[extreme_mask],
    actual[extreme_mask],
    pred_test[extreme_mask],
    color="red",
    alpha=0.4,
    linewidth=1
)


plt.scatter(
    wind_speed[extreme_mask],
    pred_test[extreme_mask],
    marker="x",
    color="black",
    s=35,
    label="Extreme Sample Prediction"
)


plt.axhline(
    RATED_POWER,
    color="black",
    linestyle="--",
    label="Rated Power"
)


plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Power (kW)")

plt.title(
    "Random Forest - Extreme Error Investigation",
    fontsize=15,
    fontweight="bold"
)

plt.grid(alpha=0.3)
plt.legend()

plt.tight_layout()
plt.show(block=True)

# ==================================================
# 19. SAVE RESIDUAL DATA
# ==================================================

from pathlib import Path

output_dir = Path("output/tahap5b")

output_dir.mkdir(
    parents=True,
    exist_ok=True
)


residual_df.to_csv(
    output_dir / "residual_testing.csv",
    index=False
)

tolerance_df.to_csv(
    output_dir / "error_tolerance.csv",
    index=False
)

extreme_df.to_csv(
    output_dir / "extreme_contribution.csv",
    index=False
)

sorted_df.head(100).to_csv(
    output_dir / "worst_100_predictions.csv",
    index=False
)


print("\n=== ANALYSIS COMPLETED ===")

print("Residual analysis saved successfully.")