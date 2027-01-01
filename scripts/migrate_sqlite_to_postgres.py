"""Pindahkan tiket SQLite lama ke PostgreSQL.

Jalankan: python -m scripts.migrate_sqlite_to_postgres

Aman diulang: tiket yang ticket_id-nya sudah ada di Postgres dilewati
(ON CONFLICT DO NOTHING), dan riwayat approval hanya disalin untuk tiket
yang belum punya riwayat.
"""

import sqlite3
from pathlib import Path

from database.ticket_database import get_connection, init_db

BASE_DIR = Path(__file__).resolve().parent.parent

SQLITE_PATH = BASE_DIR / "database" / "aura_tickets.db"


def main():

    if not SQLITE_PATH.exists():

        print("File SQLite tidak ada:", SQLITE_PATH)
        return

    source = sqlite3.connect(SQLITE_PATH)
    source.row_factory = sqlite3.Row

    try:

        tickets = source.execute(
            "SELECT * FROM tickets ORDER BY id"
        ).fetchall()

        approvals = source.execute(
            "SELECT * FROM approval_history ORDER BY id"
        ).fetchall()

    finally:

        source.close()

    init_db()

    target = get_connection()

    try:

        ticket_baru = 0

        for row in tickets:

            cursor = target.execute("""
                INSERT INTO tickets (
                    ticket_id,
                    complaint,
                    complaint_category,
                    priority,
                    problem_summary,
                    resolution_recommendation,
                    ticket_status,
                    human_authorization_required,
                    escalation_reason,
                    created_at,
                    updated_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (ticket_id) DO NOTHING
            """, (
                row["ticket_id"],
                row["complaint"],
                row["complaint_category"],
                row["priority"],
                row["problem_summary"],
                row["resolution_recommendation"],
                row["ticket_status"],
                row["human_authorization_required"],
                row["escalation_reason"],
                row["created_at"],
                row["updated_at"],
            ))

            ticket_baru += cursor.rowcount

        approval_baru = 0

        for row in approvals:

            cursor = target.execute("""
                INSERT INTO approval_history (
                    ticket_id,
                    decision,
                    reviewed_by,
                    review_notes,
                    reviewed_at
                )
                SELECT %s, %s, %s, %s, %s
                WHERE EXISTS (
                    SELECT 1 FROM tickets WHERE ticket_id = %s
                )
                AND NOT EXISTS (
                    SELECT 1 FROM approval_history
                    WHERE ticket_id = %s
                      AND reviewed_at = %s
                      AND decision = %s
                )
            """, (
                row["ticket_id"],
                row["decision"],
                row["reviewed_by"],
                row["review_notes"],
                row["reviewed_at"],
                row["ticket_id"],
                row["ticket_id"],
                row["reviewed_at"],
                row["decision"],
            ))

            approval_baru += cursor.rowcount

        target.commit()

    except Exception:

        target.rollback()
        raise

    finally:

        target.close()

    print("Tiket sumber   :", len(tickets))
    print("Tiket dipindah :", ticket_baru)
    print("Approval sumber:", len(approvals))
    print("Approval masuk :", approval_baru)


if __name__ == "__main__":

    main()
