
from tools.decision_validator import validate_decision
from orchestration.multimodal_fusion import fuse_multimodal_data


print("=" * 60)
print("AURA - DECISION VALIDATOR TEST")
print("=" * 60)


test_cases = [
    {
        "complaint": "Saya menerima makanan basi.",
        "expected_priority": "HIGH",
        "expected_review": True
    },
    {
        "complaint": "Baju yang saya beli robek.",
        "expected_priority": "MEDIUM",
        "expected_review": False
    },
    {
        "complaint": "Baterai menggembung.",
        "expected_priority": "HIGH",
        "expected_review": True
    },
    {
        "complaint": "Produk menyebabkan kebakaran.",
        "expected_priority": "CRITICAL",
        "expected_review": True
    },
    {
        "complaint": "Saya ingin refund.",
        "expected_priority": "MEDIUM",
        "expected_review": True
    }
]


passed = 0

for index, case in enumerate(test_cases, start=1):

    fusion = fuse_multimodal_data(
        {"analysis_confidence": "HIGH"}
    )

    result = validate_decision(
        complaint=case["complaint"],

        supervisor_result={
            "priority": "MEDIUM"
        },

        analysis_result={
            "problem_summary": case["complaint"]
        },

        fusion_result=fusion,

        resolution_result={
            "resolution_recommendation": (
                "Investigate the complaint."
            ),
            "human_authorization_required": False
        }
    )

    success = (
        result["validated_priority"]
        == case["expected_priority"]
        and result["human_review_required"]
        == case["expected_review"]
    )

    if success:
        passed += 1

    print(f"\nTest {index}: {case['complaint']}")
    print("Priority:", result["validated_priority"])
    print("Risk:", result["risk_type"])
    print(
        "Human review:",
        result["human_review_required"]
    )
    print("Result:", "PASSED" if success else "FAILED")


print("\n" + "=" * 60)
print(f"Passed: {passed}/{len(test_cases)}")

assert passed == len(test_cases), (
    "Some decision validation tests failed."
)

# Conflicting visual evidence test

fusion = fuse_multimodal_data(
    {"analysis_confidence": "HIGH"},
    {
        "issue_match": "NO_MATCH",
        "image_quality": "GOOD",
        "inspection_confidence": "HIGH"
    }
)

assert fusion["human_review_required"] is True
assert fusion["fusion_confidence"] == "LOW"

print("Visual evidence conflict test: PASSED")

print("DECISION VALIDATOR TEST SUCCESSFUL!")
print("=" * 60)
