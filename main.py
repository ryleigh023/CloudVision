import pandas as pd
from textblob import TextBlob
import matplotlib.pyplot as plt

print("Step 1: Loading MASTER dataset...")

# 🔥 Load FINAL merged dataset
filename = "data/processed/master_social_media.csv"
df = pd.read_csv(filename, encoding="latin1")

print("Dataset loaded successfully!")
print("Rows:", df.shape[0])

# 🔹 Sentiment function
def analyze_sentiment(text):
    if pd.isna(text):
        return "Neutral"
    analysis = TextBlob(str(text))
    if analysis.sentiment.polarity > 0:
        return "Positive"
    elif analysis.sentiment.polarity < 0:
        return "Negative"
    else:
        return "Neutral"

print("\nStep 2: Running sentiment analysis...")

# Use first 500 rows for faster demo
df_subset = df.head(500).copy()

# Make sure column exists
if "post_text" not in df_subset.columns:
    raise Exception("post_text column missing in dataset!")

df_subset["sentiment_result"] = df_subset["post_text"].apply(analyze_sentiment)

print("Sentiment analysis completed!")

# 🔹 Count sentiments
sentiment_counts = df_subset["sentiment_result"].value_counts()

print("\nSentiment counts:")
print(sentiment_counts)

# 🔹 Plot graph
plt.figure(figsize=(10,6))
sentiment_counts.plot(kind="bar")

plt.title("BrandVoice: Sentiment Analysis Progress")
plt.xlabel("Sentiment")
plt.ylabel("Number of Posts")

print("\nDisplaying chart...")
plt.show()