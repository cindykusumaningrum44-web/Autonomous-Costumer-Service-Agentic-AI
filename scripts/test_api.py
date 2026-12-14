"""
Smoke test end-to-end untuk AURA API.

Jalankan saat server uvicorn sudah hidup:
    python -u -m scripts.test_api

Opsi:
    python -u -m scripts.test_api --base-url http://127.0.0.1:8001
    python -u -m scripts.test_api --skip-workflow   (lewati POST /complaints)
"""

import argparse
import io
import os
import sys

import requests
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

DEFAULT_BASE_URL = os.getenv(
    "AURA_BASE_URL",
    "http://127.0.0.1:8000"
)

ADMIN_KEY = os.getenv("AURA_ADMIN_KEY", "")

PASS = "PASS"
FAIL = "FAIL"

results = []


def check(name, response, expected_status, extra=None):
    """Catat satu hasil tes."""

    ok = response.status_code == expected_status

    if ok and extra is not None:

        try:

            ok = bool(extra(response.json()))

        except Exception:

            ok = False

    results.append((name, ok, response.status_code, expected_status))

    status = PASS if ok else FAIL

    print(f"[{status}] {name} -> {response.status_code} (harap {expected_status})")

    return ok


def make_image_bytes():
    """Buat gambar JPEG kecil di memori."""

    buffer = io.BytesIO()

    Image.new("RGB", (600, 400), (200, 60, 60)).save(
        buffer,
        format="JPEG"
    )

    buffer.seek(0)

    return buffer


def run(base_url, skip_workflow):

    admin_headers = {"X-Admin-Key": ADMIN_KEY}

    print(f"Base URL: {base_url}")
    print(f"Admin key terkonfigurasi: {'ya' if ADMIN_KEY else 'TIDAK'}")
    print("-" * 60)

    # 1. Endpoint publik

    check(
        "GET /",
        requests.get(f"{base_url}/", timeout=15),
        200,
        lambda d: d.get("status") == "RUNNING"
    )

    check(
        "GET /health",
        requests.get(f"{base_url}/health", timeout=15),
        200,
        lambda d: d.get("status") == "healthy"
    )

    # 2. Validasi input

    check(
        "POST /complaints (kosong) ditolak",
        requests.post(
            f"{base_url}/complaints",
            data={"complaint": "   "},
            timeout=30
        ),
        400
    )

    check(
        "POST /complaints (terlalu panjang) ditolak",
        requests.post(
            f"{base_url}/complaints",
            data={"complaint": "x" * 5001},
            timeout=30
        ),
        400
    )

    # 3. Auth admin

    check(
        "GET /admin/tickets tanpa key",
        requests.get(f"{base_url}/admin/tickets", timeout=15),
        403 if ADMIN_KEY else 503
    )

    check(
        "GET /admin/tickets key salah",
        requests.get(
            f"{base_url}/admin/tickets",
            headers={"X-Admin-Key": "salah-banget"},
            timeout=15
        ),
        403
    )

    ticket_id = os.getenv("AURA_TEST_TICKET_ID", "")

    # 4. Workflow penuh (butuh Groq, lambat)

    if not skip_workflow:

        print("-" * 60)
        print("Menjalankan workflow (bisa 1-2 menit)...")

        text_case = requests.post(
            f"{base_url}/complaints",
            data={"complaint": "Barang saya rusak saat diterima, saya minta ganti rugi"},
            timeout=300
        )

        if check(
            "POST /complaints (teks)",
            text_case,
            201,
            lambda d: d.get("status") == "SUCCESS"
        ):

            ticket_id = text_case.json()["result"]["ticket_id"]

            print(f"         tiket teks: {ticket_id}")

        image_case = requests.post(
            f"{base_url}/complaints",
            data={"complaint": "Paket saya penyok dan isinya pecah"},
            files={"image": ("rusak.jpg", make_image_bytes(), "image/jpeg")},
            timeout=300
        )

        check(
            "POST /complaints (teks + gambar)",
            image_case,
            201,
            lambda d: d.get("result", {}).get("image_inspected") is True
        )

        bad_image = requests.post(
            f"{base_url}/complaints",
            data={"complaint": "Gambar tidak valid"},
            files={"image": ("palsu.jpg", io.BytesIO(b"bukan gambar"), "image/jpeg")},
            timeout=60
        )

        check(
            "POST /complaints (gambar rusak) ditolak",
            bad_image,
            400
        )

    # 5. Endpoint admin dengan key valid

    if ADMIN_KEY:

        check(
            "GET /admin/tickets",
            requests.get(
                f"{base_url}/admin/tickets",
                headers=admin_headers,
                timeout=20
            ),
            200,
            lambda d: d.get("status") == "SUCCESS"
        )

        check(
            "GET /admin/approvals",
            requests.get(
                f"{base_url}/admin/approvals",
                headers=admin_headers,
                timeout=20
            ),
            200,
            lambda d: d.get("status") == "SUCCESS"
        )

        if ticket_id:

            check(
                "GET /tickets/{id}",
                requests.get(
                    f"{base_url}/tickets/{ticket_id}",
                    headers=admin_headers,
                    timeout=20
                ),
                200,
                lambda d: d.get("ticket", {}).get("ticket_id") == ticket_id
            )

        check(
            "GET /tickets/{id} tidak ada",
            requests.get(
                f"{base_url}/tickets/AURA-TIDAK-ADA",
                headers=admin_headers,
                timeout=20
            ),
            404
        )

        # 6. Review + validasi keputusan

        pending = requests.get(
            f"{base_url}/admin/approvals",
            headers=admin_headers,
            timeout=20
        ).json().get("tickets", [])

        if pending:

            target = pending[0]["ticket_id"]

            check(
                "POST review decision ngawur",
                requests.post(
                    f"{base_url}/admin/tickets/{target}/review",
                    headers=admin_headers,
                    json={
                        "decision": "XYZ",
                        "reviewed_by": "smoke-test",
                        "review_notes": "validasi schema"
                    },
                    timeout=30
                ),
                422
            )

            check(
                "POST review tiket tidak ada",
                requests.post(
                    f"{base_url}/admin/tickets/AURA-TIDAK-ADA/review",
                    headers=admin_headers,
                    json={
                        "decision": "APPROVED",
                        "reviewed_by": "smoke-test",
                        "review_notes": "validasi 404"
                    },
                    timeout=30
                ),
                404
            )

            check(
                "POST review alias 'approve'",
                requests.post(
                    f"{base_url}/admin/tickets/{target}/review",
                    headers=admin_headers,
                    json={
                        "decision": "approve",
                        "reviewed_by": "smoke-test",
                        "review_notes": "approve lewat alias"
                    },
                    timeout=30
                ),
                200,
                lambda d: d.get("decision") == "APPROVED"
            )

            check(
                "POST review ulang tiket sama",
                requests.post(
                    f"{base_url}/admin/tickets/{target}/review",
                    headers=admin_headers,
                    json={
                        "decision": "REJECTED",
                        "reviewed_by": "smoke-test",
                        "review_notes": "harus 409"
                    },
                    timeout=30
                ),
                409
            )

            check(
                "GET /admin/tickets/{id}/history",
                requests.get(
                    f"{base_url}/admin/tickets/{target}/history",
                    headers=admin_headers,
                    timeout=20
                ),
                200,
                lambda d: d.get("total", 0) >= 1
            )

        else:

            print("[SKIP] Tidak ada tiket PENDING_APPROVAL untuk dites review.")

    else:

        print("[SKIP] AURA_ADMIN_KEY kosong di .env, tes admin dilewati.")

    # Ringkasan

    print("-" * 60)

    failed = [item for item in results if not item[1]]

    print(f"Total: {len(results)} tes, {len(results) - len(failed)} lulus, {len(failed)} gagal")

    if failed:

        for name, _, got, expected in failed:

            print(f"  GAGAL: {name} (dapat {got}, harap {expected})")

        return 1

    return 0


def main():

    parser = argparse.ArgumentParser(description="Smoke test AURA API")

    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)

    parser.add_argument("--skip-workflow", action="store_true")

    args = parser.parse_args()

    try:

        return run(args.base_url.rstrip("/"), args.skip_workflow)

    except requests.exceptions.ConnectionError:

        print(
            f"ERROR: tidak bisa connect ke {args.base_url}. "
            "Pastikan uvicorn sudah jalan."
        )

        return 2


if __name__ == "__main__":

    sys.exit(main())
