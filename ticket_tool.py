
import sqlite3
import uuid

from database.ticket_database import (
    get_connection,
    init_db
)


def create_ticket(
    complaint,
    supervisor_result=None,
    analysis_result=None,
    resolution_result=None
):
    """
    Membuat tiket keluhan baru dan menyimpannya ke SQLite.
    """

    init_db()

    supervisor_result = supervisor_result or {}
    analysis_result = analysis_result or {}
    resolution_result = resolution_result or {}

    ticket_id = "AURA-" + uuid.uuid4().hex[:10].upper()

    authorization_required = bool(
        resolution_result.get(
            "human_authorization_required",
            False
        )
    )

    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO tickets (
                ticket_id,
                complaint,
                complaint_category,
                priority,
                problem_summary,
                resolution_recommendation,
                ticket_status,
                human_authorization_required,
                escalation_reason
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ticket_id,
            complaint,
            supervisor_result.get("complaint_category", "OTHER"),
            supervisor_result.get("priority", "MEDIUM"),
            analysis_result.get("problem_summary", "Not analyzed"),
            resolution_result.get(
                "resolution_recommendation",
                "Pending review"
            ),
            "PENDING_APPROVAL" if authorization_required else "OPEN",
            int(authorization_required),
            resolution_result.get("escalation_reason", "None")
        ))

        connection.commit()

        return get_ticket(ticket_id)

    finally:
        connection.close()


def get_ticket(ticket_id):
    """
    Mengambil informasi tiket berdasarkan nomor tiket.
    """

    connection = get_connection()

    try:
        ticket = connection.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?",
            (ticket_id,)
        ).fetchone()

        return dict(ticket) if ticket else None

    finally:
        connection.close()


def update_ticket_status(ticket_id, new_status):
    """
    Memperbarui status tiket.
    """

    valid_statuses = [
        "OPEN",
        "IN_PROGRESS",
        "PENDING_APPROVAL",
        "RESOLVED",
        "CLOSED",
        "ESCALATED"
    ]

    if new_status not in valid_statuses:
        raise ValueError("Invalid ticket status.")

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE tickets
            SET ticket_status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = ?
        """, (new_status, ticket_id))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()
