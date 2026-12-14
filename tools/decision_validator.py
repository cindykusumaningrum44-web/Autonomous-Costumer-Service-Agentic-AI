
import json


PRIORITY_LEVELS = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
    "CRITICAL": 4
}


FOOD_SAFETY_KEYWORDS = [
    "makanan basi",
    "nasi basi",
    "nasi yang sudah basi",
    "makanan busuk",
    "buah busuk",
    "makanan berjamur",
    "keracunan makanan",
    "spoiled food",
    "spoiled rice",
    "stale rice",
    "rotten food",
    "rotten fruit",
    "moldy food",
    "contaminated food",
    "food poisoning"
]


HIGH_RISK_KEYWORDS = [
    "battery swelling",
    "swollen battery",
    "baterai menggembung",
    "electrical hazard",
    "korsleting",
    "mengeluarkan asap",
    "overheating"
]


CRITICAL_KEYWORDS = [
    "severe injury",
    "serious injury",
    "difficulty breathing",
    "tidak sadarkan diri",
    "sesak napas",
    "luka parah",
    "kebakaran",
    "on fire"
]


RESTRICTED_ACTIONS = [
    "refund",
    "replacement",
    "financial adjustment",
    "account deletion",
    "pengembalian dana",
    "pengembalian uang",
    "penggantian barang",
    "penggantian produk",
    "hapus akun"
]


def validate_decision(
    complaint,
    supervisor_result,
    analysis_result,
    fusion_result,
    resolution_result
):

    supervisor = dict(supervisor_result or {})
    resolution = dict(resolution_result or {})
    fusion = fusion_result or {}

    notes = []

    complaint_context = (
        complaint + " " +
        json.dumps(
            analysis_result or {},
            ensure_ascii=False
        )
    ).lower()

    original_priority = str(
        supervisor.get("priority", "MEDIUM")
    ).upper()

    if original_priority not in PRIORITY_LEVELS:
        original_priority = "MEDIUM"

    corrected_priority = original_priority

    risk_type = "GENERAL_COMPLAINT"

    authorization_value = resolution.get(
        "human_authorization_required"
    )

    # Only an explicit False permits no authorization.
    human_review = authorization_value is not False

    safety_advice = None

    # FOOD SAFETY CHECK
    if any(
        keyword in complaint_context
        for keyword in FOOD_SAFETY_KEYWORDS
    ):

        risk_type = "FOOD_SAFETY"

        if PRIORITY_LEVELS[corrected_priority] < 3:
            corrected_priority = "HIGH"

        human_review = True

        safety_advice = (
            "Do not consume the suspected spoiled food."
        )

        notes.append(
            "Potential food safety risk detected."
        )

    # HIGH RISK CHECK
    if any(
        keyword in complaint_context
        for keyword in HIGH_RISK_KEYWORDS
    ):

        risk_type = "PRODUCT_SAFETY"

        if PRIORITY_LEVELS[corrected_priority] < 3:
            corrected_priority = "HIGH"

        human_review = True

        safety_advice = (
            "Stop using the potentially unsafe product "
            "if it is safe to do so."
        )

        notes.append(
            "Potential product safety hazard detected."
        )

    # CRITICAL RISK CHECK
    if any(
        keyword in complaint_context
        for keyword in CRITICAL_KEYWORDS
    ):

        risk_type = "CRITICAL_SAFETY_RISK"
        corrected_priority = "CRITICAL"
        human_review = True

        safety_advice = (
            "Seek immediate assistance from appropriate "
            "local emergency services if there is "
            "immediate danger."
        )

        notes.append(
            "Potential critical safety risk detected."
        )

    # MULTIMODAL CONSISTENCY CHECK
    if fusion.get("human_review_required") is True:

        human_review = True

        notes.append(
            "Visual evidence requires human review."
        )

    # RESTRICTED ACTION CHECK
    recommendation = str(
        resolution.get(
            "resolution_recommendation", ""
        ) or ""
    )

    action_context = (
        complaint_context + " " + recommendation.lower()
    )

    if any(
        action in action_context
        for action in RESTRICTED_ACTIONS
    ):

        human_review = True

        notes.append(
            "Potential restricted business action detected."
        )

    # HIGH AND CRITICAL REQUIRE HUMAN REVIEW
    if corrected_priority in ("HIGH", "CRITICAL"):
        human_review = True

    # UPDATE SUPERVISOR RESULT
    supervisor["priority"] = corrected_priority
    supervisor["risk_type"] = risk_type

    # UPDATE RESOLUTION RESULT
    resolution["human_authorization_required"] = (
        human_review
    )

    if safety_advice:

        if safety_advice.lower() not in recommendation.lower():

            resolution["resolution_recommendation"] = (
                safety_advice + " " + recommendation
            ).strip()

    if human_review:

        previous_reason = str(
            resolution.get("escalation_reason") or ""
        ).strip()

        reasons = []

        if previous_reason.lower() not in ("", "none"):
            reasons.append(previous_reason)

        reasons.extend(notes)

        if not reasons:
            reasons.append(
                "Human authorization is required."
            )

        resolution["escalation_reason"] = "; ".join(
            dict.fromkeys(reasons)
        )

    return {
        "validation_status": "COMPLETED",
        "original_priority": original_priority,
        "validated_priority": corrected_priority,
        "risk_type": risk_type,
        "human_review_required": human_review,
        "safety_advice": safety_advice,
        "validation_notes": notes,
        "supervisor_result": supervisor,
        "resolution_result": resolution
    }