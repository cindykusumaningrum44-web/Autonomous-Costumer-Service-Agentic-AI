
from tools.ticket_tool import (
    create_ticket,
    update_ticket_status
)

from tools.approval_tool import (
    get_pending_approvals,
    review_ticket,
    get_approval_history
)


def create_test_ticket():

    return create_ticket(
        complaint="[TEST] Customer received spoiled food.",

        supervisor_result={
            "complaint_category": "OTHER",
            "priority": "HIGH"
        },

        analysis_result={
            "problem_summary": "Spoiled food complaint."
        },

        resolution_result={
            "resolution_recommendation": (
                "Review the complaint before issuing a refund."
            ),
            "human_authorization_required": True,
            "escalation_reason": "Food safety risk."
        }
    )


def main():

    print("=" * 60)
    print("AURA - HUMAN IN THE LOOP TEST")
    print("=" * 60)

    # TEST 1: Create pending ticket

    print("\n[TEST 1] Creating pending ticket...")

    ticket = create_test_ticket()
    ticket_id = ticket["ticket_id"]

    assert ticket["ticket_status"] == "PENDING_APPROVAL"

    print("Ticket ID:", ticket_id)
    print("Status:", ticket["ticket_status"])
    print("PASSED")

    # TEST 2: Prevent unauthorized status update

    print("\n[TEST 2] Checking approval protection...")

    try:

        update_ticket_status(
            ticket_id,
            "RESOLVED"
        )

    except PermissionError:

        print("Unauthorized action blocked.")
        print("PASSED")

    else:

        raise AssertionError(
            "Unauthorized status update was allowed."
        )

    # TEST 3: Approve ticket

    print("\n[TEST 3] Approving ticket...")

    result = review_ticket(
        ticket_id=ticket_id,
        decision="APPROVED",
        reviewed_by="Test Admin",
        review_notes="Test complaint reviewed."
    )

    assert result["ticket"]["ticket_status"] == "APPROVED"
    assert result["business_action_executed"] is False

    print("Decision:", result["decision"])
    print("Reviewed by:", result["reviewed_by"])
    print("PASSED")

    # TEST 4: Approval history

    print("\n[TEST 4] Checking approval history...")

    history = get_approval_history(ticket_id)

    assert len(history) == 1

    print("History records:", len(history))
    print("PASSED")

    # TEST 5: Prevent duplicate approval

    print("\n[TEST 5] Checking duplicate approval...")

    try:

        review_ticket(
            ticket_id=ticket_id,
            decision="APPROVED",
            reviewed_by="Test Admin",
            review_notes="Duplicate approval test."
        )

    except ValueError:

        print("Duplicate approval blocked.")
        print("PASSED")

    else:

        raise AssertionError(
            "Duplicate approval was allowed."
        )

    # TEST 6: Reject ticket

    print("\n[TEST 6] Rejecting another ticket...")

    second_ticket = create_test_ticket()

    rejected = review_ticket(
        ticket_id=second_ticket["ticket_id"],
        decision="REJECTED",
        reviewed_by="Test Admin",
        review_notes="Insufficient purchase information."
    )

    assert rejected["ticket"]["ticket_status"] == "REJECTED"

    print("Decision:", rejected["decision"])
    print("PASSED")

    pending = get_pending_approvals()

    print("\nRemaining pending tickets:", len(pending))

    print("\n" + "=" * 60)
    print("Passed: 6/6")
    print("HUMAN IN THE LOOP TEST SUCCESSFUL!")
    print("=" * 60)


if __name__ == "__main__":
    main()
