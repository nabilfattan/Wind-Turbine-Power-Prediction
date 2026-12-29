import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Variabel
wind = df["Wind Speed (m/s)"]
actual = df["LV ActivePower (kW)"]
direction = df["Wind Direction (°)"]
theoretical = df["Theoretical_Power_Curve (KWh)"]

# Sektor arah angin
sectors = [
    "N", "NNE", "NE", "ENE",
    "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW",
    "W", "WNW", "NW", "NNW"
]

# Konversi arah angin ke sektor
valid_direction = direction.where(
    direction.between(0, 360)
)

sector_index = (
    ((valid_direction + 11.25) % 360) // 22.5
).astype("Int64")

df["Sector"] = sector_index.map(
    dict(enumerate(sectors))
)

# Wind speed binning
df["Wind_Bin"] = np.floor(wind / 0.5) * 0.5

# Performance ratio
df["PR"] = (
    actual / theoretical.where(theoretical >= 100)
) * 100

# Data untuk analisis
data = df[
    (wind >= 4) &
    (wind < 13.5) &
    (actual > 0) &
    (df["Sector"].notna())
].copy()

# Statistik setiap sektor dan wind bin
stats = data.groupby(
    ["Wind_Bin", "Sector"]
).agg(
    Count=("LV ActivePower (kW)", "count"),
    Avg_Wind=("Wind Speed (m/s)", "mean"),
    Median_Power=("LV ActivePower (kW)", "median"),
    Median_PR=("PR", "median"),
    PR_Count=("PR", "count")
).reset_index()

# Minimum sampel per kelompok
minimum_samples = 30

valid = stats[
    stats["Count"] >= minimum_samples
].copy()

# Pivot median power
power_table = valid.pivot(
    index="Wind_Bin",
    columns="Sector",
    values="Median_Power"
).reindex(columns=sectors)

# Pivot jumlah data
count_table = stats.pivot(
    index="Wind_Bin",
    columns="Sector",
    values="Count"
).reindex(columns=sectors)

# Pivot performance ratio
pr_table = valid[
    valid["PR_Count"] >= minimum_samples
].pivot(
    index="Wind_Bin",
    columns="Sector",
    values="Median_PR"
).reindex(columns=sectors)

print("\n=== MEDIAN POWER PER SECTOR ===")
print(power_table.round(2).to_string())

print("\n=== JUMLAH SAMPEL PER SECTOR ===")
print(count_table.fillna(0).astype(int).to_string())

print("\n=== MEDIAN PR PER SECTOR ===")
print(pr_table.round(2).to_string())

# Analisis perbedaan antar sektor
comparison = pd.DataFrame()

comparison["Valid_Sectors"] = power_table.count(axis=1)

comparison["Min_Power"] = power_table.min(axis=1)
comparison["Max_Power"] = power_table.max(axis=1)

comparison["Difference_kW"] = (
    comparison["Max_Power"] -
    comparison["Min_Power"]
)

comparison["Difference_Percent"] = (
    comparison["Difference_kW"] /
    power_table.median(axis=1)
) * 100

# Minimal dua sektor agar bisa dibandingkan
comparison = comparison[
    comparison["Valid_Sectors"] >= 2
]

print("\n=== PERBEDAAN DAYA ANTAR SEKTOR ===")
print(comparison.round(2).to_string())

# Sektor dominan
selected_sectors = [
    "NNE", "NE", "ENE",
    "S", "SSW", "SW"
]

colors = [
    "royalblue",
    "deepskyblue",
    "purple",
    "darkorange",
    "red",
    "seagreen"
]

fig, ax = plt.subplots(
    2, 1,
    figsize=(15, 12)
)

# Grafik pertama - Median power
for sector, color in zip(selected_sectors, colors):

    ax[0].plot(
        power_table.index + 0.25,
        power_table[sector],
        marker="o",
        markersize=4,
        linewidth=2,
        label=sector,
        color=color
    )

ax[0].set_title(
    "Power Curve Comparison by Wind Direction"
)

ax[0].set_xlabel("Wind Speed (m/s)")
ax[0].set_ylabel("Median Active Power (kW)")
ax[0].legend()
ax[0].grid(alpha=0.3)

# Grafik kedua - Performance Ratio
for sector, color in zip(selected_sectors, colors):

    ax[1].plot(
        pr_table.index + 0.25,
        pr_table[sector],
        marker="o",
        markersize=4,
        linewidth=2,
        label=sector,
        color=color
    )

ax[1].axhline(
    100,
    color="black",
    linestyle="--",
    label="Theoretical Reference"
)

ax[1].set_title(
    "Performance Ratio by Wind Direction"
)

ax[1].set_xlabel("Wind Speed (m/s)")
ax[1].set_ylabel("Median Performance Ratio (%)")
ax[1].legend()
ax[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("output/Pengaruh arah angin terhadap performa")
plt.show()