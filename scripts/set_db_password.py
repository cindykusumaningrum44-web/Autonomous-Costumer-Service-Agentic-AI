"""Simpan password database ke .env dengan URL-encoding yang benar.

Jalankan: python -m scripts.set_db_password

Password diketik lewat getpass (tidak tampil di layar dan tidak masuk
history shell), diketik 2x untuk mencegah typo, lalu di-URL-encode dan
ditempel ke DATABASE_URL di .env. Setelah itu koneksi langsung diuji.
"""

import getpass
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


def main():

    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()

    index = None
    current = None

    for i, line in enumerate(lines):

        if line.startswith("DATABASE_URL="):

            index = i
            current = line.split("=", 1)[1].strip()

    if current is None:

        print("DATABASE_URL belum ada di .env. Buat barisnya dulu.")
        return

    parts = urlsplit(current)

    first = getpass.getpass("Password database: ").strip()

    if not first:

        print("Dibatalkan.")
        return

    second = getpass.getpass("Ulangi password  : ").strip()

    if first != second:

        print("Dua isian berbeda — dibatalkan, tidak ada yang diubah.")
        return

    netloc = "{}:{}@{}".format(
        parts.username,
        quote(first, safe=""),
        parts.hostname,
    )

    if parts.port:

        netloc += ":" + str(parts.port)

    updated = urlunsplit(
        (parts.scheme, netloc, parts.path, parts.query, parts.fragment)
    )

    lines[index] = "DATABASE_URL=" + updated

    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("Password tersimpan (URL-encoded). Menguji koneksi...")

    try:

        import psycopg

        with psycopg.connect(updated, connect_timeout=10) as connection:

            version = connection.execute(
                "select version()"
            ).fetchone()[0]

        print("Koneksi OK —", version.split(",")[0])

    except Exception as error:

        first_line = str(error).splitlines()[0]

        print("Koneksi GAGAL:", first_line)
        print("Periksa: password benar? project ref di username sudah cocok?")


if __name__ == "__main__":

    main()
