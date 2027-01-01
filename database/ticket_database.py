"""Akses database AURA (PostgreSQL / Supabase).

Semua modul lain hanya memanggil get_connection() dan init_db() dari sini,
jadi mengganti backend database cukup mengubah satu file ini.

Konfigurasi:
- DATABASE_URL  : connection string Postgres (di .env atau st.secrets)
- AURA_DB_SCHEMA: opsional, dipakai test supaya tidak menyentuh tabel asli
"""

import time
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from config import settings

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"

# Supabase membatasi jumlah koneksi, dan pooler-nya (Supavisor) baru melepas
# sesi beberapa puluh detik setelah klien selesai. Saat test berjalan cepat
# (banyak koneksi dibuka-tutup beruntun) Postgres bisa menjawab
# "remaining connection slots are reserved...". Itu gangguan sesaat, jadi
# dicoba ulang beberapa kali sebelum menyerah.
CONNECTION_ATTEMPTS = 3
CONNECTION_RETRY_DELAY_SECONDS = 2

# (url, schema) yang tabelnya sudah dipastikan ada di proses ini. Dulu
# init_db() menjalankan DDL di setiap pemanggilan (setiap get_ticket /
# get_all_tickets), padahal cukup sekali per proses per database.
_initialized_key = None


def get_database_url():
    """Connection string Postgres; error jelas kalau belum diisi."""

    return settings.require_setting(
        "DATABASE_URL",
        hint="Isi di .env (lokal) atau st.secrets (deploy).",
    )


def _active_schema():
    """Schema yang dipakai koneksi (kosong = default, yaitu public)."""

    return settings.get_setting("AURA_DB_SCHEMA") or None


def get_connection(schema=None):
    """Buka koneksi baru. Baris hasil query berupa dict."""

    options = {}

    schema = schema or _active_schema()

    if schema:

        options["options"] = "-c search_path={}".format(schema)

    last_error = None

    for attempt in range(CONNECTION_ATTEMPTS):

        try:

            return psycopg.connect(
                get_database_url(),
                row_factory=dict_row,
                connect_timeout=15,
                **options,
            )

        except psycopg.OperationalError as error:

            last_error = error

            if attempt < CONNECTION_ATTEMPTS - 1:

                time.sleep(CONNECTION_RETRY_DELAY_SECONDS)

    raise last_error


def init_db(force=False):
    """Buat tabel dan indeks bila belum ada (idempotent, sekali per proses)."""

    global _initialized_key

    key = (get_database_url(), _active_schema() or "")

    if not force and _initialized_key == key:

        return

    sql = SCHEMA_FILE.read_text(encoding="utf-8")

    connection = get_connection()

    try:

        connection.execute(sql)
        connection.commit()

    finally:

        connection.close()

    _initialized_key = key


def reset_initialization_cache():
    """Lupakan status inisialisasi (dipakai test yang mengganti schema)."""

    global _initialized_key

    _initialized_key = None


if __name__ == "__main__":

    init_db(force=True)

    print("AURA database initialized successfully.")
