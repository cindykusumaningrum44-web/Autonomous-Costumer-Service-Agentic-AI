
from datasets import load_dataset
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_DIR / "datasets" / "raw" / "text"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DATASET_ID = "bitext/Bitext-customer-support-llm-chatbot-training-dataset"

print("=" * 60)
print("AURA - DOWNLOADING CUSTOMER SUPPORT DATASET")
print("=" * 60)

try:
    print("\n[1] Connecting to Hugging Face...")

    dataset = load_dataset(DATASET_ID)

    # Tampilkan seluruh split yang tersedia
    print("\n[2] DATASET SPLIT INFORMATION")

    total_rows = 0

    for split_name, split_data in dataset.items():
        row_count = len(split_data)
        total_rows += row_count

        print(f"{split_name}: {row_count} rows")

    print(f"\nTotal seluruh split: {total_rows} rows")

    # Simpan seluruh split
    print("\n[3] SAVING DATASET")

    for split_name, split_data in dataset.items():
        df = split_data.to_pandas()

        output_file = OUTPUT_DIR / f"bitext_{split_name}.csv"

        df.to_csv(
            output_file,
            index=False,
            encoding="utf-8-sig"
        )

        print(f"\nSplit: {split_name}")
        print(f"Rows: {len(df)}")
        print(f"Columns: {list(df.columns)}")
        print(f"Saved: {output_file}")

    print("\nDOWNLOAD COMPLETED")

except Exception as error:
    print("\nDOWNLOAD FAILED")
    print(f"Error: {error}")
    raise
