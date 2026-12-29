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

DEGREES = list(range(1, 16))

RATED_POWER = 3600.0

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

X_train = data["X_train"].astype(np.float64)
X_val = data["X_val"].astype(np.float64)
X_val_all = data["X_val_all"].astype(np.float64)

y_train = np.asarray(
    data["y_train"],
    dtype=np.float64
).ravel()

y_val = np.asarray(
    data["y_val"],
    dtype=np.float64
).ravel()

y_val_all = np.asarray(
    data["y_val_all"],
    dtype=np.float64
).ravel()


print("\n=== DATASET INFORMATION ===")

print("Training       :", X_train.shape)
print("Validation     :", X_val.shape)
print("Validation All :", X_val_all.shape)

print("\n=== DATA TYPES ===")

print(X_train.dtypes)

print("\nTarget dtype:", y_train.dtype)


# ==================================================
# 3. MODEL BUILDER
# ==================================================

def create_model(degree):

    # Standardization sebelum polynomial
    # Polynomial hanya diterapkan pada Wind Speed
    # Standardization ulang setelah polynomial

    wind_pipeline = Pipeline([

        (
            "scaler_before",
            StandardScaler()
        ),

        (
            "polynomial",
            PolynomialFeatures(
                degree=degree,
                include_bias=False
            )
        ),

        (
            "scaler_after",
            StandardScaler()
        )

    ])

    # Gabungkan polynomial Wind Speed
    # dengan fitur cyclical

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

    # Pipeline akhir

    model = Pipeline([

        (
            "features",
            transformer
        ),

        (
            "regression",
            LinearRegression()
        )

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

    mse = mean_squared_error(
        actual,
        predicted
    )

    rmse = np.sqrt(mse)

    r2 = r2_score(
        actual,
        predicted
    )

    nmae = (mae / RATED_POWER) * 100

    nrmse = (rmse / RATED_POWER) * 100

    residual = actual - predicted

    return {

        "MAE": mae,
        "MSE": mse,
        "RMSE": rmse,
        "R2": r2,
        "NMAE": nmae,
        "NRMSE": nrmse,

        "Mean_Residual": np.mean(residual),
        "Std_Residual": np.std(residual),
        "Min_Residual": np.min(residual),
        "Max_Residual": np.max(residual)

    }


# ==================================================
# 5. NUMERICAL STABILITY FUNCTION
# ==================================================

def numerical_analysis(model, X):

    # Transformasi fitur menggunakan pipeline
    # yang telah dipelajari dari training

    X_transformed = model.named_steps[
        "features"
    ].transform(X)

    # Centering untuk menyesuaikan dengan
    # LinearRegression fit_intercept=True

    X_centered = (
        X_transformed
        - X_transformed.mean(axis=0)
    )

    # Condition Number

    condition_number = np.linalg.cond(
        X_centered
    )

    # Matrix Rank dari solver regresi

    regression = model.named_steps[
        "regression"
    ]

    matrix_rank = regression.rank_

    total_features = X_transformed.shape[1]

    rank_deficient = (
        matrix_rank < total_features
    )

    # Singular values

    singular_values = regression.singular_

    max_singular = np.max(
        singular_values
    )

    min_singular = np.min(
        singular_values
    )

    return {

        "Condition_Number": condition_number,
        "Matrix_Rank": matrix_rank,
        "Total_Features": total_features,
        "Rank_Deficient": rank_deficient,
        "Max_Singular": max_singular,
        "Min_Singular": min_singular

    }


# ==================================================
# 6. TRAINING ALL POLYNOMIAL DEGREES
# ==================================================

results = []

models = {}

predictions = {}


print("\n=== POLYNOMIAL MODEL TRAINING ===")


for degree in DEGREES:

    print(f"Training degree {degree}...")

    # Create model

    model = create_model(degree)

    # Training

    model.fit(
        X_train,
        y_train
    )

    # Numerical stability analysis

    stability = numerical_analysis(
        model,
        X_train
    )

    # Prediction

    train_pred = model.predict(
        X_train
    )

    val_pred = model.predict(
        X_val
    )

    val_all_pred = model.predict(
        X_val_all
    )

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

    # Physical prediction check

    negative_count = np.sum(
        val_pred < 0
    )

    above_rated = np.sum(
        val_pred > RATED_POWER
    )

    invalid_count = (
        negative_count + above_rated
    )

    invalid_percent = (
        invalid_count / len(val_pred)
    ) * 100

    # Generalization gap

    rmse_gap = (
        val_metrics["RMSE"]
        - train_metrics["RMSE"]
    )

    mae_gap = (
        val_metrics["MAE"]
        - train_metrics["MAE"]
    )

    r2_gap = (
        train_metrics["R2"]
        - val_metrics["R2"]
    )

    # Save results in memory

    results.append({

        "Degree": degree,

        "Features": stability["Total_Features"],

        # Numerical stability

        "Condition_Number":
            stability["Condition_Number"],

        "Matrix_Rank":
            stability["Matrix_Rank"],

        "Rank_Deficient":
            stability["Rank_Deficient"],

        "Max_Singular":
            stability["Max_Singular"],

        "Min_Singular":
            stability["Min_Singular"],

        # Training

        "Train_MAE":
            train_metrics["MAE"],

        "Train_RMSE":
            train_metrics["RMSE"],

        "Train_R2":
            train_metrics["R2"],

        # Validation

        "Val_MAE":
            val_metrics["MAE"],

        "Val_RMSE":
            val_metrics["RMSE"],

        "Val_R2":
            val_metrics["R2"],

        "Val_NMAE":
            val_metrics["NMAE"],

        "Val_NRMSE":
            val_metrics["NRMSE"],

        # Validation All

        "All_MAE":
            val_all_metrics["MAE"],

        "All_RMSE":
            val_all_metrics["RMSE"],

        "All_R2":
            val_all_metrics["R2"],

        # Generalization gap

        "MAE_Gap": mae_gap,

        "RMSE_Gap": rmse_gap,

        "R2_Gap": r2_gap,

        # Physical prediction

        "Negative": negative_count,

        "Above_Rated": above_rated,

        "Invalid_Total": invalid_count,

        "Invalid_Percent": invalid_percent,

        "Min_Pred": np.min(val_pred),

        "Max_Pred": np.max(val_pred),

        # Residual

        "Mean_Residual":
            val_metrics["Mean_Residual"],

        "Std_Residual":
            val_metrics["Std_Residual"],

        "Min_Residual":
            val_metrics["Min_Residual"],

        "Max_Residual":
            val_metrics["Max_Residual"]

    })

    # Save model temporarily

    models[degree] = model

    predictions[degree] = val_pred


print("\nAll models trained successfully.")


# ==================================================
# 7. RESULTS DATAFRAME
# ==================================================

results_df = pd.DataFrame(results)


# ==================================================
# 8. NUMERICAL STABILITY ANALYSIS
# ==================================================

print("\n=== NUMERICAL STABILITY ANALYSIS ===")

print(

    results_df[[

        "Degree",
        "Features",
        "Matrix_Rank",
        "Condition_Number",
        "Rank_Deficient"

    ]].to_string(

        index=False,

        formatters={

            "Condition_Number":
                "{:.4e}".format

        }

    )

)


# ==================================================
# 9. SINGULAR VALUE ANALYSIS
# ==================================================

print("\n=== SINGULAR VALUE ANALYSIS ===")

print(

    results_df[[

        "Degree",
        "Max_Singular",
        "Min_Singular"

    ]].to_string(

        index=False,

        formatters={

            "Max_Singular":
                "{:.4e}".format,

            "Min_Singular":
                "{:.4e}".format

        }

    )

)


# ==================================================
# 10. TRAINING VS VALIDATION
# ==================================================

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
# 11. NORMALIZED ERROR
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
# 12. GENERALIZATION GAP
# ==================================================

print("\n=== GENERALIZATION GAP ===")

print(

    results_df[[

        "Degree",
        "MAE_Gap",
        "RMSE_Gap",
        "R2_Gap"

    ]].round(4).to_string(index=False)

)


# ==================================================
# 13. VALIDATION ALL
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
# 14. PHYSICAL PREDICTION CHECK
# ==================================================

print("\n=== PHYSICAL PREDICTION CHECK ===")

print(

    results_df[[

        "Degree",
        "Negative",
        "Above_Rated",
        "Invalid_Total",
        "Invalid_Percent",
        "Min_Pred",
        "Max_Pred"

    ]].round(4).to_string(index=False)

)


# ==================================================
# 15. RESIDUAL STATISTICS
# ==================================================

print("\n=== RESIDUAL STATISTICS ===")

print(

    results_df[[

        "Degree",
        "Mean_Residual",
        "Std_Residual",
        "Min_Residual",
        "Max_Residual"

    ]].round(4).to_string(index=False)

)


# ==================================================
# 16. DEGREE IMPROVEMENT ANALYSIS
# ==================================================

results_df["RMSE_Reduction"] = (

    results_df["Val_RMSE"].shift(1)
    - results_df["Val_RMSE"]

)

results_df["Improvement_Percent"] = (

    results_df["RMSE_Reduction"]
    / results_df["Val_RMSE"].shift(1)

) * 100


print("\n=== DEGREE IMPROVEMENT ANALYSIS ===")

print(

    results_df[[

        "Degree",
        "Val_RMSE",
        "RMSE_Reduction",
        "Improvement_Percent"

    ]].round(4).to_string(

        index=False,
        na_rep="-"

    )

)


# ==================================================
# 17. TRAINING ERROR CONSISTENCY CHECK
# ==================================================

print("\n=== TRAINING ERROR CONSISTENCY CHECK ===")

train_rmse_change = (
    results_df["Train_RMSE"].diff()
)

problem_rows = results_df.loc[
    train_rmse_change > 1e-6
]

if problem_rows.empty:

    print(
        "PASS: Training RMSE is non-increasing."
    )

else:

    print(
        "WARNING: Training RMSE increased "
        "at the following degrees:"
    )

    print(

        problem_rows[[

            "Degree",
            "Train_RMSE",
            "Condition_Number",
            "Rank_Deficient"

        ]].to_string(index=False)

    )


# ==================================================
# 18. SELECT BEST MODEL
# ==================================================

best_index = results_df["Val_RMSE"].idxmin()

best_result = results_df.loc[best_index]

best_degree = int(
    best_result["Degree"]
)

best_model = models[best_degree]

best_pred = predictions[best_degree]

residual = y_val - best_pred


print("\n=== BEST MODEL ===")

print(
    f"Degree           : {best_degree}"
)

print(
    f"Features         : {int(best_result['Features'])}"
)

print(
    f"MAE              : {best_result['Val_MAE']:.4f} kW"
)

print(
    f"RMSE             : {best_result['Val_RMSE']:.4f} kW"
)

print(
    f"R2               : {best_result['Val_R2']:.6f}"
)

print(
    f"NMAE             : {best_result['Val_NMAE']:.4f} %"
)

print(
    f"NRMSE            : {best_result['Val_NRMSE']:.4f} %"
)

print(
    f"Condition Number : "
    f"{best_result['Condition_Number']:.4e}"
)

print(
    f"Matrix Rank      : "
    f"{int(best_result['Matrix_Rank'])}"
)

print(
    f"Rank Deficient   : "
    f"{best_result['Rank_Deficient']}"
)

print(
    f"RMSE Gap         : "
    f"{best_result['RMSE_Gap']:.4f} kW"
)

print(
    f"Negative         : "
    f"{int(best_result['Negative'])}"
)

print(
    f"Above Rated      : "
    f"{int(best_result['Above_Rated'])}"
)

print(
    f"Outside Range    : "
    f"{best_result['Invalid_Percent']:.4f} %"
)


# ==================================================
# 19. IMPROVEMENT FROM LINEAR REGRESSION
# ==================================================

baseline = results_df.loc[
    results_df["Degree"] == 1
].iloc[0]


mae_improvement = (

    (
        baseline["Val_MAE"]
        - best_result["Val_MAE"]
    )

    / baseline["Val_MAE"]

) * 100


rmse_improvement = (

    (
        baseline["Val_RMSE"]
        - best_result["Val_RMSE"]
    )

    / baseline["Val_RMSE"]

) * 100


r2_improvement = (

    best_result["Val_R2"]
    - baseline["Val_R2"]

)


print("\n=== IMPROVEMENT FROM LINEAR REGRESSION ===")

print(
    f"MAE Reduction  : {mae_improvement:.2f} %"
)

print(
    f"RMSE Reduction : {rmse_improvement:.2f} %"
)

print(
    f"R2 Increase    : {r2_improvement:.6f}"
)


# ==================================================
# 20. BEST MODEL RESIDUAL STATISTICS
# ==================================================

print("\n=== BEST MODEL RESIDUAL STATISTICS ===")

print(
    f"Mean Residual : {np.mean(residual):.2f} kW"
)

print(
    f"Std Residual  : {np.std(residual):.2f} kW"
)

print(
    f"Min Residual  : {np.min(residual):.2f} kW"
)

print(
    f"Max Residual  : {np.max(residual):.2f} kW"
)


# ==================================================
# 21. VISUALIZATION 1
# POWER CURVE COMPARISON
# ==================================================

wind_speed = X_val["Wind_Speed"].to_numpy()

fig, axes = plt.subplots(

    3, 5,

    figsize=(22, 13),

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

    title_color = (

        "green"
        if degree == best_degree
        else "black"

    )

    ax.set_title(

        f"Degree {degree}\n"
        f"RMSE = {row['Val_RMSE']:.2f} kW | "
        f"R² = {row['Val_R2']:.4f}",

        color=title_color,

        fontsize=10

    )

    ax.set_xlabel("Wind Speed (m/s)")
    ax.set_ylabel("Active Power (kW)")

    ax.grid(alpha=0.3)

    ax.legend(fontsize=7)


plt.tight_layout()

plt.show()


# ==================================================
# 22. VISUALIZATION 2
# MODEL COMPLEXITY ANALYSIS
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

    (
        "Train_MAE",
        "Val_MAE",
        "MAE (kW)"
    ),

    (
        "Train_RMSE",
        "Val_RMSE",
        "RMSE (kW)"
    ),

    (
        "Train_R2",
        "Val_R2",
        "R² Score"
    )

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

plt.show()


# ==================================================
# 23. VISUALIZATION 3
# NUMERICAL STABILITY ANALYSIS
# ==================================================

fig, axes = plt.subplots(

    2, 2,

    figsize=(15, 10)

)

fig.suptitle(

    "Numerical Stability Analysis",

    fontsize=16,

    fontweight="bold"

)


# Condition Number

axes[0, 0].semilogy(

    results_df["Degree"],
    results_df["Condition_Number"],

    marker="o",
    linewidth=2,

    color="crimson"

)

axes[0, 0].set_title(
    "Condition Number"
)

axes[0, 0].set_xlabel(
    "Polynomial Degree"
)

axes[0, 0].set_ylabel(
    "Condition Number (Log Scale)"
)

axes[0, 0].set_xticks(DEGREES)

axes[0, 0].grid(
    alpha=0.3,
    which="both"
)


# Matrix Rank vs Total Features

axes[0, 1].plot(

    results_df["Degree"],
    results_df["Features"],

    marker="o",
    linewidth=2,

    color="royalblue",

    label="Total Features"

)

axes[0, 1].plot(

    results_df["Degree"],
    results_df["Matrix_Rank"],

    marker="s",
    linestyle="--",
    linewidth=2,

    color="darkorange",

    label="Matrix Rank"

)

axes[0, 1].set_title(
    "Matrix Rank vs Total Features"
)

axes[0, 1].set_xlabel(
    "Polynomial Degree"
)

axes[0, 1].set_ylabel(
    "Number of Features"
)

axes[0, 1].set_xticks(DEGREES)

axes[0, 1].legend()

axes[0, 1].grid(alpha=0.3)


# Singular Values

axes[1, 0].semilogy(

    results_df["Degree"],
    results_df["Max_Singular"],

    marker="o",
    linewidth=2,

    color="seagreen",

    label="Maximum Singular Value"

)

axes[1, 0].semilogy(

    results_df["Degree"],
    results_df["Min_Singular"],

    marker="s",
    linewidth=2,

    color="mediumpurple",

    label="Minimum Singular Value"

)

axes[1, 0].set_title(
    "Singular Value Analysis"
)

axes[1, 0].set_xlabel(
    "Polynomial Degree"
)

axes[1, 0].set_ylabel(
    "Singular Value (Log Scale)"
)

axes[1, 0].set_xticks(DEGREES)

axes[1, 0].legend()

axes[1, 0].grid(
    alpha=0.3,
    which="both"
)


# Generalization Gap

bar_colors = [

    "seagreen" if gap >= 0
    else "darkorange"

    for gap in results_df["RMSE_Gap"]

]

axes[1, 1].bar(

    results_df["Degree"],
    results_df["RMSE_Gap"],

    color=bar_colors,

    alpha=0.8

)

axes[1, 1].axhline(

    0,

    color="black",
    linestyle="--"

)

axes[1, 1].set_title(
    "Generalization Gap"
)

axes[1, 1].set_xlabel(
    "Polynomial Degree"
)

axes[1, 1].set_ylabel(
    "Validation RMSE - Training RMSE (kW)"
)

axes[1, 1].set_xticks(DEGREES)

axes[1, 1].grid(
    axis="y",
    alpha=0.3
)


plt.tight_layout()

plt.show()


# ==================================================
# 24. VISUALIZATION 4
# BEST MODEL EVALUATION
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

axes[0, 0].set_title(
    "Actual vs Predicted Power"
)

axes[0, 0].set_xlabel(
    "Actual Power (kW)"
)

axes[0, 0].set_ylabel(
    "Predicted Power (kW)"
)

axes[0, 0].legend()

axes[0, 0].grid(alpha=0.3)


# Power Curve Comparison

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

axes[0, 1].axhline(

    0,

    color="black",
    linestyle="--",
    linewidth=0.8

)

axes[0, 1].set_title(
    "Power Curve Comparison"
)

axes[0, 1].set_xlabel(
    "Wind Speed (m/s)"
)

axes[0, 1].set_ylabel(
    "Power (kW)"
)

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

axes[1, 0].set_title(
    "Residual Plot"
)

axes[1, 0].set_xlabel(
    "Predicted Power (kW)"
)

axes[1, 0].set_ylabel(
    "Residual (kW)"
)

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
    linestyle="--",

    label="Zero Residual"

)

axes[1, 1].axvline(

    np.mean(residual),

    color="darkgreen",
    linestyle=":",

    label=f"Mean = {np.mean(residual):.2f} kW"

)

axes[1, 1].set_title(
    "Residual Distribution"
)

axes[1, 1].set_xlabel(
    "Residual (kW)"
)

axes[1, 1].set_ylabel(
    "Frequency"
)

axes[1, 1].legend()

axes[1, 1].grid(alpha=0.3)


plt.tight_layout()

plt.show()


# ==================================================
# 25. FINISH
# ==================================================

print("\n=== EXPERIMENT COMPLETED ===")

print(
    f"Best polynomial degree: {best_degree}"
)

print(
    "Testing dataset remains unused."
)