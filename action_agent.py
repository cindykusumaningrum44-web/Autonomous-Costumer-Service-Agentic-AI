
from tools.ticket_tool import create_ticket, get_ticket


def action_agent(
    complaint,
    supervisor_result=None,
    analysis_result=None,
    resolution_result=None,
    visual_inspection_result=None
):
    """
    Action Agent AURA.

    Bertugas membuat tiket keluhan berdasarkan hasil
    analisis Agent sebelumnya.
    """

    supervisor_result = supervisor_result or {}
    analysis_result = analysis_result or {}
    resolution_result = resolution_result or {}
    visual_inspection_result = visual_inspection_result or {}

    if not complaint or not complaint.strip():
        raise ValueError("Customer complaint cannot be empty.")

    # Membuat tiket menggunakan Ticket Tool
    ticket = create_ticket(
        complaint=complaint,
        supervisor_result=supervisor_result,
        analysis_result=analysis_result,
        resolution_result=resolution_result
    )

    if not ticket:
        raise RuntimeError("Failed to create customer ticket.")

    # Memastikan tiket berhasil tersimpan
    verified_ticket = get_ticket(ticket["ticket_id"])

    if not verified_ticket:
        raise RuntimeError("Ticket verification failed.")

    return {
        "action_status": "SUCCESS",
        "action_type": "CREATE_TICKET",
        "ticket_id": verified_ticket["ticket_id"],
        "ticket_status": verified_ticket["ticket_status"],
        "human_authorization_required": bool(
            verified_ticket["human_authorization_required"]
        ),
        "visual_evidence_received": bool(visual_inspection_result),
        "message": "Customer complaint ticket created successfully."
    }
