
from agents.action_agent import action_agent


print("=" * 60)
print("AURA - ACTION AGENT TEST")
print("=" * 60)


complaint = """
I received my order yesterday, but the product arrived
with a broken screen. I would like a replacement.
"""


supervisor_result = {
    "complaint_category": "ORDER",
    "priority": "MEDIUM"
}


analysis_result = {
    "problem_summary": "Product arrived with a broken screen.",
    "product_or_service": "Electronic product",
    "issue_type": "Damaged product",
    "customer_request": "Replacement"
}


resolution_result = {
    "applicable_policy": ["Damaged Product Policy"],
    "resolution_recommendation": (
        "Review the damage evidence and verify the order."
    ),
    "human_authorization_required": False,
    "escalation_reason": "None"
}


try:
    print("\n[1] Running Action Agent...")

    result = action_agent(
        complaint=complaint,
        supervisor_result=supervisor_result,
        analysis_result=analysis_result,
        resolution_result=resolution_result
    )

    print("\nACTION AGENT RESULT:")

    for key, value in result.items():
        print(f"{key}: {value}")

    print("\nACTION AGENT TEST SUCCESSFUL!")

except Exception as error:
    print("\nACTION AGENT TEST FAILED!")
    print(type(error).__name__, error)

