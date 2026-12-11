
from database.ticket_database import init_db
from tools.ticket_tool import create_ticket, get_ticket


print("=" * 60)
print("AURA - TICKET MANAGEMENT TEST")
print("=" * 60)


try:
    print("\n[1] Initializing ticket database...")

    init_db()

    print("Database initialized successfully.")


    print("\n[2] Creating customer complaint ticket...")

    ticket = create_ticket(
        complaint=(
            "My product arrived with a broken screen. "
            "I would like a replacement."
        ),

        supervisor_result={
            "complaint_category": "ORDER",
            "priority": "MEDIUM"
        },

        analysis_result={
            "problem_summary": "Product arrived with a broken screen."
        },

        resolution_result={
            "resolution_recommendation": (
                "Review the damage evidence and verify the order."
            ),
            "human_authorization_required": False,
            "escalation_reason": "None"
        }
    )

    print("\nTICKET CREATED:")
    for key, value in ticket.items():
        print(f"{key}: {value}")


    print("\n[3] Retrieving ticket...")

    retrieved_ticket = get_ticket(ticket["ticket_id"])

    if retrieved_ticket:
        print("Ticket retrieved successfully.")
        print("Ticket ID:", retrieved_ticket["ticket_id"])
    else:
        raise ValueError("Ticket could not be retrieved.")


    print("\nTICKET MANAGEMENT TEST SUCCESSFUL!")


except Exception as error:
    print("\nTICKET MANAGEMENT TEST FAILED!")
    print(type(error).__name__, error)
