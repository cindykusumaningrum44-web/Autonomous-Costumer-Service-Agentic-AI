"""Test nilai pengganti saat output agen tidak lengkap.

Dulu: field yang hilang dari output model melempar ValueError dan SELURUH
workflow gagal. Sekarang: field diisi nilai konservatif, dan tiket otomatis
minta peninjauan manusia.

Modul yang dites sengaja yang ringan (tanpa LLM/embedding), supaya CI cepat.
"""

from tools.result_fallback import hasil_konservatif, lengkapi_hasil


def test_output_kosong_jadi_konservatif():

    hasil = lengkapi_hasil({})

    assert hasil["fallback_used"] is True
    assert hasil["human_authorization_required"] is True
    assert isinstance(hasil["applicable_policy"], list)
    assert isinstance(hasil["policy_evidence"], list)
    assert isinstance(hasil["required_information"], list)
    assert hasil["decision_confidence"] == "LOW"


def test_tipe_salah_diperbaiki():

    hasil = lengkapi_hasil({
        "applicable_policy": "seharusnya list",
        "human_authorization_required": "true",
        "decision_confidence": "PASTI"
    })

    assert hasil["applicable_policy"] == []
    # String "true" BUKAN boolean, jadi jatuh ke nilai aman: butuh manusia.
    assert hasil["human_authorization_required"] is True
    assert hasil["decision_confidence"] == "LOW"
    assert hasil["fallback_used"] is True


def test_output_lengkap_tidak_kena_fallback():

    lengkap = {
        "applicable_policy": ["Kebijakan retur"],
        "policy_evidence": ["Pasal 1"],
        "resolution_recommendation": "Kirim pengganti",
        "recommendation_reason": "Barang rusak",
        "required_information": ["foto"],
        "human_authorization_required": True,
        "escalation_reason": "None",
        "decision_confidence": "HIGH"
    }

    hasil = lengkapi_hasil(lengkap)

    assert hasil["fallback_used"] is False
    assert hasil["resolution_recommendation"] == "Kirim pengganti"
    assert hasil["decision_confidence"] == "HIGH"


def test_hasil_konservatif_selalu_minta_manusia():

    hasil = hasil_konservatif()

    assert hasil["human_authorization_required"] is True
    assert hasil["fallback_used"] is True


def test_bukan_dict_dikembalikan_konservatif():

    hasil = lengkapi_hasil(["bukan", "dict"])

    assert hasil["human_authorization_required"] is True
