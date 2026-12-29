import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Variabel
wind = df["Wind Speed (m/s)"]
actual = df["LV ActivePower (kW)"]
theoretical = df["Theoretical_Power_Curve (KWh)"]
direction = df["Wind Direction (°)"]

# Performance ratio
df["PR"] = (
    actual / theoretical.where(theoretical >= 100)
) * 100

# Kondisi angin yang memenuhi threshold
df["Eligible"] = (
    (wind >= 4) &
    (theoretical > 0) &
    actual.notna()
)

# Zero power
df["Zero_Power"] = (
    df["Eligible"] &
    (actual <= 0)
)

# Nama sektor arah angin
sectors = [
    "N", "NNE", "NE", "ENE",
    "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW",
    "W", "WNW", "NW", "NNW"
]

# Validasi arah angin
valid_direction = direction.where(
    direction.between(0, 360)
)

# Mengelompokkan sudut ke 16 sektor
sector_index = (
    ((valid_direction + 11.25) % 360) // 22.5
).astype("Int64")

df["Sector"] = sector_index.map(
    dict(enumerate(sectors))
)

# Statistik setiap sektor
summary = df.groupby("Sector").agg(
    Total_Data=("Sector", "size"),
    Avg_Wind=("Wind Speed (m/s)", "mean"),
    Avg_Power=("LV ActivePower (kW)", "mean"),
    Median_PR=("PR", "median"),
    Eligible_Data=("Eligible", "sum"),
    Zero_Power=("Zero_Power", "sum")
)

summary = summary.reindex(sectors)

# Persentase zero power ketika angin mencukupi
summary["Zero_Percent"] = (
    summary["Zero_Power"] /
    summary["Eligible_Data"].replace(0, np.nan)
) * 100

# Menampilkan hasil
print("\n=== WIND DIRECTION ANALYSIS ===")

print(summary.round(2).to_string())

print("\n=== ARAH ANGIN DOMINAN ===")
print(summary["Total_Data"].idxmax())

print("\n=== RATA-RATA WIND SPEED TERTINGGI ===")
print(summary["Avg_Wind"].idxmax())

print("\n=== RATA-RATA POWER TERTINGGI ===")
print(summary["Avg_Power"].idxmax())

print("\n=== MEDIAN PR TERTINGGI ===")
print(summary["Median_PR"].idxmax())

print("\n=== ZERO POWER RATE TERTINGGI ===")
print(summary["Zero_Percent"].idxmax())

# Sudut setiap sektor
angles = np.linspace(
    0, 2 * np.pi, 16, endpoint=False
)

width = 2 * np.pi / 16

fig, ax = plt.subplots(
    2, 2,
    figsize=(14, 13),
    subplot_kw={"projection": "polar"}
)

# Fungsi visualisasi
def polar_chart(axis, values, title, color):

    axis.set_theta_zero_location("N")
    axis.set_theta_direction(-1)

    axis.bar(
        angles,
        values,
        width=width * 0.9,
        color=color,
        alpha=0.8,
        edgecolor="white",
        linewidth=1.2
    )

    axis.set_xticks(angles)
    axis.set_xticklabels(sectors)

    axis.set_title(
        title,
        fontsize=12,
        fontweight="bold",
        pad=25
    )

    axis.set_axisbelow(True)
    axis.grid(alpha=0.3)


# Distribusi arah angin
polar_chart(
    ax[0, 0],
    summary["Total_Data"],
    "Wind Direction Frequency",
    "royalblue"
)

# Rata-rata kecepatan angin
polar_chart(
    ax[0, 1],
    summary["Avg_Wind"],
    "Average Wind Speed (m/s)",
    "seagreen"
)

# Median performance ratio
polar_chart(
    ax[1, 0],
    summary["Median_PR"],
    "Median Performance Ratio (%)",
    "darkorange"
)

# Persentase zero power
polar_chart(
    ax[1, 1],
    summary["Zero_Percent"],
    "Zero Power Rate (%)",
    "crimson"
)

plt.tight_layout()
plt.savefig("output/Analisis Wind Direction")
plt.show()