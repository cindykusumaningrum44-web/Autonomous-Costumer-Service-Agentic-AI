"""Tindakan bisnis nyata untuk sebuah tiket.

AURA tidak terhubung ke payment gateway. Karena itu dibedakan:
APPROVED = manusia mengizinkan, EXECUTED = tindakan benar-benar sudah
dikerjakan operator di sistem aslinya.
"""

from database.ticket_database import get_connection, init_db


def record_business_action(ticket_id, action_type, action_detail="", created_by=None):
    """Catat tindakan yang harus dikerjakan manusia (status PENDING)."""
    init_db()
    connection = get_connection()
    try:
        row = connection.execute(
            """
            INSERT INTO business_actions
                (ticket_id, action_type, action_detail, action_status, created_by)
            VALUES (%s, %s, %s, 'PENDING', %s)
            RETURNING *
            """,
            (ticket_id, action_type, (action_detail or "").strip(), created_by),
        ).fetchone()
        connection.commit()
        return dict(row)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_business_actions(ticket_id):
    """Semua tindakan untuk satu tiket, terbaru dulu."""
    init_db()
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT * FROM business_actions
            WHERE ticket_id = %s
            ORDER BY id DESC
            """,
            (ticket_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def execute_business_action(ticket_id, action_id, executed_by, execution_note=""):
    """PENDING -> EXECUTED, sekaligus tiket -> RESOLVED (satu transaksi)."""
    executed_by = (executed_by or "").strip()
    if not executed_by:
        raise ValueError("Who executed the action must be stated.")

    init_db()
    connection = get_connection()
    try:
        ticket = connection.execute(
            "SELECT ticket_status FROM tickets WHERE ticket_id = %s FOR UPDATE",
            (ticket_id,),
        ).fetchone()
        if not ticket:
            raise ValueError("Ticket not found.")
        if ticket["ticket_status"] not in ("APPROVED", "IN_PROGRESS"):
            raise PermissionError(
                "Tindakan hanya boleh dieksekusi setelah tiket disetujui. "
                "Status sekarang: " + ticket["ticket_status"]
            )

        action = connection.execute(
            "SELECT action_status FROM business_actions "
            "WHERE id = %s AND ticket_id = %s FOR UPDATE",
            (action_id, ticket_id),
        ).fetchone()
        if not action:
            raise ValueError("Business action not found for this ticket.")
        if action["action_status"] != "PENDING":
            raise ValueError(
                "Only PENDING actions can be executed. Status: "
                + action["action_status"]
            )

        row = connection.execute(
            """
            UPDATE business_actions
            SET action_status = 'EXECUTED',
                executed_by = %s,
                execution_note = %s,
                executed_at = CURRENT_TIMESTAMP
            WHERE id = %s
            RETURNING *
            """,
            (executed_by, (execution_note or "").strip(), action_id),
        ).fetchone()

        connection.execute(
            """
            UPDATE tickets
            SET ticket_status = 'RESOLVED',
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = %s
            """,
            (ticket_id,),
        )
        connection.commit()
        return dict(row)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def mark_business_action_failed(ticket_id, action_id, executed_by, execution_note=""):
    """Tandai gagal. Tiket TIDAK dianggap selesai."""
    executed_by = (executed_by or "").strip()
    if not executed_by:
        raise ValueError("Who attempted the action must be stated.")

    init_db()
    connection = get_connection()
    try:
        row = connection.execute(
            """
            UPDATE business_actions
            SET action_status = 'FAILED',
                executed_by = %s,
                execution_note = %s,
                executed_at = CURRENT_TIMESTAMP
            WHERE id = %s AND ticket_id = %s AND action_status = 'PENDING'
            RETURNING *
            """,
            (executed_by, (execution_note or "").strip(), action_id, ticket_id),
        ).fetchone()
        if not row:
            raise ValueError("No PENDING action with that id for this ticket.")
        connection.commit()
        return dict(row)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def has_executed_action(ticket_id):
    """True kalau tiket sudah punya tindakan berstatus EXECUTED."""
    init_db()
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT 1 AS ada FROM business_actions "
            "WHERE ticket_id = %s AND action_status = 'EXECUTED' LIMIT 1",
            (ticket_id,),
        ).fetchone()
        return row is not None
    finally:
        connection.close()
