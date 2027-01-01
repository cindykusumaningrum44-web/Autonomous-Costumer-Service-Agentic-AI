"""Nilai pengganti yang aman saat output agen tidak lengkap.

Dulu, satu field yang hilang dari output model membuat ValueError dilempar dan
seluruh workflow AURA gagal. Sekarang field yang hilang diisi nilai
konservatif: AURA meminta peninjauan manusia daripada menebak.

Modul ini sengaja tidak meng-import apa pun (tanpa LLM, tanpa embedding)
supaya bisa dites dengan cepat.
"""

# Nilai pengganti per field. Semua bermuara pada "butuh manusia".
_DEFAULTS = {
    "applicable_policy": [],
    "policy_evidence": [],
    "resolution_recommendation": (
        "Perlu peninjauan manual: rekomendasi otomatis tidak tersedia."
    ),
    "recommendation_reason": "Output agen kebijakan tidak lengkap.",
    "required_information": [],
    "human_authorization_required": True,
    "escalation_reason": (
        "Output agen kebijakan tidak lengkap; perlu peninjauan manusia."
    ),
    "decision_confidence": "LOW"
}

_FIELDS_DAFTAR = ("applicable_policy", "policy_evidence", "required_information")

_FIELDS_TEKS = ("resolution_recommendation", "recommendation_reason")

_KONFIDENSI_SAH = ("LOW", "MEDIUM", "HIGH")


def hasil_konservatif():
    """Jawaban paling aman: apa pun yang gagal dipahami minta manusia dulu."""

    hasil = {}

    for field, nilai in _DEFAULTS.items():

        hasil[field] = list(nilai) if isinstance(nilai, list) else nilai

    hasil["fallback_used"] = True

    return hasil


def lengkapi_hasil(result):
    """Isi field yang hilang atau bertipe salah dengan nilai konservatif."""

    if not isinstance(result, dict):

        return hasil_konservatif()

    dipenuhi = []

    for field in _FIELDS_DAFTAR:

        if not isinstance(result.get(field), list):

            result[field] = list(_DEFAULTS[field])
            dipenuhi.append(field)

    for field in _FIELDS_TEKS:

        nilai = result.get(field)

        if not isinstance(nilai, str) or not nilai.strip():

            result[field] = _DEFAULTS[field]
            dipenuhi.append(field)

    # String "true" bukan boolean: jatuh ke nilai aman (minta manusia).
    if not isinstance(result.get("human_authorization_required"), bool):

        result["human_authorization_required"] = True
        dipenuhi.append("human_authorization_required")

    if not isinstance(result.get("escalation_reason"), str):

        result["escalation_reason"] = _DEFAULTS["escalation_reason"]
        dipenuhi.append("escalation_reason")

    if result.get("decision_confidence") not in _KONFIDENSI_SAH:

        result["decision_confidence"] = "LOW"
        dipenuhi.append("decision_confidence")

    result["fallback_used"] = bool(dipenuhi)

    if dipenuhi:

        print(
            "[POLICY] Field tidak lengkap, diisi nilai konservatif: "
            + ", ".join(dipenuhi),
            flush=True
        )

    return result
