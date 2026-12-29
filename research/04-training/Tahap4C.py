import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.tree import DecisionTreeRegressor, plot_tree
from sklearn.model_selection import ParameterGrid
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from preprocessing import prepare_dataset


# ==================== CONFIGURATION ====================

RATED_POWER = 3600
DEPTHS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, None]
LEAVES = [1, 5, 10, 20, 50, 100]

grid = ParameterGrid({
    "max_depth": DEPTHS,
    "min_samples_leaf": LEAVES
})

previous_models = [
    ["Linear", 324.2229, 384.9125, 0.9070],
    ["Polynomial D11", 72.1535, 104.8485, 0.9931]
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


# ==================== FUNCTIONS ====================

def evaluate(y, pred):
    mae = mean_absolute_error(y, pred)
    rmse = np.sqrt(mean_squared_error(y, pred))
    return {
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2_score(y, pred),
        "NMAE": mae / RATED_POWER * 100,
        "NRMSE": rmse / RATED_POWER * 100
    }


def show_table(title, df):
    print(f"\n=== {title} ===")
    print(df.round(5).to_string(index=False))


def create_figure(title, rows, cols, size):
    fig, axes = plt.subplots(rows, cols, figsize=size, layout="constrained")
    fig.suptitle(title, fontsize=15, fontweight="bold")
    return fig, np.asarray(axes).ravel()


# ==================== TRAINING ====================

results = []
best_rmse = np.inf
best_model = None

print(f"\nTraining {len(grid)} Decision Tree models...")

for params in grid:
    model = DecisionTreeRegressor(**params, random_state=42)
    model.fit(X_train, y_train)

    train = evaluate(y_train, model.predict(X_train))
    val = evaluate(y_val, model.predict(X_val))

    results.append({
        "Depth": str(params["max_depth"]),
        "Leaf": params["min_samples_leaf"],
        "Actual_Depth": model.get_depth(),
        "Leaves": model.get_n_leaves(),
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
        best_model = model

df = pd.DataFrame(results)
ranking = df.sort_values("Val_RMSE", kind="stable")
best = ranking.iloc[0]

show_table("TOP 15 MODELS", ranking.head(15))
show_table("BEST PER DEPTH", df.loc[df.groupby("Depth", sort=False)["Val_RMSE"].idxmin()])
show_table("BEST PER LEAF", df.loc[df.groupby("Leaf")["Val_RMSE"].idxmin()])


# ==================== BEST MODEL ====================

pred = best_model.predict(X_val)
residual = y_val - pred

print("\n=== BEST MODEL ===")
print(f"Max Depth        : {best['Depth']}")
print(f"Min Samples Leaf : {best['Leaf']}")
print(f"Actual Depth     : {best_model.get_depth()}")
print(f"Total Leaves     : {best_model.get_n_leaves()}")
print(f"Total Nodes      : {best_model.tree_.node_count}")
print(f"RMSE Gap         : {best['Gap']:.4f} kW")

evaluation = pd.DataFrame([
    {"Dataset": "Training", **evaluate(y_train, best_model.predict(X_train))},
    {"Dataset": "Validation", **evaluate(y_val, pred)},
    {"Dataset": "Validation All", **evaluate(y_all, best_model.predict(X_all))}
])

show_table("MODEL EVALUATION", evaluation)


# ==================== PHYSICAL CHECK ====================

negative = np.sum(pred < 0)
above = np.sum(pred > RATED_POWER)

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


# ==================== MODEL COMPARISON ====================

comparison = pd.DataFrame(
    previous_models + [["Decision Tree", best["Val_MAE"], best["Val_RMSE"], best["Val_R2"]]],
    columns=["Model", "MAE", "RMSE", "R2"]
)

comparison["NMAE"] = comparison["MAE"] / RATED_POWER * 100
comparison["NRMSE"] = comparison["RMSE"] / RATED_POWER * 100

show_table("MODEL COMPARISON", comparison)

print("\n=== IMPROVEMENT FROM POLYNOMIAL D11 ===")
for metric in ["MAE", "RMSE"]:
    previous = comparison.loc[1, metric]
    current = comparison.loc[2, metric]
    print(f"{metric} Reduction : {(1 - current / previous) * 100:.4f}%")


# ==================== FIGURE 1: HEATMAP ====================

labels = list(map(str, DEPTHS))
matrix = df.pivot(index="Leaf", columns="Depth", values="Val_RMSE")[labels]

fig, ax = plt.subplots(figsize=(15, 5), layout="constrained")
im = ax.imshow(matrix, cmap="RdYlGn_r", aspect="auto")

for (i, j), value in np.ndenumerate(matrix.values):
    color = "white" if im.norm(value) < 0.15 or im.norm(value) > 0.8 else "black"
    ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=9, color=color)

x, y = labels.index(best["Depth"]), LEAVES.index(best["Leaf"])
ax.add_patch(plt.Rectangle((x-.5, y-.5), 1, 1, fill=False, ec="blue", lw=3))

ax.set_xticks(range(len(labels)), labels)
ax.set_yticks(range(len(LEAVES)), LEAVES)
ax.set(title="Validation RMSE Heatmap", xlabel="Max Depth", ylabel="Min Samples Leaf")
fig.colorbar(im, ax=ax, label="RMSE (kW)")


# ==================== FIGURE 2: COMPLEXITY ====================

fig, ax = create_figure("Decision Tree Complexity Analysis", 2, 2, (15, 9))
subset = df[df["Leaf"] == best["Leaf"]]
positions = np.arange(len(DEPTHS))

for leaf in LEAVES:
    ax[0].plot(positions, df[df["Leaf"] == leaf]["Val_RMSE"], "o-", label=f"Leaf {leaf}")

ax[0].set(title="Validation RMSE vs Depth", ylabel="RMSE (kW)")
ax[0].legend(fontsize=8)

for a, metric in zip(ax[1:3], ["RMSE", "R2"]):
    a.plot(positions, subset[f"Train_{metric}"], "o-", label="Training")
    a.plot(positions, subset[f"Val_{metric}"], "s-", label="Validation")
    a.axvline(x, color="green", ls="--", label="Best Depth")
    a.set(title=f"{metric} Comparison (Leaf = {best['Leaf']})", ylabel=metric)
    a.legend()

ax[3].bar(positions, subset["Gap"], color="seagreen")
ax[3].set(title="Generalization Gap", ylabel="RMSE Gap (kW)")

for a in ax:
    a.set_xticks(positions, labels)
    a.set_xlabel("Max Depth")
    a.grid(alpha=0.3)


# ==================== FIGURE 3: IMPORTANCE ====================

fig, ax = create_figure("Feature Importance", 1, 2, (14, 5))

for a, values, color, title in zip(
    ax, [importance, grouped], ["royalblue", "seagreen"],
    ["Individual Features", "Grouped Inputs"]
):
    values = values.sort_values()
    bars = a.barh(values.index, values.values, color=color)
    a.bar_label(bars, fmt="%.4f%%", padding=4)
    a.set(title=title, xlabel="Importance (%)", xlim=(0, 115))
    a.grid(axis="x", alpha=0.3)


# ==================== FIGURE 4: EVALUATION ====================

title = f"Decision Tree - Depth {best['Depth']}, Leaf {best['Leaf']}"
fig, ax = create_figure(title, 2, 2, (15, 10))

scatter = {"s": 8, "alpha": 0.25}
wind = X_val["Wind_Speed"]
limits = [min(y_val.min(), pred.min()), max(y_val.max(), pred.max())]

ax[0].scatter(y_val, pred, **scatter)
ax[0].plot(limits, limits, "r--")
ax[0].set(title="Actual vs Predicted", xlabel="Actual (kW)", ylabel="Predicted (kW)")

ax[1].scatter(wind, y_val, label="Actual", **scatter)
ax[1].scatter(wind, pred, label="Predicted", **scatter)
ax[1].axhline(RATED_POWER, color="red", ls="--", label="Rated Power")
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


# ==================== FIGURE 5: TREE STRUCTURE ====================

fig, ax = plt.subplots(figsize=(20, 9), layout="constrained")

plot_tree(
    best_model, feature_names=list(X_train.columns),
    max_depth=3, filled=True, rounded=True,
    precision=2, fontsize=9, ax=ax
)

ax.set_title("Decision Tree Structure - First 4 Levels", fontsize=15)


# ==================== FIGURE 6: COMPARISON ====================

fig, ax = create_figure("Model Comparison", 1, 3, (16, 5))
colors = ["royalblue", "darkorange", "seagreen"]

for a, metric in zip(ax, ["MAE", "RMSE", "R2"]):
    bars = a.bar(["Linear", "Poly D11", "Tree"], comparison[metric], color=colors)
    a.bar_label(bars, fmt="%.4f", padding=4)
    a.set_title(metric)
    a.set_ylim(0, comparison[metric].max() * 1.15)
    a.grid(axis="y", alpha=0.3)

print("\n=== EXPERIMENT COMPLETED ===")
print("Testing dataset remains unused.")

plt.show()