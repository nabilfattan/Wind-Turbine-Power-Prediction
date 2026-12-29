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
# 9. VISUALIZATION - MODEL PERFORMANCE
# ==================================================

colors = [
    "royalblue",
    "darkorange",
    "seagreen"
]

metrics = [
    "MAE (kW)",
    "RMSE (kW)",
    "R2",
    "NMAE (%)",
    "NRMSE (%)",
    "MBE (kW)"
]

fig, axes = plt.subplots(
    2, 3,
    figsize=(16, 9)
)

for ax, metric in zip(axes.flatten(), metrics):

    bars = ax.bar(
        results.index,
        results[metric],
        color=colors,
        width=0.65
    )

    ax.set_title(metric, fontweight="bold")

    ax.grid(
        axis="y",
        alpha=0.3
    )

    ax.set_axisbelow(True)

    ax.margins(y=0.2)

    if metric == "MBE (kW)":
        ax.axhline(0, color="black", linewidth=0.8)

    for bar in bars:

        value = bar.get_height()

        label = (
            f"{value:.6f}"
            if metric == "R2"
            else f"{value:.3f}"
        )

        ax.annotate(
            label,
            xy=(
                bar.get_x() + bar.get_width() / 2,
                value
            ),
            xytext=(0, 5 if value >= 0 else -5),
            textcoords="offset points",
            ha="center",
            va="bottom" if value >= 0 else "top"
        )


fig.suptitle(
    "Random Forest - Final Model Evaluation",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.show(block=True)


# ==================================================
# 10. ACTUAL VS PREDICTED
# ==================================================

plt.figure(figsize=(9, 8))

plt.scatter(
    actual,
    pred_test,
    alpha=0.35,
    s=12,
    color="royalblue",
    label="Testing Data"
)

limit = max(actual.max(), pred_test.max()) + 100

plt.plot(
    [0, limit],
    [0, limit],
    color="red",
    linestyle="--",
    linewidth=2,
    label="Perfect Prediction"
)

plt.xlabel("Actual Power (kW)")
plt.ylabel("Predicted Power (kW)")

plt.title(
    "Random Forest - Actual vs Predicted",
    fontweight="bold"
)

plt.xlim(-50, limit)
plt.ylim(-50, limit)

plt.gca().set_aspect("equal", adjustable="box")

plt.grid(alpha=0.3)
plt.legend()

plt.tight_layout()
plt.show(block=True)


# ==================================================
# 11. TESTING POWER CURVE
# ==================================================

wind_speed = np.asarray(X_test)[:, 0]

plt.figure(figsize=(12, 7))

plt.scatter(
    wind_speed,
    actual,
    alpha=0.35,
    s=12,
    color="royalblue",
    label="Actual Power"
)

plt.scatter(
    wind_speed,
    pred_test,
    alpha=0.5,
    s=10,
    color="darkorange",
    label="Predicted Power"
)

plt.axhline(
    RATED_POWER,
    color="red",
    linestyle="--",
    label="Rated Power"
)

plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Power (kW)")

plt.title(
    "Random Forest - Testing Power Curve",
    fontweight="bold"
)

plt.grid(alpha=0.3)
plt.legend()

plt.tight_layout()
plt.show(block=True)