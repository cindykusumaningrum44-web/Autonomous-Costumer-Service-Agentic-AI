
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = BASE_DIR / "database" / "aura_tickets.db"


def get_connection():

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def init_db():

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

        connection.commit()

    finally:

        connection.close()


if __name__ == "__main__":

    init_db()

    print("AURA database initialized successfully.")
    print("Database location:", DATABASE_PATH)
