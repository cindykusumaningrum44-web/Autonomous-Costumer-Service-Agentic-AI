"""Test siklus tiket: rekomendasi -> disetujui -> dikerjakan -> selesai.

Yang dijaga di sini adalah kejujuran sistem:
- menyetujui tiket BUKAN berarti tindakan sudah terjadi,
- tiket tidak boleh "selesai" kalau tindakannya belum dikerjakan,
- tindakan tidak boleh dikerjakan sebelum manusia menyetujui.
"""

import uuid

import psycopg
import pytest
from psycopg import sql

from database import ticket_database as db
from tools import approval_tool, business_action_tool, ticket_tool


@pytest.fixture()
def db_sementara(monkeypatch):
    """Tiap test dapat schema Postgres sendiri — tabel asli tidak disentuh."""

    schema = "test_" + uuid.uuid4().hex[:8]

    connection = psycopg.connect(db.get_database_url())
    connection.execute(
        sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema))
    )
    connection.commit()
    connection.close()

    monkeypatch.setenv("AURA_DB_SCHEMA", schema)
    db.reset_initialization_cache()
    db.init_db()

    yield schema

    db.reset_initialization_cache()

    connection = psycopg.connect(db.get_database_url())
    connection.execute(
        sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
    )
    connection.commit()
    connection.close()


def buat_tiket():
    return ticket_tool.create_ticket(
        complaint="Produk rusak saat diterima",
        supervisor_result={
            "complaint_category": "PRODUCT_QUALITY",
            "priority": "HIGH",
        },
        analysis_result={"problem_summary": "Barang rusak"},
        resolution_result={
            "resolution_recommendation": "Kirim pengganti",
            "human_authorization_required": True,
        },
    )


def test_approval_tidak_mengaku_tindakan_sudah_jalan(db_sementara):
    tiket = buat_tiket()

    hasil = approval_tool.review_ticket(
        tiket["ticket_id"],
        decision="APPROVED",
        reviewed_by="tester",
        review_notes="Sesuai kebijakan",
    )

    assert hasil["business_action_executed"] is False
    assert hasil["business_action"]["action_status"] == "PENDING"
    assert hasil["business_action"]["action_detail"] == "Kirim pengganti"
    assert hasil["ticket"]["ticket_status"] == "APPROVED"


def test_penolakan_tidak_membuat_tindakan(db_sementara):
    tiket = buat_tiket()

    hasil = approval_tool.review_ticket(
        tiket["ticket_id"],
        decision="REJECTED",
        reviewed_by="tester",
        review_notes="Tidak memenuhi syarat",
    )

    assert hasil["business_action"] is None
    assert business_action_tool.get_business_actions(tiket["ticket_id"]) == []


def test_resolved_ditolak_sebelum_tindakan_dikerjakan(db_sementara):
    tiket = buat_tiket()

    approval_tool.review_ticket(
        tiket["ticket_id"],
        decision="APPROVED",
        reviewed_by="tester",
        review_notes="Boleh lanjut",
    )

    ticket_tool.update_ticket_status(tiket["ticket_id"], "IN_PROGRESS")

    with pytest.raises(PermissionError):
        ticket_tool.update_ticket_status(tiket["ticket_id"], "RESOLVED")


def test_satu_lintasan_lengkap_sampai_resolved(db_sementara):
    tiket = buat_tiket()
    ticket_id = tiket["ticket_id"]

    review = approval_tool.review_ticket(
        ticket_id,
        decision="APPROVED",
        reviewed_by="tester",
        review_notes="Boleh lanjut",
    )

    selesai = business_action_tool.execute_business_action(
        ticket_id=ticket_id,
        action_id=review["business_action"]["id"],
        executed_by="operator-gudang",
        execution_note="Pengganti dikirim, resi JNE-001",
    )

    assert selesai["action_status"] == "EXECUTED"
    assert selesai["executed_by"] == "operator-gudang"
    assert selesai["executed_at"] is not None

    assert ticket_tool.get_ticket(ticket_id)["ticket_status"] == "RESOLVED"
    assert business_action_tool.has_executed_action(ticket_id) is True

    # RESOLVED masih boleh ditutup.
    assert ticket_tool.update_ticket_status(ticket_id, "CLOSED") is True


def test_tindakan_tidak_bisa_dieksekusi_sebelum_disetujui(db_sementara):
    tiket = buat_tiket()
    ticket_id = tiket["ticket_id"]

    aksi = business_action_tool.record_business_action(
        ticket_id=ticket_id,
        action_type="RECOMMENDED_ACTION",
        action_detail="Kirim pengganti",
        created_by="tester",
    )

    with pytest.raises(PermissionError):
        business_action_tool.execute_business_action(
            ticket_id=ticket_id,
            action_id=aksi["id"],
            executed_by="operator",
        )

    assert ticket_tool.get_ticket(ticket_id)["ticket_status"] == (
        "PENDING_APPROVAL"
    )


def test_tindakan_gagal_tidak_menyelesaikan_tiket(db_sementara):
    tiket = buat_tiket()

    review = approval_tool.review_ticket(
        tiket["ticket_id"],
        decision="APPROVED",
        reviewed_by="tester",
        review_notes="Boleh lanjut",
    )

    gagal = business_action_tool.mark_business_action_failed(
        ticket_id=tiket["ticket_id"],
        action_id=review["business_action"]["id"],
        executed_by="operator-gudang",
        execution_note="Stok pengganti habis",
    )

    assert gagal["action_status"] == "FAILED"
    assert ticket_tool.get_ticket(tiket["ticket_id"])["ticket_status"] == (
        "APPROVED"
    )

    # Yang sudah FAILED tidak boleh berubah jadi EXECUTED.
    with pytest.raises(ValueError):
        business_action_tool.execute_business_action(
            ticket_id=tiket["ticket_id"],
            action_id=review["business_action"]["id"],
            executed_by="operator-gudang",
        )
