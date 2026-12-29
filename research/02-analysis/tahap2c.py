import pandas as pd
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Mendefinisikan variabel
wind = df["Wind Speed (m/s)"]
actual = df["LV ActivePower (kW)"]
theoretical = df["Theoretical_Power_Curve (KWh)"]

# Statistik
print("=== ACTUAL POWER ===")
print(actual.describe())

print("\n=== THEORETICAL POWER CURVE ===")
print(theoretical.describe())

# Mengurutkan data berdasarkan wind speed
df_sorted = df.sort_values("Wind Speed (m/s)")

# Visualisasi
plt.figure(figsize=(14, 7))

plt.scatter(
    wind,
    actual,
    color="royalblue",
    alpha=0.2,
    s=10,
    label="Actual Power"
)

plt.plot(
    df_sorted["Wind Speed (m/s)"],
    df_sorted["Theoretical_Power_Curve (KWh)"],
    color="red",
    linewidth=2,
    label="Theoretical Power Curve"
)

plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Recorded Value")
plt.title("Actual vs Theoretical Power Curve")

plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("output/Theorical Power Curve", dpi=300)
plt.show()