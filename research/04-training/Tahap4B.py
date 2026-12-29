import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.preprocessing import StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from preprocessing import prepare_dataset


# ==================================================
# 1. CONFIGURATION
# ==================================================

DEGREES = [1, 2, 3, 4, 5, 6]

RATED_POWER = 3600

CYCLICAL_FEATURES = [
    "Direction_Sin",
    "Direction_Cos",
    "Month_Sin",
    "Month_Cos"
]


# ==================================================
# 2. LOAD DATASET
# ==================================================

data = prepare_dataset()

X_train = data["X_train"]
y_train = np.asarray(data["y_train"]).ravel()

X_val = data["X_val"]
y_val = np.asarray(data["y_val"]).ravel()

X_val_all = data["X_val_all"]
y_val_all = np.asarray(data["y_val_all"]).ravel()


print("\n=== DATASET INFORMATION ===")

print("Training       :", X_train.shape)
print("Validation     :", X_val.shape)
print("Validation All :", X_val_all.shape)


# ==================================================
# 3. MODEL BUILDER
# ==================================================

def create_model(degree):

    # Transformasi khusus Wind Speed
    wind_pipeline = Pipeline([

        ("scaler", StandardScaler()),

        (
            "polynomial",
            PolynomialFeatures(
                degree=degree,
                include_bias=False
            )
        )

    ])

    # Gabungkan dengan fitur siklik
    transformer = ColumnTransformer([

        (
            "wind",
            wind_pipeline,
            ["Wind_Speed"]
        ),

        (
            "cyclical",
            "passthrough",
            CYCLICAL_FEATURES
        )

    ])

    # Pipeline model lengkap
    model = Pipeline([

        ("features", transformer),

        ("regression", LinearRegression())

    ])

    return model


# ==================================================
# 4. EVALUATION FUNCTION
# ==================================================

def evaluate_model(actual, predicted):

    mae = mean_absolute_error(
        actual,
        predicted
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual,
            predicted
        )
    )

    r2 = r2_score(
        actual,
        predicted
    )

    nmae = (mae / RATED_POWER) * 100

    nrmse = (rmse / RATED_POWER) * 100

    return {
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2,
        "NMAE": nmae,
        "NRMSE": nrmse
    }


# ==================================================
# 5. TRAINING ALL DEGREES
# ==================================================

results = []
models = {}
predictions = {}

print("\n=== POLYNOMIAL MODEL TRAINING ===")

for degree in DEGREES:

    print(f"Training degree {degree}...")

    model = create_model(degree)

    # Training
    model.fit(X_train, y_train)

    # Prediction
    train_pred = model.predict(X_train)

    val_pred = model.predict(X_val)

    val_all_pred = model.predict(X_val_all)

    # Evaluation
    train_metrics = evaluate_model(
        y_train,
        train_pred
    )

    val_metrics = evaluate_model(
        y_val,
        val_pred
    )

    val_all_metrics = evaluate_model(
        y_val_all,
        val_all_pred
    )

    # Physical prediction checks
    negative_count = np.sum(val_pred < 0)

    above_rated = np.sum(
        val_pred > RATED_POWER
    )

    # Save experiment results
    results.append({

        "Degree": degree,

        "Features": degree + 4,

        "Train_MAE": train_metrics["MAE"],
        "Val_MAE": val_metrics["MAE"],

        "Train_RMSE": train_metrics["RMSE"],
        "Val_RMSE": val_metrics["RMSE"],

        "Train_R2": train_metrics["R2"],
        "Val_R2": val_metrics["R2"],

        "Val_NMAE": val_metrics["NMAE"],
        "Val_NRMSE": val_metrics["NRMSE"],

        "All_MAE": val_all_metrics["MAE"],
        "All_RMSE": val_all_metrics["RMSE"],
        "All_R2": val_all_metrics["R2"],

        "Negative": negative_count,
        "Above_Rated": above_rated,

        "Min_Pred": np.min(val_pred),
        "Max_Pred": np.max(val_pred)

    })

    models[degree] = model

    predictions[degree] = val_pred


print("\nAll models trained successfully.")


# ==================================================
# 6. TRAINING VS VALIDATION
# ==================================================

results_df = pd.DataFrame(results)

print("\n=== TRAINING VS VALIDATION ===")

print(

    results_df[[

        "Degree",
        "Features",
        "Train_MAE",
        "Val_MAE",
        "Train_RMSE",
        "Val_RMSE",
        "Train_R2",
        "Val_R2"

    ]].round(4).to_string(index=False)

)


# ==================================================
# 7. NORMALIZED ERROR
# ==================================================

print("\n=== NORMALIZED ERROR (%) ===")

print(

    results_df[[

        "Degree",
        "Val_NMAE",
        "Val_NRMSE"

    ]].round(4).to_string(index=False)

)


# ==================================================
# 8. VALIDATION ALL
# ==================================================

print("\n=== VALIDATION ALL ===")

print(

    results_df[[

        "Degree",
        "All_MAE",
        "All_RMSE",
        "All_R2"

    ]].round(4).to_string(index=False)

)


# ==================================================
# 9. PHYSICAL PREDICTION CHECK
# ==================================================

print("\n=== PHYSICAL PREDICTION CHECK ===")

print(

    results_df[[

        "Degree",
        "Negative",
        "Above_Rated",
        "Min_Pred",
        "Max_Pred"

    ]].round(4).to_string(index=False)

)


# ==================================================
# 10. SELECT BEST DEGREE
# ==================================================

best_index = results_df["Val_RMSE"].idxmin()

best_result = results_df.loc[best_index]

best_degree = int(best_result["Degree"])

best_model = models[best_degree]

best_pred = predictions[best_degree]


print("\n=== BEST MODEL ===")

print(f"Degree : {best_degree}")

print(f"MAE    : {best_result['Val_MAE']:.4f} kW")

print(f"RMSE   : {best_result['Val_RMSE']:.4f} kW")

print(f"R2     : {best_result['Val_R2']:.4f}")

print(f"NMAE   : {best_result['Val_NMAE']:.4f} %")

print(f"NRMSE  : {best_result['Val_NRMSE']:.4f} %")


# ==================================================
# 11. IMPROVEMENT FROM BASELINE
# ==================================================

baseline = results_df.loc[
    results_df["Degree"] == 1
].iloc[0]

mae_improvement = (

    (baseline["Val_MAE"] - best_result["Val_MAE"])
    / baseline["Val_MAE"]

) * 100

rmse_improvement = (

    (baseline["Val_RMSE"] - best_result["Val_RMSE"])
    / baseline["Val_RMSE"]

) * 100

r2_improvement = (

    best_result["Val_R2"]
    - baseline["Val_R2"]

)


print("\n=== IMPROVEMENT FROM LINEAR REGRESSION ===")

print(f"MAE Reduction  : {mae_improvement:.2f} %")

print(f"RMSE Reduction : {rmse_improvement:.2f} %")

print(f"R2 Increase    : {r2_improvement:.4f}")


# ==================================================
# 12. RESIDUAL STATISTICS
# ==================================================

residual = y_val - best_pred

print("\n=== BEST MODEL RESIDUAL STATISTICS ===")

print(f"Mean Residual : {np.mean(residual):.2f} kW")

print(f"Std Residual  : {np.std(residual):.2f} kW")

print(f"Min Residual  : {np.min(residual):.2f} kW")

print(f"Max Residual  : {np.max(residual):.2f} kW")

# ==================================================
# 13. POWER CURVE COMPARISON ALL DEGREES
# ==================================================

wind_speed = X_val["Wind_Speed"].to_numpy()

fig, axes = plt.subplots(
    2, 3,
    figsize=(18, 10),
    sharex=True,
    sharey=True
)

fig.suptitle(
    "Polynomial Regression - Power Curve Comparison",
    fontsize=16,
    fontweight="bold"
)

for ax, degree in zip(axes.flat, DEGREES):

    pred = predictions[degree]

    row = results_df.loc[
        results_df["Degree"] == degree
    ].iloc[0]

    ax.scatter(
        wind_speed,
        y_val,
        color="royalblue",
        alpha=0.2,
        s=5,
        label="Actual"
    )

    ax.scatter(
        wind_speed,
        pred,
        color="darkorange",
        alpha=0.3,
        s=5,
        label="Predicted"
    )

    ax.axhline(
        RATED_POWER,
        color="red",
        linestyle="--",
        linewidth=1,
        label="Rated Power"
    )

    ax.axhline(
        0,
        color="black",
        linestyle="--",
        linewidth=0.8
    )

    ax.set_title(
        f"Degree {degree}\n"
        f"RMSE = {row['Val_RMSE']:.2f} kW | "
        f"R² = {row['Val_R2']:.4f}"
    )

    ax.set_xlabel("Wind Speed (m/s)")
    ax.set_ylabel("Active Power (kW)")

    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

plt.tight_layout()
plt.savefig("output/Tahap 4/Power Curve Comparison")
plt.show()

# ==================================================
# 14. MODEL COMPLEXITY ANALYSIS
# ==================================================

fig, axes = plt.subplots(
    1, 3,
    figsize=(18, 5)
)

fig.suptitle(
    "Model Complexity Analysis",
    fontsize=16,
    fontweight="bold"
)

metrics = [

    ("Train_MAE", "Val_MAE", "MAE (kW)"),

    ("Train_RMSE", "Val_RMSE", "RMSE (kW)"),

    ("Train_R2", "Val_R2", "R² Score")

]

for ax, (train_col, val_col, label) in zip(
    axes,
    metrics
):

    ax.plot(
        results_df["Degree"],
        results_df[train_col],
        marker="o",
        linewidth=2,
        color="royalblue",
        label="Training"
    )

    ax.plot(
        results_df["Degree"],
        results_df[val_col],
        marker="s",
        linewidth=2,
        color="darkorange",
        label="Validation"
    )

    ax.axvline(
        best_degree,
        color="green",
        linestyle="--",
        label=f"Best RMSE: Degree {best_degree}"
    )

    ax.set_title(label)
    ax.set_xlabel("Polynomial Degree")
    ax.set_ylabel(label)

    ax.set_xticks(DEGREES)

    ax.grid(alpha=0.3)
    ax.legend()

plt.tight_layout()
plt.savefig("output/Tahap 4/Analisis Kompleksitas Model")
plt.show()

# ==================================================
# 15. BEST MODEL VISUALIZATION
# ==================================================

fig, axes = plt.subplots(
    2, 2,
    figsize=(15, 10)
)

fig.suptitle(
    f"Best Polynomial Regression - Degree {best_degree}",
    fontsize=16,
    fontweight="bold"
)


# Actual vs Predicted

axes[0, 0].scatter(
    y_val,
    best_pred,
    alpha=0.25,
    s=8,
    color="royalblue"
)

low = min(
    np.min(y_val),
    np.min(best_pred)
)

high = max(
    np.max(y_val),
    np.max(best_pred)
)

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


# Power Curve

axes[0, 1].scatter(
    wind_speed,
    y_val,
    alpha=0.2,
    s=8,
    color="royalblue",
    label="Actual"
)

axes[0, 1].scatter(
    wind_speed,
    best_pred,
    alpha=0.3,
    s=8,
    color="darkorange",
    label="Predicted"
)

axes[0, 1].axhline(
    RATED_POWER,
    color="red",
    linestyle="--",
    label="Rated Power"
)

axes[0, 1].set_title("Power Curve Comparison")
axes[0, 1].set_xlabel("Wind Speed (m/s)")
axes[0, 1].set_ylabel("Power (kW)")
axes[0, 1].legend()
axes[0, 1].grid(alpha=0.3)


# Residual Plot

axes[1, 0].scatter(
    best_pred,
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
plt.savefig("output/Tahap 4/Hasil Evaluasi Model Polynomial")
plt.show()