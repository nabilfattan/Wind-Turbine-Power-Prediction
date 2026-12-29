import pandas as pd
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 150)
df = pd.read_csv("dataset/T1.csv")

print(df.head())

#Test Dataset
print("\nUkuran dataset")
print(df.shape)

print("\nNama kolom")
print(df.columns)

print("\nInformasi dataset")
df.info()

print("\nStatistik dataset")
print(df.describe())

print("\nMissing value")
print(df.isnull().sum())

print("\nData duplikat")
print(df.duplicated().sum())