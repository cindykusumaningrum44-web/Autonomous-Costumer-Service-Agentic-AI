
import json

from agents.response_agent import response_agent


def main():

    print("=" * 60)
    print("AURA - CUSTOMER RESPONSE AGENT TEST")
    print("=" * 60)

    final_result = {
        "complaint": (
            "Saya menerima makanan yang sudah basi."
        ),

        "category": "OTHER",

        "priority": "HIGH",

        "risk_type": "FOOD_SAFETY",

        "problem_summary": (
            "Customer received spoiled food."
        ),

        "modality": "TEXT_IMAGE",

        "evidence_alignment": "MATCH",

        "resolution": (
            "Advise the customer not to consume "
            "the food and request purchase information."
        ),

        "safety_advice": (
            "Do not consume the suspected spoiled food."
        ),

        "required_information": [
            "Order ID",
            "Purchase date",
            "Product name"
        ],

        "human_authorization_required": True,

        "ticket_id": "AURA-TEST123456",

        "ticket_status": "PENDING_APPROVAL",

        "message": "Ticket created successfully."
    }

    print("\nGenerating customer response...")

    result = response_agent(final_result)

    print("\n" + "=" * 60)
    print("CUSTOMER RESPONSE RESULT")
    print("=" * 60)

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )

    assert result["response_status"] == "SUCCESS"

    assert result["ticket_id"] == (
        final_result["ticket_id"]
    )

    assert result["ticket_status"] == (
        final_result["ticket_status"]
    )

    print("\n" + "=" * 60)
    print("FINAL CUSTOMER RESPONSE")
    print("=" * 60)

    print(result["customer_response"])

    print("\nCUSTOMER RESPONSE AGENT TEST SUCCESSFUL!")


if __name__ == "__main__":
    main()
