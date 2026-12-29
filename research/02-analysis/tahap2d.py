import pandas as pd
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Mendefinisikan variabel
wind = df["Wind Speed (m/s)"]
actual = df["LV ActivePower (kW)"]
theoretical = df["Theoretical_Power_Curve (KWh)"]

# Menghitung selisih daya
df["Power_Deviation"] = actual - theoretical

# Menghindari pembagian dengan nilai nol
# dan daya teoritis yang terlalu kecil
df["Performance_Ratio"] = (
    actual / theoretical.where(theoretical >= 100)
) * 100

# Statistik
print("\n=== POWER DEVIATION ===")
print(df["Power_Deviation"].describe())

print("\n=== PERFORMANCE RATIO ===")
print(df["Performance_Ratio"].describe())

# Distribusi performance ratio
pr = df["Performance_Ratio"].dropna()

print("\n=== DISTRIBUSI PERFORMA ===")

print("Total data valid :", len(pr))
print("PR <= 0%         :", (pr <= 0).sum())
print("PR 0-50%         :", ((pr > 0) & (pr < 50)).sum())
print("PR 50-80%        :", ((pr >= 50) & (pr < 80)).sum())
print("PR 80-90%        :", ((pr >= 80) & (pr < 90)).sum())
print("PR 90-110%       :", ((pr >= 90) & (pr <= 110)).sum())
print("PR > 110%        :", (pr > 110).sum())

# Visualisasi
fig, ax = plt.subplots(2, 1, figsize=(14, 11))

# Grafik pertama
ax[0].scatter(
    wind,
    df["Power_Deviation"],
    s=8,
    alpha=0.25,
    color="royalblue"
)

ax[0].axhline(
    0,
    color="red",
    linestyle="--"
)

ax[0].set_title("Wind Speed vs Power Deviation")
ax[0].set_xlabel("Wind Speed (m/s)")
ax[0].set_ylabel("Power Deviation (kW)")
ax[0].grid(alpha=0.3)

# Grafik kedua
ax[1].scatter(
    wind,
    df["Performance_Ratio"],
    s=8,
    alpha=0.25,
    color="royalblue"
)

ax[1].axhline(
    100,
    color="green",
    linestyle="--",
    label="Theoretical Performance"
)

ax[1].axhline(
    80,
    color="red",
    linestyle="--",
    label="80% Reference"
)

ax[1].set_title("Wind Speed vs Performance Ratio")
ax[1].set_xlabel("Wind Speed (m/s)")
ax[1].set_ylabel("Performance Ratio (%)")
ax[1].legend()
ax[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("output/Performance Ratio and Power Deviation")
plt.show()