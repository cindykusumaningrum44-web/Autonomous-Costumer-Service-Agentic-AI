
import uuid

from database.ticket_database import (
    get_connection,
    init_db
)

from tools.policy_gates import (
    requires_human_authorization,
    ticket_status_for
)


def create_ticket(
    complaint,
    supervisor_result=None,
    analysis_result=None,
    resolution_result=None
):

    init_db()

    supervisor_result = supervisor_result or {}
    analysis_result = analysis_result or {}
    resolution_result = resolution_result or {}

    ticket_id = (
        "AURA-" + uuid.uuid4().hex[:10].upper()
    )

    # Aturan gate manusia hanya ditulis di tools/policy_gates.py
    authorization_required = requires_human_authorization(        resolution_result.get(
            "human_authorization_required"
        )
    )

    ticket_status = ticket_status_for(authorization_required)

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
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            ticket_id,
            complaint,
            supervisor_result.get(
                "complaint_category", "OTHER"
            ),
            supervisor_result.get(
                "priority", "MEDIUM"
            ),
            analysis_result.get(
                "problem_summary", "Not analyzed"
            ),
            resolution_result.get(
                "resolution_recommendation",
                "Pending review"
            ),
            ticket_status,
            int(authorization_required),
            resolution_result.get(
                "escalation_reason", "None"
            )
        ))

        connection.commit()

    finally:

        connection.close()

    return get_ticket(ticket_id)


def get_ticket(ticket_id):

    init_db()

    connection = get_connection()

    try:

        ticket = connection.execute("""
            SELECT *
            FROM tickets
            WHERE ticket_id = %s
        """, (ticket_id,)).fetchone()

        return dict(ticket) if ticket else None

    finally:

        connection.close()


def get_all_tickets(status=None):

    init_db()

    connection = get_connection()

    try:

        if status:

            rows = connection.execute("""
                SELECT *
                FROM tickets
                WHERE ticket_status = %s
                ORDER BY created_at DESC, id DESC
            """, (status,)).fetchall()

        else:

            rows = connection.execute("""
                SELECT *
                FROM tickets
                ORDER BY created_at DESC, id DESC
            """).fetchall()

        return [dict(row) for row in rows]

    finally:

        connection.close()


def update_ticket_status(ticket_id, new_status):

    init_db()

    allowed_transitions = {
        "OPEN": {
            "IN_PROGRESS",
            "ESCALATED"
        },
        "IN_PROGRESS": {
            "RESOLVED",
            "ESCALATED"
        },
        "APPROVED": {
            "IN_PROGRESS",
            "ESCALATED"
        },
        "REJECTED": {
            "ESCALATED"
        },
        "RESOLVED": {
            "CLOSED"
        }
    }

    connection = get_connection()

    try:

        # PostgreSQL: transaksi mulai otomatis di statement pertama.
        # FOR UPDATE mengunci baris sampai commit/rollback, setara dengan
        # BEGIN IMMEDIATE milik SQLite.
        ticket = connection.execute("""
            SELECT ticket_status,
                   human_authorization_required
            FROM tickets
            WHERE ticket_id = %s
            FOR UPDATE
        """, (ticket_id,)).fetchone()

        if not ticket:
            raise ValueError("Ticket not found.")

        current_status = ticket["ticket_status"]

        if current_status == "PENDING_APPROVAL":

            raise PermissionError(
                "Use the approval tool to review "
                "a pending ticket."
            )

        allowed = allowed_transitions.get(
            current_status, set()
        )

        if new_status not in allowed:

            raise ValueError(
                f"Invalid status transition: "
                f"{current_status} -> {new_status}"
            )

        if ticket["human_authorization_required"]:

            approval = connection.execute("""
                SELECT decision
                FROM approval_history
                WHERE ticket_id = %s
                ORDER BY id DESC
                LIMIT 1
            """, (ticket_id,)).fetchone()

            if new_status in (
                "IN_PROGRESS",
                "RESOLVED",
                "CLOSED"
            ):

                if (
                    not approval
                    or approval["decision"] != "APPROVED"
                ):

                    raise PermissionError(
                        "Human approval is required."
                    )

        # RESOLVED berarti sudah dikerjakan, bukan sekadar tombol ditekan.
        if new_status == "RESOLVED":

            executed = connection.execute("""
                SELECT 1 AS ada
                FROM business_actions
                WHERE ticket_id = %s
                  AND action_status = 'EXECUTED'
                LIMIT 1
            """, (ticket_id,)).fetchone()

            if not executed:

                raise PermissionError(
                    "Tiket hanya boleh RESOLVED setelah ada tindakan bisnis "
                    "berstatus EXECUTED."
                )

        connection.execute("""
            UPDATE tickets
            SET ticket_status = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = %s
        """, (new_status, ticket_id))

        connection.commit()

        return True

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()
