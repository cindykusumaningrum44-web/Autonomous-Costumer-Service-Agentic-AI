"""Ambil kasus uji dari dataset keluhan asli (Bitext).

Dataset: datasets/raw/text/bitext_train.csv
Kolom  : flags, instruction, category, intent, response

Yang diambil hanya ``instruction`` (teks keluhan) dan ``category`` (label
bawaan dataset). Label ``requires_approval`` dan ``escalation`` dibiarkan null
karena dataset aslinya tidak punya informasi itu.

Contoh:
    python -m scripts.build_eval_cases --per-category 3
"""

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SUMBER = BASE_DIR / "datasets" / "raw" / "text" / "bitext_train.csv"
TUJUAN = BASE_DIR / "datasets" / "evaluation" / "eval_cases_bitext.json"

# Kategori AURA. Sama dengan kategori dataset, jadi tidak perlu dipetakan.
KATEGORI_AURA = {
    "ACCOUNT", "ORDER", "REFUND", "CONTACT", "INVOICE", "PAYMENT",
    "FEEDBACK", "DELIVERY", "SHIPPING", "SUBSCRIPTION", "CANCEL", "OTHER"
}


def ambil_kasus(per_kategori, seed):

    acak = random.Random(seed)

    per_kategori_terkumpul = defaultdict(list)

    with SUMBER.open(encoding="utf-8", newline="") as berkas:

        for baris in csv.DictReader(berkas):

            kategori = (baris.get("category") or "").strip().upper()
            teks = (baris.get("instruction") or "").strip()

            if kategori in KATEGORI_AURA and teks:

                per_kategori_terkumpul[kategori].append(teks)

    kasus = []

    nomor = 1

    for kategori in sorted(per_kategori_terkumpul):

        contoh = per_kategori_terkumpul[kategori]

        # Ambil acak tapi tetap deterministik supaya bisa diulang.
        terpilih = acak.sample(contoh, min(per_kategori, len(contoh)))

        for teks in terpilih:

            kasus.append({
                "id": "bitext-{:02d}".format(nomor),
                "complaint": teks,
                "image_path": None,
                "expected": {
                    "category": kategori,
                    "requires_approval": None,
                    "escalation": None
                },
                "notes": "diambil dari dataset Bitext"
            })

            nomor += 1

    return kasus


def main():

    parser = argparse.ArgumentParser(description="Bangun kasus uji dari Bitext")

    parser.add_argument("--per-category", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default=str(TUJUAN))

    args = parser.parse_args()

    kasus = ambil_kasus(args.per_category, args.seed)

    if not kasus:

        raise SystemExit(
            "Tidak ada kasus terbaca. Cek apakah {} ada.".format(SUMBER)
        )

    tujuan = Path(args.output)

    tujuan.write_text(
        json.dumps(
            {
                "version": 1,
                "source": "bitext_train.csv",
                "description": "Kasus uji kategori dari dataset keluhan asli.",
                "cases": kasus
            },
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("{} kasus ditulis ke {}".format(len(kasus), tujuan))


if __name__ == "__main__":

    main()
