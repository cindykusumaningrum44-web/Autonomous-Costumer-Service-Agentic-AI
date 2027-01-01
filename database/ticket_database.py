import os
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


def _resolve_database_path():

    # Deployment (Streamlit Cloud / HF Spaces) bisa menunjuk ke volume
    # persisten, misal AURA_DATABASE_PATH=/data/aura_tickets.db
    configured = os.getenv("AURA_DATABASE_PATH", "").strip()

    if configured:

        return Path(configured).expanduser().resolve()

    return BASE_DIR / "database" / "aura_tickets.db"


DATABASE_PATH = _resolve_database_path()

# Path yang tabelnya sudah dipastikan ada di proses ini. Dulu init_db()
# menjalankan DDL di setiap pemanggilan (setiap get_ticket/get_all_tickets),
# padahal cukup sekali per proses per lokasi database.
_initialized_path = None


def get_connection():

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def init_db(force=False):
    """Buat tabel dan indeks bila belum ada (idempotent, sekali per proses)."""

    global _initialized_path

    if not force and _initialized_path == str(DATABASE_PATH):

        return

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = get_connection()

    try:

        # Main complaint ticket table

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE NOT NULL,
                complaint TEXT NOT NULL,
                complaint_category TEXT,
                priority TEXT,
                problem_summary TEXT,
                resolution_recommendation TEXT,
                ticket_status TEXT NOT NULL DEFAULT 'OPEN',
                human_authorization_required INTEGER DEFAULT 0,
                escalation_reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Human approval history

        connection.execute("""
            CREATE TABLE IF NOT EXISTS approval_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT NOT NULL,
                decision TEXT NOT NULL
                    CHECK(decision IN ('APPROVED', 'REJECTED')),
                reviewed_by TEXT NOT NULL,
                review_notes TEXT,
                reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (ticket_id)
                    REFERENCES tickets(ticket_id)
            )
        """)

        # Dipakai /admin/tickets (filter status + urutan terbaru) dan
        # get_pending_approvals().
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_tickets_status_created
            ON tickets (ticket_status, created_at DESC)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_approval_history_ticket
            ON approval_history (ticket_id, id DESC)
        """)

        connection.commit()

    finally:

        connection.close()

    _initialized_path = str(DATABASE_PATH)


def reset_initialization_cache():
    """Lupakan status inisialisasi (dipakai test yang mengganti DATABASE_PATH)."""

    global _initialized_path

    _initialized_path = None


if __name__ == "__main__":

    init_db(force=True)

    print("AURA database initialized successfully.")
    print("Database location:", DATABASE_PATH)
