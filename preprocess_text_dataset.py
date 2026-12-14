
import pandas as pd
import re
import json

from pathlib import Path
from sklearn.model_selection import train_test_split

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_DIR / "datasets" / "raw" / "text" / "bitext_train.csv"
OUTPUT_DIR = PROJECT_DIR / "datasets" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

print("=" * 60)
print("AURA - TEXT DATA PREPROCESSING")
print("=" * 60)

# 1. Load dataset
df = pd.read_csv(INPUT_FILE)

print("\n[1] ORIGINAL DATA")
print("Rows:", len(df))
print("Columns:", df.columns.tolist())

# 2. Validasi kolom
required_columns = ["instruction", "category", "intent", "response"]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing columns: {missing_columns}")

# 3. Bersihkan teks
def clean_text(text):
    text = str(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

for col in ["instruction", "response"]:
    df[col] = df[col].apply(clean_text)

# 4. Hapus data kosong
before_missing = len(df)

df = df.dropna(subset=required_columns).copy()

df = df[
    (df["instruction"] != "") &
    (df["category"].astype(str).str.strip() != "") &
    (df["intent"].astype(str).str.strip() != "") &
    (df["response"] != "")
].copy()

removed_missing = before_missing - len(df)

# 5. Hapus duplikat identik
before_duplicates = len(df)

df = df.drop_duplicates(
    subset=required_columns,
    keep="first"
).copy()

removed_duplicates = before_duplicates - len(df)

df = df.reset_index(drop=True)

print("\n[2] CLEANING RESULTS")
print("Removed empty records:", removed_missing)
print("Removed exact duplicates:", removed_duplicates)
print("Remaining rows:", len(df))

# 6. Periksa distribusi kategori
print("\n[3] CATEGORY DISTRIBUTION")
print(df["category"].value_counts())

category_counts = df["category"].value_counts()

if category_counts.min() < 3:
    raise ValueError(
        "Ada kategori dengan kurang dari 3 data. "
        "Periksa distribusi sebelum melakukan split."
    )

# 7. Split train dan temporary
train_df, temp_df = train_test_split(
    df,
    test_size=0.20,
    random_state=RANDOM_STATE,
    stratify=df["category"]
)

# 8. Split validation dan test
validation_df, test_df = train_test_split(
    temp_df,
    test_size=0.50,
    random_state=RANDOM_STATE,
    stratify=temp_df["category"]
)

# 9. Simpan dataset
splits = {
    "train": train_df,
    "validation": validation_df,
    "test": test_df
}

for name, data in splits.items():
    output_file = OUTPUT_DIR / f"{name}.csv"
    data.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )
    print(f"\nSaved {name}: {len(data)} rows")

# 10. Simpan laporan
report = {
    "source": "Bitext Customer Support",
    "source_split": "train",
    "original_rows": int(len(pd.read_csv(INPUT_FILE))),
    "processed_rows": int(len(df)),
    "removed_empty_records": int(removed_missing),
    "removed_exact_duplicates": int(removed_duplicates),
    "train_rows": int(len(train_df)),
    "validation_rows": int(len(validation_df)),
    "test_rows": int(len(test_df)),
    "random_state": RANDOM_STATE,
    "category_distribution": {
        str(k): int(v)
        for k, v in df["category"].value_counts().items()
    }
}

with open(
    REPORT_DIR / "preprocessing_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4, ensure_ascii=False)

print("\n" + "=" * 60)
print("PREPROCESSING COMPLETED")
print("Output:", OUTPUT_DIR)
print("=" * 60)
