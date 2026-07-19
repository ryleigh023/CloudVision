import pandas as pd
import os

print("Step 1: Loading OLD dataset...")

# Load your existing merged dataset
old_df = pd.read_csv("../processed_sample.csv")

print("Old dataset shape:", old_df.shape)
print("Old dataset columns:", list(old_df.columns))

print("\nStep 2: Loading Instagram dataset...")

insta_df = pd.read_csv("../data/processed/instagram_processed.csv")

print("Instagram dataset shape:", insta_df.shape)
print("Instagram dataset columns:", list(insta_df.columns))

print("\nStep 3: Aligning columns...")

# Make sure both datasets have same columns
common_columns = list(set(old_df.columns).intersection(set(insta_df.columns)))

old_df = old_df[common_columns]
insta_df = insta_df[common_columns]

print("Common columns used:", common_columns)

print("\nStep 4: Merging datasets...")

final_df = pd.concat([old_df, insta_df], ignore_index=True)

print("Final merged dataset shape:", final_df.shape)

print("\nStep 5: Saving MASTER dataset...")

# Ensure folder exists
os.makedirs("../data/processed", exist_ok=True)

final_df.to_csv("../data/processed/master_social_media.csv", index=False)

print("\n🎉 SUCCESS — MASTER DATASET CREATED")