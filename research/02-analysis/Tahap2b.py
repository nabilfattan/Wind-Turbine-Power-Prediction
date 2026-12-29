import pandas as pd
import matplotlib.pyplot as plt
df = pd.read_csv("dataset/T1.csv")

wind = df["Wind Speed (m/s)"]
power = df["LV ActivePower (kW)"]
theoretical = df["Theoretical_Power_Curve (KWh)"]

# Kondisi angin cukup tetapi daya nol atau negatif
anomali = df[
    (wind >= 4) &
    (power <= 0) &
    (theoretical > 0)
]

print("\n=== ANALISIS ANOMALI ===")

print("Total dataset:", len(df))
print("Jumlah anomali:", len(anomali))

persentase = len(anomali) / len(df) * 100

print(f"Persentase anomali: {persentase:.2f}%")

print("\nStatistik anomali:")
print(anomali.describe())

print("\nContoh data anomali:")
print(anomali.head(10))

#Grafik Anomali
plt.figure(figsize=(14, 7))

plt.scatter(
    wind,
    power,
    color="royalblue",
    alpha=0.25,
    s=10,
    label="All Data"
)

plt.scatter(
    anomali["Wind Speed (m/s)"],
    anomali["LV ActivePower (kW)"],
    color="red",
    alpha=0.7,
    s=15,
    label="Zero Power Anomaly"
)

plt.axvline(
    x=4,
    color="orange",
    linestyle="--",
    label="Detection Threshold"
)


plt.title("Wind Turbine Zero Power Anomaly Detection")
plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Active Power (kW)")
plt.legend()
plt.grid(alpha=0.3)
plt.savefig("output/wind speed vs power anomali", dpi=300)
plt.show()