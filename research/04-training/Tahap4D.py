import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from time import perf_counter
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import ParameterGrid
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from preprocessing import prepare_dataset


# ==================== CONFIGURATION ====================

POWER = 3600
TREES = [50, 100, 200]
DEPTHS = [8, 10, 15, None]
LEAVES = [1, 5, 10, 20]
MAX_FEATURES = [1.0, 0.8]

grid = ParameterGrid({
    "max_depth": DEPTHS,
    "min_samples_leaf": LEAVES,
    "max_features": MAX_FEATURES
})

previous = [
    ["Linear", 324.2229, 384.9125, 0.907000],
    ["Polynomial D11", 72.1535, 104.8485, 0.993100],
    ["Decision Tree", 64.6733, 100.96561, 0.993601]
]


# ==================== DATASET ====================

data = prepare_dataset()

X_train, y_train = data["X_train"], np.asarray(data["y_train"]).ravel()
X_val, y_val = data["X_val"], np.asarray(data["y_val"]).ravel()
X_all, y_all = data["X_val_all"], np.asarray(data["y_val_all"]).ravel()

print("\n=== DATASET INFORMATION ===")
print("Training       :", X_train.shape)
print("Validation     :", X_val.shape)
print("Validation All :", X_all.shape)
print("Configurations :", len(grid) * len(TREES))


# ==================== FUNCTIONS ====================

def evaluate(y, pred):
    mae = mean_absolute_error(y, pred)
    rmse = np.sqrt(mean_squared_error(y, pred))
    return {
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2_score(y, pred),
        "NMAE": mae / POWER * 100,
        "NRMSE": rmse / POWER * 100
    }


def show(title, df):
    print(f"\n=== {title} ===")
    print(df.round(6).to_string(index=False))


def figure(title, rows, cols, size):
    fig, axes = plt.subplots(rows, cols, figsize=size, layout="constrained")
    fig.suptitle(title, fontsize=15, fontweight="bold")
    return fig, np.asarray(axes).ravel()


# ==================== TRAINING ====================

start = perf_counter()
results = []
best_rmse = np.inf
best_params = {}

for i, params in enumerate(grid, 1):

    model = RandomForestRegressor(
        **params,
        warm_start=True,
        bootstrap=True,
        random_state=42,
        n_jobs=4
    )

    for n in TREES:
        model.set_params(n_estimators=n)
        model.fit(X_train, y_train)

        train = evaluate(y_train, model.predict(X_train))
        val = evaluate(y_val, model.predict(X_val))

        results.append({
            "Trees": n,
            "Depth": str(params["max_depth"]),
            "Leaf": params["min_samples_leaf"],
            "Max_Features": params["max_features"],
            "Train_MAE": train["MAE"],
            "Val_MAE": val["MAE"],
            "Train_RMSE": train["RMSE"],
            "Val_RMSE": val["RMSE"],
            "Train_R2": train["R2"],
            "Val_R2": val["R2"],
            "Gap": val["RMSE"] - train["RMSE"]
        })

        if val["RMSE"] < best_rmse:
            best_rmse = val["RMSE"]
            best_params = {**params, "n_estimators": n}

    elapsed = perf_counter() - start
    print(f"[{i:02}/{len(grid)}] Best RMSE: {best_rmse:.4f} kW | {elapsed:.1f}s")

df = pd.DataFrame(results)
ranking = df.sort_values("Val_RMSE", kind="stable")

print(f"\nSearch completed in {perf_counter() - start:.2f} seconds")

show("TOP 15 RANDOM FOREST MODELS", ranking.head(15))

for col in ["Trees", "Depth", "Leaf", "Max_Features"]:
    idx = df.groupby(col, sort=False)["Val_RMSE"].idxmin()
    show(f"BEST PER {col.upper()}", df.loc[idx])


# ==================== BEST MODEL ====================

# Refit agar jumlah pohon sesuai konfigurasi terbaik

best_model = RandomForestRegressor(
    **best_params,
    bootstrap=True,
    random_state=42,
    n_jobs=-1,
    oob_score=True
)

best_model.fit(X_train, y_train)

pred = best_model.predict(X_val)
train_pred = best_model.predict(X_train)
all_pred = best_model.predict(X_all)
residual = y_val - pred

train = evaluate(y_train, train_pred)
val = evaluate(y_val, pred)
val_all = evaluate(y_all, all_pred)
oob = evaluate(y_train, best_model.oob_prediction_)

print("\n=== BEST RANDOM FOREST ===")

for key, value in best_params.items():
    print(f"{key:20}: {value}")

print(f"Average Depth       : {np.mean([t.get_depth() for t in best_model]):.2f}")
print(f"Average Leaves      : {np.mean([t.get_n_leaves() for t in best_model]):.2f}")
print(f"RMSE Gap            : {val['RMSE'] - train['RMSE']:.4f} kW")

evaluation = pd.DataFrame([
    {"Dataset": "Training", **train},
    {"Dataset": "OOB", **oob},
    {"Dataset": "Validation", **val},
    {"Dataset": "Validation All", **val_all}
])

show("MODEL EVALUATION", evaluation)


# ==================== PHYSICAL CHECK ====================

negative = np.sum(pred < 0)
above = np.sum(pred > POWER)

print("\n=== PHYSICAL PREDICTION CHECK ===")
print(f"Min Prediction : {pred.min():.4f} kW")
print(f"Max Prediction : {pred.max():.4f} kW")
print(f"Negative       : {negative}")
print(f"Above Rated    : {above}")
print(f"Outside Range  : {(negative + above) / len(pred) * 100:.4f}%")

print("\n=== RESIDUAL STATISTICS ===")

for name, func in [("Mean", np.mean), ("Std", np.std), ("Min", np.min), ("Max", np.max)]:
    print(f"{name:5} : {func(residual):.4f} kW")


# ==================== FEATURE IMPORTANCE ====================

importance = pd.Series(best_model.feature_importances_, index=X_train.columns) * 100

grouped = pd.Series({
    "Wind Speed": importance["Wind_Speed"],
    "Wind Direction": importance["Direction_Sin"] + importance["Direction_Cos"],
    "Month": importance["Month_Sin"] + importance["Month_Cos"]
})

print("\n=== FEATURE IMPORTANCE (%) ===")
print(importance.round(6).to_string())

print("\n=== GROUPED IMPORTANCE (%) ===")
print(grouped.round(6).to_string())


# ==================== REGIONAL ERROR ====================

wind = X_val["Wind_Speed"].to_numpy()
bins = [0, 3, 5, 8, 10, 12, 15, np.inf]

dt_rmse = [
    1.865993, 48.537305, 98.084251, 145.959323,
    152.488983, 66.573867, 71.921272
]

regions = []

for i, (low, high) in enumerate(zip(bins[:-1], bins[1:])):
    mask = (wind >= low) & (wind < high)

    if not mask.any():
        continue

    rmse = np.sqrt(np.mean(residual[mask] ** 2))

    regions.append({
        "Wind Speed": f"{low}-{high}",
        "Samples": mask.sum(),
        "DT_RMSE": dt_rmse[i],
        "RF_RMSE": rmse,
        "Reduction": dt_rmse[i] - rmse,
        "Reduction_%": (1 - rmse / dt_rmse[i]) * 100
    })

regional = pd.DataFrame(regions)
show("REGIONAL ERROR COMPARISON", regional)


# ==================== MODEL COMPARISON ====================

comparison = pd.DataFrame(
    previous + [["Random Forest", val["MAE"], val["RMSE"], val["R2"]]],
    columns=["Model", "MAE", "RMSE", "R2"]
)

comparison["NMAE"] = comparison["MAE"] / POWER * 100
comparison["NRMSE"] = comparison["RMSE"] / POWER * 100

show("MODEL COMPARISON", comparison)

print("\n=== IMPROVEMENT FROM DECISION TREE ===")

for metric in ["MAE", "RMSE"]:
    baseline = comparison.loc[2, metric]
    print(f"{metric} Reduction : {(1 - val[metric] / baseline) * 100:.4f}%")

print(f"R2 Increase    : {val['R2'] - comparison.loc[2, 'R2']:.6f}")


# ==================== FIGURE 1: HYPERPARAMETER ====================

fig, ax = figure("Random Forest - Hyperparameter Analysis", 2, 2, (15, 9))

for a, col in zip(ax, ["Trees", "Depth", "Leaf", "Max_Features"]):
    grouped_df = df.groupby(col, sort=False)["Val_RMSE"]
    minimum = grouped_df.min()
    average = grouped_df.mean()

    x = np.arange(len(minimum))

    a.plot(x, minimum, "o-", label="Best RMSE")
    a.plot(x, average, "s--", label="Mean RMSE")
    a.axhline(100.96561, color="red", ls=":", label="Decision Tree")

    a.set_xticks(x, minimum.index.astype(str))
    a.set(title=col, xlabel=col, ylabel="Validation RMSE (kW)")
    a.grid(alpha=0.3)
    a.legend()


# ==================== FIGURE 2: COMPLEXITY ====================

fig, ax = figure("Random Forest - Complexity Analysis", 1, 3, (17, 5))

subset = df[
    (df["Leaf"] == best_params["min_samples_leaf"]) &
    (df["Max_Features"] == best_params["max_features"]) &
    (df["Trees"] == best_params["n_estimators"])
]

for a, metric in zip(ax[:2], ["RMSE", "R2"]):
    a.plot(subset["Depth"], subset[f"Train_{metric}"], "o-", label="Training")
    a.plot(subset["Depth"], subset[f"Val_{metric}"], "s-", label="Validation")
    a.set(title=f"{metric} vs Depth", xlabel="Max Depth", ylabel=metric)
    a.legend()
    a.grid(alpha=0.3)

ax[2].bar(subset["Depth"], subset["Gap"], color="seagreen")
ax[2].set(title="Generalization Gap", xlabel="Max Depth", ylabel="RMSE Gap (kW)")
ax[2].grid(axis="y", alpha=0.3)


# ==================== FIGURE 3: IMPORTANCE ====================

fig, ax = figure("Random Forest - Feature Importance", 1, 2, (14, 5))

for a, values, title, color in zip(
    ax, [importance, grouped],
    ["Individual Features", "Grouped Inputs"],
    ["royalblue", "seagreen"]
):
    values = values.sort_values()
    bars = a.barh(values.index, values.values, color=color)
    a.bar_label(bars, fmt="%.4f%%", padding=4)
    a.set(title=title, xlabel="Importance (%)", xlim=(0, 115))
    a.grid(axis="x", alpha=0.3)


# ==================== FIGURE 4: EVALUATION ====================

fig, ax = figure("Best Random Forest - Model Evaluation", 2, 2, (15, 10))

scatter = {"s": 8, "alpha": 0.25}
limits = [min(y_val.min(), pred.min()), max(y_val.max(), pred.max())]

ax[0].scatter(y_val, pred, **scatter)
ax[0].plot(limits, limits, "r--")
ax[0].set(title="Actual vs Predicted", xlabel="Actual (kW)", ylabel="Predicted (kW)")

ax[1].scatter(wind, y_val, label="Actual", **scatter)
ax[1].scatter(wind, pred, label="Predicted", **scatter)
ax[1].axhline(POWER, color="red", ls="--", label="Rated Power")
ax[1].set(title="Power Curve", xlabel="Wind Speed (m/s)", ylabel="Power (kW)")
ax[1].legend()

ax[2].scatter(pred, residual, color="seagreen", **scatter)
ax[2].axhline(0, color="red", ls="--")
ax[2].set(title="Residual Plot", xlabel="Predicted (kW)", ylabel="Residual (kW)")

ax[3].hist(residual, bins=60, color="mediumpurple", edgecolor="white")
ax[3].axvline(0, color="red", ls="--")
ax[3].set(title="Residual Distribution", xlabel="Residual (kW)", ylabel="Frequency")

for a in ax:
    a.grid(alpha=0.3)


# ==================== FIGURE 5: REGIONAL ERROR ====================

fig, ax = plt.subplots(figsize=(12, 6), layout="constrained")

ax.plot(regional["Wind Speed"], regional["DT_RMSE"], "o-", label="Decision Tree")
ax.plot(regional["Wind Speed"], regional["RF_RMSE"], "s-", label="Random Forest")

ax.set(title="Regional RMSE Comparison", xlabel="Wind Speed (m/s)", ylabel="RMSE (kW)")
ax.grid(alpha=0.3)
ax.legend()


# ==================== FIGURE 6: MODEL COMPARISON ====================

fig, ax = figure("Wind Turbine - Model Comparison", 1, 3, (17, 5))

colors = ["royalblue", "darkorange", "seagreen", "mediumpurple"]
labels = ["Linear", "Poly D11", "DT", "RF"]

for a, metric in zip(ax, ["MAE", "RMSE", "R2"]):
    bars = a.bar(labels, comparison[metric], color=colors)
    a.bar_label(bars, fmt="%.5f" if metric == "R2" else "%.2f", padding=4)
    a.set_title(metric)
    a.set_ylim(0, comparison[metric].max() * 1.15)
    a.grid(axis="y", alpha=0.3)

print("\n=== EXPERIMENT COMPLETED ===")
print("Testing dataset remains unused.")

plt.show()