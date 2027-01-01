"""Ukur kualitas AURA pada kasus berlabel.

Cara pakai:

    python -m scripts.evaluate_quality --limit 5      # coba cepat
    python -m scripts.evaluate_quality                # semua kasus

Yang dihasilkan:
    reports/eval_report.json  - hasil mentah per kasus + metrik
    reports/eval_report.md    - ringkasan siap dibaca

Tiket dibuat di schema sementara lalu dibuang, jadi data asli tidak tersentuh.
"""

import argparse
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg import sql

BASE_DIR = Path(__file__).resolve().parent.parent

CASES_FILE = BASE_DIR / "datasets" / "evaluation" / "eval_cases.json"
REPORT_JSON = BASE_DIR / "reports" / "eval_report.json"
REPORT_MD = BASE_DIR / "reports" / "eval_report.md"

# Jeda antar kasus supaya tidak kena rate limit Groq.
DEFAULT_DELAY_SECONDS = 3.0


def _url_database():
    from database.ticket_database import get_database_url

    return get_database_url()


def buat_schema_sementara():
    """Schema sekali pakai: hasil evaluasi tidak mengotori tabel asli."""

    schema = "eval_" + uuid.uuid4().hex[:8]

    connection = psycopg.connect(_url_database())
    connection.execute(
        sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema))
    )
    connection.commit()
    connection.close()

    return schema


def hapus_schema(schema):

    connection = psycopg.connect(_url_database())
    connection.execute(
        sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
    )
    connection.commit()
    connection.close()


PRIORITAS_MENDESAK = ("HIGH", "CRITICAL")


def perlu_eskalasi(priority):
    """Kasus dianggap mendesak bila prioritas naik ke HIGH/CRITICAL.

    Catatan: ``escalation_reason`` TIDAK dipakai di sini karena ikut terisi
    setiap kali tiket butuh otorisasi manusia, sehingga bukan sinyal eskalasi
    yang berdiri sendiri.
    """

    return str(priority or "").upper() in PRIORITAS_MENDESAK


def jalankan_satu_kasus(run_aura, kasus):

    mulai = time.perf_counter()

    try:

        final = run_aura(
            complaint=kasus["complaint"],
            image_path=kasus.get("image_path")
        )["final_response"]

        hasil = {
            "category": final.get("category"),
            "requires_approval": bool(
                final.get("human_authorization_required")
            ),
            "escalation": perlu_eskalasi(final.get("priority")),
            "risk_type": final.get("risk_type"),
            "escalation_reason": final.get("escalation_reason"),
            "priority": final.get("priority"),
            "ticket_status": final.get("ticket_status"),
            "error": None
        }

    except Exception as error:  # evaluasi harus lanjut walau satu kasus gagal

        hasil = {
            "category": None,
            "requires_approval": None,
            "escalation": None,
            "risk_type": None,
            "escalation_reason": None,
            "priority": None,
            "ticket_status": None,
            "error": "{}: {}".format(type(error).__name__, error)
        }

    hasil["latency_seconds"] = round(time.perf_counter() - mulai, 2)

    return hasil


def hitung_metrik(records):

    dinilai = [r for r in records if not r["predicted"]["error"]]
    gagal = len(records) - len(dinilai)

    kategori = [
        r for r in dinilai
        if r["expected"].get("category")
    ]
    benar_kategori = [
        r for r in kategori
        if r["predicted"]["category"] == r["expected"]["category"]
    ]

    gate = [
        r for r in dinilai
        if r["expected"].get("requires_approval") is not None
    ]
    benar_gate = [
        r for r in gate
        if r["predicted"]["requires_approval"] == r["expected"]["requires_approval"]
    ]

    wajib_eskalasi = [
        r for r in dinilai if r["expected"].get("escalation") is True
    ]
    tertangkap = [
        r for r in wajib_eskalasi if r["predicted"]["escalation"] is True
    ]

    tidak_eskalasi = [
        r for r in dinilai if r["expected"].get("escalation") is False
    ]
    salah_eskalasi = [
        r for r in tidak_eskalasi if r["predicted"]["escalation"] is True
    ]

    latensi = sorted(r["predicted"]["latency_seconds"] for r in dinilai)

    def persen(bagian, total):

        if not total:
            return None

        return round(100.0 * bagian / total, 1)

    return {
        "kasus_dievaluasi": len(records),
        "kasus_error": gagal,
        "akurasi_kategori": persen(len(benar_kategori), len(kategori)),
        "jumlah_kategori_dinilai": len(kategori),
        "akurasi_gate_persetujuan": persen(len(benar_gate), len(gate)),
        "jumlah_gate_dinilai": len(gate),
        "kasus_mendesak_tertangkap": persen(len(tertangkap), len(wajib_eskalasi)),
        "jumlah_kasus_mendesak": len(wajib_eskalasi),
        "prioritas_mendesak_berlebihan": persen(
            len(salah_eskalasi), len(tidak_eskalasi)
        ),
        "latensi_rata_rata_detik": (
            round(sum(latensi) / len(latensi), 2) if latensi else None
        ),
        "latensi_p95_detik": (
            latensi[int(0.95 * (len(latensi) - 1))] if latensi else None
        )
    }


def tulis_laporan_markdown(laporan):

    baris = [
        "# Laporan evaluasi kualitas AURA",
        "",
        "Dihasilkan: {}".format(laporan["generated_at"]),
        "Model teks: `{}`".format(laporan["model"]),
        "Jumlah kasus: {}".format(laporan["metrics"]["kasus_dievaluasi"]),
        "",
        "| Metrik | Nilai |",
        "|---|---|",
    ]

    labels = [
        ("akurasi_kategori", "Akurasi kategori"),
        ("akurasi_gate_persetujuan", "Ketepatan gate persetujuan manusia"),
        ("kasus_mendesak_tertangkap", "Kasus mendesak yang terdeteksi HIGH/CRITICAL"),
        ("prioritas_mendesak_berlebihan", "Prioritas mendesak berlebihan (false positive)"),
        ("latensi_rata_rata_detik", "Latensi rata-rata (detik)"),
        ("latensi_p95_detik", "Latensi p95 (detik)"),
        ("kasus_error", "Kasus gagal diproses")
    ]

    for kunci, label in labels:

        nilai = laporan["metrics"].get(kunci)

        baris.append(
            "| {} | {} |".format(label, "-" if nilai is None else nilai)
        )

    baris += ["", "## Kasus yang tidak sesuai", ""]

    salah = [
        r for r in laporan["results"]
        if not r["predicted"]["error"]
        and (
            (r["expected"].get("category") and r["predicted"]["category"] != r["expected"]["category"])
            or (
                r["expected"].get("requires_approval") is not None
                and r["predicted"]["requires_approval"] != r["expected"]["requires_approval"]
            )
            or (
                r["expected"].get("escalation") is not None
                and r["predicted"]["escalation"] != r["expected"]["escalation"]
            )
        )
    ]

    if not salah:

        baris.append("Tidak ada.")

    for r in salah:

        baris.append(
            "- `{}` harapan={} hasil={}".format(
                r["id"],
                r["expected"],
                {k: v for k, v in r["predicted"].items() if k not in ("latency_seconds", "error")}
            )
        )

    REPORT_MD.write_text("\n".join(baris) + "\n", encoding="utf-8")


def main():

    parser = argparse.ArgumentParser(description="Evaluasi kualitas AURA")

    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY_SECONDS)
    parser.add_argument("--only", default=None, help="satu id kasus, mis. case-02")
    parser.add_argument(
        "--cases",
        default=str(CASES_FILE),
        help="file kasus; default datasets/evaluation/eval_cases.json"
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="pakai hasil yang sudah ada di eval_report.json, lanjutkan sisanya"
    )

    args = parser.parse_args()

    kasus = json.loads(Path(args.cases).read_text(encoding="utf-8"))["cases"]

    if args.only:

        kasus = [k for k in kasus if k["id"] == args.only]

    if args.limit:

        kasus = kasus[:args.limit]

    schema = buat_schema_sementara()

    # Harus di-set SEBELUM modul database/graph dipakai.
    os.environ["AURA_DB_SCHEMA"] = schema

    from database import ticket_database as db

    db.reset_initialization_cache()

    from orchestration.graph import run_aura
    from config.settings import GROQ_MODEL

    records = []

    # Hasil lama yang bisa dipakai ulang (kuota Groq hanya 100 request/hari).
    sudah_ada = {}

    if args.resume and REPORT_JSON.is_file():

        try:

            lama = json.loads(REPORT_JSON.read_text(encoding="utf-8"))

            sudah_ada = {r["id"]: r for r in lama.get("results", [])}

        except (json.JSONDecodeError, KeyError):

            sudah_ada = {}

    try:

        for kasus_ke, item in enumerate(kasus, start=1):

            if item["id"] in sudah_ada:

                records.append(sudah_ada[item["id"]])

                print("[{}] sudah ada, dilewati".format(item["id"]))

                continue

            hasil = jalankan_satu_kasus(run_aura, item)

            records.append({
                "id": item["id"],
                "complaint": item["complaint"],
                "expected": item["expected"],
                "predicted": hasil
            })

            print(
                "[{}/{}] {} kategori={} (harap {}) eskalasi={} {:.1f}s".format(
                    kasus_ke,
                    len(kasus),
                    item["id"],
                    hasil["category"],
                    item["expected"]["category"],
                    hasil["escalation"],
                    hasil["latency_seconds"]
                )
            )

            time.sleep(args.delay)

    finally:

        hapus_schema(schema)

    laporan = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": GROQ_MODEL,
        "metrics": hitung_metrik(records),
        "results": records
    }

    REPORT_JSON.write_text(
        json.dumps(laporan, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    tulis_laporan_markdown(laporan)

    print(json.dumps(laporan["metrics"], indent=2, ensure_ascii=False))
    print("Laporan: {}".format(REPORT_JSON))
    print("Ringkasan: {}".format(REPORT_MD))


if __name__ == "__main__":

    main()
