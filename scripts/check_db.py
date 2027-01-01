"""Cek koneksi database. Jalankan: python -m scripts.check_db"""

import psycopg

from config import settings


def main():

    url = settings.require_setting(
        "DATABASE_URL",
        hint="Isi di .env (lokal) atau st.secrets (deploy).",
    )

    with psycopg.connect(url) as connection:

        version = connection.execute(
            "select version()"
        ).fetchone()[0]

        database, user = connection.execute(
            "select current_database(), current_user"
        ).fetchone()

    print("Koneksi OK")
    print("database:", database)
    print("user    :", user)
    print("server  :", version.split(",")[0])


if __name__ == "__main__":

    main()
