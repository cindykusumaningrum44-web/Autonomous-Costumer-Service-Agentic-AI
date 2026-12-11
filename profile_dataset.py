
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "datasets" / "processed" / "train.csv"

df = pd.read_csv(DATA_FILE)

print("=" * 60)
print("AURA - DATASET PROFILING")
print("=" * 60)

# 1. Informasi kolom
print("\n[1] COLUMN INFORMATION")
print(df.info())

# 2. Distribusi intent
print("\n[2] TOP 20 INTENTS")
print(df["intent"].value_counts().head(20))

# 3. Distribusi flags
print("\n[3] FLAGS DISTRIBUTION")
if "flags" in df.columns:
    print(df["flags"].value_counts(dropna=False).head(20))

# 4. Contoh data berdasarkan kategori
print("\n[4] SAMPLE COMPLAINTS")

for category in df["category"].unique():
    sample = df[df["category"] == category].head(1)

    for _, row in sample.iterrows():
        print("\nCATEGORY:", row["category"])
        print("INTENT:", row["intent"])
        print("INSTRUCTION:", row["instruction"])
        print("RESPONSE:", row["response"])
        print("-" * 60)

# 5. Jumlah intent unik
print("\n[5] UNIQUE LABELS")
print("Unique categories:", df["category"].nunique())
print("Unique intents:", df["intent"].nunique())

# 6. Simpan profil
output_file = PROJECT_DIR / "reports" / "dataset_profile.txt"

with open(output_file, "w", encoding="utf-8") as file:
    file.write("AURA DATASET PROFILE\n\n")

    file.write("CATEGORY DISTRIBUTION\n")
    file.write(df["category"].value_counts().to_string())

    file.write("\n\nINTENT DISTRIBUTION\n")
    file.write(df["intent"].value_counts().to_string())

    file.write("\n\nFLAGS DISTRIBUTION\n")
    if "flags" in df.columns:
        file.write(df["flags"].value_counts(dropna=False).to_string())

print("\nPROFILE SAVED:", output_file)
print("\nPROFILING COMPLETED")
