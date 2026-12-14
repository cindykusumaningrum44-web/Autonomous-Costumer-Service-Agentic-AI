import pandas as pd
from pathlib import Path
import json

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_DIR
    / "datasets"
    / "raw"
    / "text"
    / "bitext_train.csv"
)

REPORT_DIR = PROJECT_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("AURA - DATASET QUALITY AUDIT")
print("=" * 60)

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        f"Dataset tidak ditemukan: {INPUT_FILE}"
    )

df = pd.read_csv(INPUT_FILE)

print("\n[1] DATASET INFORMATION")
print("Total rows:", len(df))
print("Total columns:", len(df.columns))
print("Columns:", df.columns.tolist())

print("\n[2] MISSING VALUES")
missing = df.isnull().sum()
print(missing)

print("\n[3] DUPLICATE RECORDS")
duplicate_count = int(df.duplicated().sum())
print("Duplicates:", duplicate_count)

print("\n[4] CATEGORY DISTRIBUTION")
if "category" in df.columns:
    category_counts = df["category"].value_counts(dropna=False)
    print(category_counts)
    category_counts.to_csv(
        REPORT_DIR / "category_distribution.csv"
    )

print("\n[5] INTENT DISTRIBUTION")
if "intent" in df.columns:
    intent_counts = df["intent"].value_counts(dropna=False)
    print(intent_counts)
    intent_counts.to_csv(
        REPORT_DIR / "intent_distribution.csv"
    )

print("\n[6] TEXT LENGTH ANALYSIS")

for column in ["instruction", "response"]:
    if column in df.columns:
        lengths = df[column].fillna("").astype(str).str.len()

        print(f"\nColumn: {column}")
        print("Mean:", round(lengths.mean(), 2))
        print("Minimum:", lengths.min())
        print("Maximum:", lengths.max())

print("\n[7] SAMPLE DATA")

sample_columns = [
    col for col in
    ["instruction", "category", "intent", "response"]
    if col in df.columns
]

print(df[sample_columns].head(5).to_string(index=False))

summary = {
    "dataset_name": "Bitext Customer Support",
    "total_rows": int(len(df)),
    "total_columns": int(len(df.columns)),
    "columns": df.columns.tolist(),
    "missing_values": {
        str(k): int(v) for k, v in missing.items()
    },
    "duplicate_records": duplicate_count
}

report_file = REPORT_DIR / "text_dataset_audit.json"

with open(report_file, "w", encoding="utf-8") as file:
    json.dump(summary, file, indent=4, ensure_ascii=False)

print("\n" + "=" * 60)
print("AUDIT COMPLETED")
print("Report saved:", report_file)
print("=" * 60)
