import pandas as pd

print("Loading Instagram dataset...")

df = pd.read_csv("../data/raw/instagram/Instagram_Analytics.csv")

print("Columns detected:")
print(df.columns)

print("\nTransforming dataset to match main schema...")

insta = pd.DataFrame()

# Platform column
insta["platform"] = "Instagram"

# Create IDs
insta["post_id"] = df["post_id"]
insta["user_id"] = df["account_id"]
insta["username"] = "instagram_user"

# 🔥 CREATE POST TEXT (very important trick)
# We generate text from available analytics fields
insta["post_text"] = (
    "Media: " + df["media_type"].astype(str) +
    " Category: " + df["content_category"].astype(str) +
    " Traffic: " + df["traffic_source"].astype(str) +
    " CTA: " + df["has_call_to_action"].astype(str)
)

# Create hashtags field using hashtags_count
insta["hashtags"] = "hashtags_" + df["hashtags_count"].astype(str)

# Map engagement metrics
insta["like_count"] = df["likes"]
insta["comment_count"] = df["comments"]

print("\nPreview of transformed dataset:")
print(insta.head())

import os

print("\nSaving processed dataset...")

# create processed folder if it doesn't exist
os.makedirs("../data/processed", exist_ok=True)

insta.to_csv("../data/processed/instagram_processed.csv", index=False)

print("✅ Instagram dataset processed successfully!")
print("Rows:", insta.shape)