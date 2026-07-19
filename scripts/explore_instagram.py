import pandas as pd

print("Loading Instagram dataset...")

df = pd.read_csv("../data/raw/instagram/Instagram_Analytics.csv")

print("\nFirst 5 rows:")
print(df.head())

print("\nColumn names:")
print(df.columns)

print("\nDataset shape:")
print(df.shape)