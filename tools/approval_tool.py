
from database.ticket_database import (
    get_connection,
    init_db
)

from tools.ticket_tool import (
    get_ticket,
    get_all_tickets
)


def get_pending_approvals():

    return get_all_tickets(
        status="PENDING_APPROVAL"
    )


def review_ticket(
    ticket_id,
    decision,
    reviewed_by,
    review_notes=""
):

    init_db()

    decision = decision.strip().upper()
    reviewed_by = reviewed_by.strip()
    review_notes = review_notes.strip()

    if decision not in ("APPROVED", "REJECTED"):

        raise ValueError(
            "Decision must be APPROVED or REJECTED."
        )

    if not reviewed_by:

        raise ValueError(
            "Reviewer name is required."
        )

    if not review_notes:

        raise ValueError(
            "Review notes are required."
        )

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        ticket = connection.execute("""
            SELECT *
            FROM tickets
            WHERE ticket_id = ?
        """, (ticket_id,)).fetchone()

        if not ticket:

            raise ValueError("Ticket not found.")

        if ticket["ticket_status"] != "PENDING_APPROVAL":

            raise ValueError(
                "Only pending tickets can be reviewed."
            )

        connection.execute("""
            UPDATE tickets
            SET ticket_status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = ?
        """, (
            decision,
            ticket_id
        ))

        connection.execute("""
            INSERT INTO approval_history (
                ticket_id,
                decision,
                reviewed_by,
                review_notes
            )
            VALUES (?, ?, ?, ?)
        """, (
            ticket_id,
            decision,
            reviewed_by,
            review_notes
        ))

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()

    return {
        "approval_status": "SUCCESS",
        "ticket": get_ticket(ticket_id),
        "decision": decision,
        "reviewed_by": reviewed_by,
        "review_notes": review_notes,
        "business_action_executed": False
    }


def get_approval_history(ticket_id):

    init_db()

    connection = get_connection()

    try:

        rows = connection.execute("""
            SELECT *
            FROM approval_history
            WHERE ticket_id = ?
            ORDER BY id DESC
        """, (ticket_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:

        connection.close()
