
import pandas as pd
import os

file_path = "dataset/isl_dataset.csv"

print("\nMED04 Dataset Verification")
print("-----------------------------------")

if not os.path.exists(file_path):
    print("Dataset CSV file not found!")
    print("Expected location:", file_path)
    exit()

df = pd.read_csv(file_path)

print("Total samples:", len(df))
print("Total columns:", len(df.columns))

print("\nSamples per sign:")

for sign, count in df["label"].value_counts().items():
    print(f"{sign}: {count}")

print("\nMissing values:", df.isnull().sum().sum())

if len(df.columns) == 127:
    print("Column structure: Correct")
else:
    print("Column structure: Incorrect")

print("-----------------------------------")
print("Verification completed.")
