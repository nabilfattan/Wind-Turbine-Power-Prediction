import pandas as pd
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Konversi waktu
df["Date/Time"] = pd.to_datetime(
    df["Date/Time"],
    format="%d %m %Y %H:%M"
)

# Mengurutkan berdasarkan waktu
df = df.sort_values("Date/Time").reset_index(drop=True)

# Variabel
wind = df["Wind Speed (m/s)"]
actual = df["LV ActivePower (kW)"]
theoretical = df["Theoretical_Power_Curve (KWh)"]

# Identifikasi zero power sesuai Tahap 2B
df["Zero_Power"] = (
    (wind >= 4) &
    (actual <= 0) &
    (theoretical > 0)
)

# Menghitung selisih waktu antar data
df["Time_Difference"] = (
    df["Date/Time"].diff().dt.total_seconds() / 60
)

# Membuat kelompok kejadian
# Kelompok baru jika status berubah
# atau interval waktu tidak 10 menit
df["Event_ID"] = (
    (df["Zero_Power"] != df["Zero_Power"].shift()) |
    (df["Time_Difference"] != 10)
).cumsum()

# Mengambil data anomali
anomali = df[df["Zero_Power"]].copy()

# Mengelompokkan kejadian anomali
events = anomali.groupby("Event_ID").agg(
    Start_Time=("Date/Time", "min"),
    Last_Sample=("Date/Time", "max"),
    Total_Data=("Date/Time", "size"),
    Avg_Wind=("Wind Speed (m/s)", "mean"),
    Max_Wind=("Wind Speed (m/s)", "max"),
    Avg_Theoretical=("Theoretical_Power_Curve (KWh)", "mean")
)

# Estimasi durasi
events["Duration_Minutes"] = events["Total_Data"] * 10
events["Duration_Hours"] = events["Duration_Minutes"] / 60

# Mengurutkan berdasarkan durasi
events = events.sort_values(
    "Duration_Hours",
    ascending=False
)

# Hasil analisis
print("\n=== TEMPORAL ANOMALY ANALYSIS ===")

print("Total data anomali:", len(anomali))
print("Jumlah kejadian:", len(events))

print(
    "Total durasi (jam):",
    round(events["Duration_Hours"].sum(), 2)
)

print(
    "Durasi terpanjang (jam):",
    round(events["Duration_Hours"].max(), 2)
)

print(
    "Rata-rata durasi (jam):",
    round(events["Duration_Hours"].mean(), 2)
)

print(
    "Median durasi (jam):",
    round(events["Duration_Hours"].median(), 2)
)

print("\n=== 10 KEJADIAN TERLAMA ===")
print(
    events.head(10).to_string(
        float_format=lambda x: f"{x:.2f}"
    )
)

duration = events["Duration_Minutes"]

print("\n=== DISTRIBUSI DURASI ===")

print("10 menit:",
      (duration == 10).sum())

print("20-50 menit:",
      ((duration >= 20) & (duration < 60)).sum())

print("1-3 jam:",
      ((duration >= 60) & (duration < 180)).sum())

print("3-6 jam:",
      ((duration >= 180) & (duration < 360)).sum())

print("6-12 jam:",
      ((duration >= 360) & (duration < 720)).sum())

print("12-24 jam:",
      ((duration >= 720) & (duration < 1440)).sum())

print(">= 24 jam:",
      (duration >= 1440).sum())

# Analisis per bulan
df["Month"] = df["Date/Time"].dt.month

monthly = df.groupby("Month")["Zero_Power"].agg(
    ["sum", "count"]
)

monthly["Duration_Hours"] = monthly["sum"] * 10 / 60

monthly["Percentage"] = (
    monthly["sum"] / monthly["count"] * 100
)

print("\n=== ANOMALI PER BULAN ===")
print(monthly.round(2))

# Visualisasi
fig, ax = plt.subplots(3, 1, figsize=(15, 13))

# Grafik 1 - Timeline
ax[0].scatter(
    df["Date/Time"],
    wind,
    s=3,
    alpha=0.3,
    color="royalblue",
    label="Wind Speed"
)

ax[0].scatter(
    anomali["Date/Time"],
    anomali["Wind Speed (m/s)"],
    s=8,
    color="red",
    alpha=0.7,
    label="Zero Power"
)

ax[0].set_title("Zero Power Anomaly Timeline")
ax[0].set_ylabel("Wind Speed (m/s)")
ax[0].legend()
ax[0].grid(alpha=0.3)

# Grafik 2 - Durasi per bulan
ax[1].bar(
    monthly.index,
    monthly["Duration_Hours"],
    color="tomato",
    edgecolor="black"
)

ax[1].set_title("Monthly Zero Power Duration")
ax[1].set_ylabel("Duration (Hours)")
ax[1].set_xticks(range(1, 13))
ax[1].set_xlabel("Month")
ax[1].grid(axis="y", alpha=0.3)

# Grafik 3 - Persentase per bulan
ax[2].bar(
    monthly.index,
    monthly["Percentage"],
    color="royalblue",
    edgecolor="black"
)

ax[2].set_title("Monthly Zero Power Percentage")
ax[2].set_ylabel("Percentage (%)")
ax[2].set_xticks(range(1, 13))
ax[2].set_xlabel("Month")
ax[2].grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig("output/Temporal Anomaly Analisis")
plt.show()