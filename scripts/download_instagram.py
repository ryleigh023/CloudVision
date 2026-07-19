import kagglehub
import shutil
import os

print("Step 1: Downloading dataset from Kaggle...")

# This downloads dataset into hidden cache folder in your PC
path = kagglehub.dataset_download("kundanbedmutha/instagram-analytics-dataset")

print("Dataset downloaded to temporary path:", path)

print("Step 2: Creating project folder for Instagram data...")

# This is where we WANT the dataset to live inside your project
destination = "../data/raw/instagram"

os.makedirs(destination, exist_ok=True)

print("Step 3: Copying files into project...")

# Copy all files from Kaggle cache → your project folder
for file in os.listdir(path):
    shutil.copy(os.path.join(path, file), destination)

print("SUCCESS: Instagram dataset is now inside data/raw/instagram")