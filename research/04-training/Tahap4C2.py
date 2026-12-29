import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import ParameterGrid
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from preprocessing import prepare_dataset


# ==================== CONFIGURATION ====================

speed = ["Wind_Speed"]
direction = ["Direction_Sin", "Direction_Cos"]
month = ["Month_Sin", "Month_Cos"]

scenarios = {
    "A": speed,
    "B": speed + direction,
    "C": speed + month,
    "D": speed + direction + month
}

labels = ["Speed", "Speed + Direction", "Speed + Month", "All Features"]

grid = ParameterGrid({
    "max_depth": [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, None],
    "min_samples_leaf": [1, 5, 10, 20, 50, 100]
})


# ==================== DATASET ====================

data = prepare_dataset()

X_train, y_train = data["X_train"], np.asarray(data["y_train"]).ravel()
X_val, y_val = data["X_val"], np.asarray(data["y_val"]).ravel()
X_all, y_all = data["X_val_all"], np.asarray(data["y_val_all"]).ravel()

print("\n=== DATASET INFORMATION ===")
print("Training       :", X_train.shape)
print("Validation     :", X_val.shape)
print("Total Models   :", len(grid) * len(scenarios))


# ==================== FUNCTIONS ====================

def evaluate(y, pred):
    return {
        "MAE": mean_absolute_error(y, pred),
        "RMSE": np.sqrt(mean_squared_error(y, pred)),
        "R2": r2_score(y, pred)
    }


def show(title, df):
    print(f"\n=== {title} ===")
    print(df.round(6).to_string(index=False))


# ==================== TRAINING ====================

results, models = [], {}

for name, features in scenarios.items():
    print(f"Training scenario {name}: {features}")

    Xtr, Xv = X_train[features], X_val[features]
    best_rmse = np.inf

    for params in grid:
        model = DecisionTreeRegressor(**params, random_state=42)
        model.fit(Xtr, y_train)

        train = evaluate(y_train, model.predict(Xtr))
        val = evaluate(y_val, model.predict(Xv))

        results.append({
            "Scenario": name,
            "Features": len(features),
            "Depth": str(params["max_depth"]),
            "Leaf": params["min_samples_leaf"],
            "Train_RMSE": train["RMSE"],
            "MAE": val["MAE"],
            "RMSE": val["RMSE"],
            "R2": val["R2"],
            "Gap": val["RMSE"] - train["RMSE"]
        })

        if val["RMSE"] < best_rmse:
            best_rmse = val["RMSE"]
            models[name] = model

df = pd.DataFrame(results)

fixed = df[(df["Depth"] == "9") & (df["Leaf"] == 10)].copy()
best = df.loc[df.groupby("Scenario")["RMSE"].idxmin()].copy()

show("FIXED HYPERPARAMETER", fixed)
show("OPTIMIZED HYPERPARAMETER", best)


# ==================== FEATURE CONTRIBUTION ====================

comparisons = {
    "Direction added to Speed": ("A", "B"),
    "Month added to Speed": ("A", "C"),
    "Month added to Speed+Direction": ("B", "D"),
    "Direction added to Speed+Month": ("C", "D"),
    "Direction + Month added": ("A", "D")
}

for title, table in [("FIXED", fixed), ("OPTIMIZED", best)]:
    scores = table.set_index("Scenario")
    contribution = []

    for description, (a, b) in comparisons.items():
        before, after = scores.loc[a], scores.loc[b]

        contribution.append({
            "Comparison": description,
            "MAE_Reduction": before.MAE - after.MAE,
            "RMSE_Reduction": before.RMSE - after.RMSE,
            "RMSE_Reduction_%": (1 - after.RMSE / before.RMSE) * 100,
            "R2_Increase": after.R2 - before.R2
        })

    show(f"{title} FEATURE CONTRIBUTION", pd.DataFrame(contribution))


# ==================== ADDITIONAL EVALUATION ====================

predictions, additional = {}, []

for name, features in scenarios.items():
    model = models[name]
    pred = model.predict(X_val[features])
    all_metrics = evaluate(y_all, model.predict(X_all[features]))
    predictions[name] = pred

    additional.append({
        "Scenario": name,
        "All_MAE": all_metrics["MAE"],
        "All_RMSE": all_metrics["RMSE"],
        "All_R2": all_metrics["R2"],
        "Negative": np.sum(pred < 0),
        "Above_Rated": np.sum(pred > 3600),
        "Mean_Residual": np.mean(y_val - pred),
        "Leaves": model.get_n_leaves()
    })

show("ADDITIONAL EVALUATION", pd.DataFrame(additional))


# ==================== ERROR PER WIND SPEED ====================

wind = X_val["Wind_Speed"].to_numpy()
bins = [0, 3, 5, 8, 10, 12, 15, np.inf]
regions = []

for low, high in zip(bins[:-1], bins[1:]):
    mask = (wind >= low) & (wind < high)

    if not mask.any():
        continue

    row = {"Wind Speed": f"{low}-{high}", "Samples": mask.sum()}

    for name, pred in predictions.items():
        row[name] = np.sqrt(np.mean((y_val[mask] - pred[mask]) ** 2))

    regions.append(row)

regional = pd.DataFrame(regions)
show("RMSE PER WIND SPEED (kW)", regional)


# ==================== FINAL RANKING ====================

best["NMAE"] = best["MAE"] / 3600 * 100
best["NRMSE"] = best["RMSE"] / 3600 * 100

ranking = best.sort_values("RMSE")
show("FINAL RANKING", ranking)

winner = ranking.iloc[0]

print("\n=== BEST SCENARIO ===")
print("Scenario :", winner["Scenario"])
print("Features :", scenarios[winner["Scenario"]])
print(f"MAE      : {winner['MAE']:.4f} kW")
print(f"RMSE     : {winner['RMSE']:.4f} kW")
print(f"R2       : {winner['R2']:.6f}")


# ==================== FIGURE 1: COMPARISON ====================

fig, axes = plt.subplots(1, 3, figsize=(17, 5), layout="constrained")
fig.suptitle("Feature Ablation Study - Decision Tree", fontsize=15)

x = np.arange(4)

for ax, metric in zip(axes, ["MAE", "RMSE", "R2"]):
    for table, offset, color, title in [
        (fixed, -0.19, "royalblue", "Fixed"),
        (best, 0.19, "darkorange", "Optimized")
    ]:
        bars = ax.bar(x + offset, table[metric], 0.38, color=color, label=title)
        ax.bar_label(bars, fmt="%.5f" if metric == "R2" else "%.2f", fontsize=8)

    ax.set_xticks(x, ["A", "B", "C", "D"])
    ax.set_title(metric)
    ax.set_xlabel("Scenario")
    ax.margins(y=0.2)
    ax.grid(axis="y", alpha=0.3)
    ax.legend()


# ==================== FIGURE 2: POWER CURVE ====================

fig, axes = plt.subplots(2, 2, figsize=(15, 10), layout="constrained",
                         sharex=True, sharey=True)

fig.suptitle("Power Curve - Optimized Decision Tree", fontsize=15)

for ax, (name, pred), label in zip(axes.flat, predictions.items(), labels):
    score = best.loc[best["Scenario"] == name].iloc[0]

    ax.scatter(wind, y_val, s=6, alpha=0.2, label="Actual")
    ax.scatter(wind, pred, s=6, alpha=0.3, label="Predicted")
    ax.axhline(3600, color="red", ls="--", lw=1)

    ax.set_title(f"{name}: {label}\nRMSE = {score.RMSE:.2f} kW | R² = {score.R2:.6f}")
    ax.set(xlabel="Wind Speed (m/s)", ylabel="Power (kW)")
    ax.grid(alpha=0.3)
    ax.legend()


# ==================== FIGURE 3: REGIONAL ERROR ====================

fig, ax = plt.subplots(figsize=(13, 6), layout="constrained")

for name, label in zip(scenarios, labels):
    ax.plot(regional["Wind Speed"], regional[name], "o-", lw=2, label=label)

ax.set(title="RMSE per Wind Speed Region", xlabel="Wind Speed (m/s)",
       ylabel="RMSE (kW)")
ax.grid(alpha=0.3)
ax.legend()


# ==================== FIGURE 4: RESIDUAL ====================

fig, axes = plt.subplots(2, 2, figsize=(15, 9), layout="constrained",
                         sharex=True, sharey=True)

fig.suptitle("Residual Comparison", fontsize=15)

for ax, (name, pred), label in zip(axes.flat, predictions.items(), labels):
    ax.scatter(wind, y_val - pred, s=6, alpha=0.25, color="seagreen")
    ax.axhline(0, color="red", ls="--")
    ax.set(title=f"{name}: {label}", xlabel="Wind Speed (m/s)", ylabel="Residual (kW)")
    ax.grid(alpha=0.3)

print("\nExperiment completed. Testing dataset remains unused.")

plt.show()