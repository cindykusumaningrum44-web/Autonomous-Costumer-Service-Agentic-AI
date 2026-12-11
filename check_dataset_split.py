
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "datasets" / "processed"

files = {
    "Train": DATA_DIR / "train.csv",
    "Validation": DATA_DIR / "validation.csv",
    "Test": DATA_DIR / "test.csv"
}

datasets = {}

print("=" * 60)
print("AURA - DATASET SPLIT VALIDATION")
print("=" * 60)

for name, path in files.items():
    df = pd.read_csv(path)
    datasets[name] = df

    print(f"\n{name}")
    print("Rows:", len(df))
    print("Missing values:", df.isnull().sum().sum())
    print("Unique categories:", df["category"].nunique())

# Bandingkan proporsi kategori
print("\nCATEGORY DISTRIBUTION (%)")

for name, df in datasets.items():
    print(f"\n{name}")
    print(
        (df["category"].value_counts(normalize=True) * 100)
        .round(2)
        .sort_index()
    )

# Pastikan tidak ada baris identik lintas split
train_set = set(map(tuple, datasets["Train"].values.tolist()))
validation_set = set(map(tuple, datasets["Validation"].values.tolist()))
test_set = set(map(tuple, datasets["Test"].values.tolist()))

print("\nCROSS-SPLIT DUPLICATE CHECK")
print("Train vs Validation:", len(train_set & validation_set))
print("Train vs Test:", len(train_set & test_set))
print("Validation vs Test:", len(validation_set & test_set))

print("\nVALIDATION COMPLETED")
