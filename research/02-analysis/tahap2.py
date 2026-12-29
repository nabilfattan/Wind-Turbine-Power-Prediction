import pandas as pd
import matplotlib.pyplot as plt

# Membaca dataset
df = pd.read_csv("dataset/T1.csv")

# Menentukan variabel
x = df["Wind Speed (m/s)"]
y = df["LV ActivePower (kW)"]

# Membuat kanvas grafik
plt.figure(figsize=(12, 7))

# Membuat scatter plot
plt.scatter(x, y, s=5, alpha=0.3, color="royalblue")

# Informasi grafik
plt.title("Wind Speed vs Active Power")
plt.xlabel("Wind Speed (m/s)")
plt.ylabel("Active Power (kW)")

# Menampilkan grid
plt.grid(True, alpha=0.3)

# Merapikan tampilan
plt.tight_layout()

# Menyimpan grafik
plt.savefig("output/wind_speed_vs_power.png", dpi=300)
