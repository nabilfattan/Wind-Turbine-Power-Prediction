import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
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

X_val_all = data["X_val_all"]
y_val_all = data["y_val_all"]


print("\n=== DATASET INFORMATION ===")

print("Training       :", X_train.shape)
print("Validation     :", X_val.shape)
print("Validation All :", X_val_all.shape)


# ==================================================
# 2. MODEL TRAINING
# ==================================================

model = LinearRegression()

model.fit(X_train, y_train)

print("\n=== TRAINING COMPLETED ===")


# ==================================================
# 3. MODEL PARAMETERS
# ==================================================

print("\n=== MODEL PARAMETERS ===")

print("Intercept :", model.intercept_)

feature_names = getattr(
    X_train,
    "columns",
    [f"Feature_{i+1}" for i in range(X_train.shape[1])]
)

coefficients = pd.DataFrame({
    "Feature": feature_names,
    "Coefficient": model.coef_
})

print(coefficients.to_string(index=False))


# ==================================================
# 4. PREDICTION
# ==================================================

y_train_pred = model.predict(X_train)

y_val_pred = model.predict(X_val)

y_val_all_pred = model.predict(X_val_all)


# ==================================================
# 5. EVALUATION FUNCTION
# ==================================================

def evaluate_model(name, actual, predicted):

    mae = mean_absolute_error(actual, predicted)

    mse = mean_squared_error(actual, predicted)

    rmse = np.sqrt(mse)

    r2 = r2_score(actual, predicted)

    return {
        "Dataset": name,
        "MAE (kW)": mae,
        "RMSE (kW)": rmse,
        "R2": r2
    }


# ==================================================
# 6. MODEL EVALUATION
# ==================================================

results = pd.DataFrame([

    evaluate_model(
        "Training",
        y_train,
        y_train_pred
    ),

    evaluate_model(
        "Validation",
        y_val,
        y_val_pred
    ),

    evaluate_model(
        "Validation All",
        y_val_all,
        y_val_all_pred
    )

])

print("\n=== MODEL EVALUATION ===")

print(results.round(4).to_string(index=False))


# ==================================================
# 7. PREDICTION RANGE
# ==================================================

print("\n=== VALIDATION PREDICTION RANGE ===")

print(f"Minimum Actual    : {np.min(y_val):.2f} kW")
print(f"Maximum Actual    : {np.max(y_val):.2f} kW")

print(f"Minimum Prediction: {np.min(y_val_pred):.2f} kW")
print(f"Maximum Prediction: {np.max(y_val_pred):.2f} kW")

print(
    "Negative Prediction:",
    np.sum(y_val_pred < 0)
)


# ==================================================
# 8. RESIDUAL ANALYSIS
# ==================================================

residual = np.asarray(y_val) - y_val_pred

print("\n=== RESIDUAL STATISTICS ===")

print(f"Mean Residual : {np.mean(residual):.2f} kW")
print(f"Std Residual  : {np.std(residual):.2f} kW")
print(f"Min Residual  : {np.min(residual):.2f} kW")
print(f"Max Residual  : {np.max(residual):.2f} kW")


# ==================================================
# 9. VISUALIZATION
# ==================================================

fig, axes = plt.subplots(2, 2, figsize=(15, 10))

fig.suptitle(
    "Linear Regression - Wind Turbine Power Prediction",
    fontsize=16,
    fontweight="bold"
)


# Actual vs Predicted

axes[0, 0].scatter(
    y_val,
    y_val_pred,
    alpha=0.25,
    s=8,
    color="royalblue"
)

low = min(np.min(y_val), np.min(y_val_pred))
high = max(np.max(y_val), np.max(y_val_pred))

axes[0, 0].plot(
    [low, high],
    [low, high],
    color="red",
    linestyle="--",
    label="Perfect Prediction"
)

axes[0, 0].set_title("Actual vs Predicted Power")
axes[0, 0].set_xlabel("Actual Power (kW)")
axes[0, 0].set_ylabel("Predicted Power (kW)")
axes[0, 0].legend()
axes[0, 0].grid(alpha=0.3)


# Wind Speed vs Power

wind_speed = np.asarray(X_val)[:, 0]

axes[0, 1].scatter(
    wind_speed,
    y_val,
    alpha=0.2,
    s=8,
    label="Actual",
    color="royalblue"
)

axes[0, 1].scatter(
    wind_speed,
    y_val_pred,
    alpha=0.2,
    s=8,
    label="Predicted",
    color="darkorange"
)

axes[0, 1].set_title("Power Curve Comparison")
axes[0, 1].set_xlabel("Wind Speed (m/s)")
axes[0, 1].set_ylabel("Power (kW)")
axes[0, 1].legend()
axes[0, 1].grid(alpha=0.3)


# Residual Plot

axes[1, 0].scatter(
    y_val_pred,
    residual,
    alpha=0.25,
    s=8,
    color="seagreen"
)

axes[1, 0].axhline(
    0,
    color="red",
    linestyle="--"
)

axes[1, 0].set_title("Residual Plot")
axes[1, 0].set_xlabel("Predicted Power (kW)")
axes[1, 0].set_ylabel("Residual (kW)")
axes[1, 0].grid(alpha=0.3)


# Residual Distribution

axes[1, 1].hist(
    residual,
    bins=60,
    color="mediumpurple",
    edgecolor="white"
)

axes[1, 1].axvline(
    0,
    color="red",
    linestyle="--"
)

axes[1, 1].set_title("Residual Distribution")
axes[1, 1].set_xlabel("Residual (kW)")
axes[1, 1].set_ylabel("Frequency")
axes[1, 1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("output/Tahap 4/Hasil Training Linear Regression")
plt.show()