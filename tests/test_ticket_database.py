import uuid

import psycopg
import pytest
from psycopg import sql

from database import ticket_database as db
from tools import approval_tool, ticket_tool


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


def test_tiket_tersimpan_dan_terbaca_koneksi_baru(db_sementara):

    hasil = ticket_tool.create_ticket(
        complaint="Paket saya belum sampai",
        supervisor_result={
            "complaint_category": "DELIVERY",
            "priority": "HIGH",
        },
        analysis_result={"problem_summary": "Paket terlambat"},
        resolution_result={
            "resolution_recommendation": "Cek resi pengiriman",
            "human_authorization_required": True,
        },
    )

    assert hasil["ticket_status"] == "PENDING_APPROVAL"

    connection = db.get_connection()

    try:

        row = connection.execute(
            "SELECT complaint FROM tickets WHERE ticket_id = %s",
            (hasil["ticket_id"],),
        ).fetchone()

    finally:

        connection.close()

    assert row is not None
    assert row["complaint"] == "Paket saya belum sampai"


def test_transisi_status_butuh_approval(db_sementara):

    tiket = ticket_tool.create_ticket(
        complaint="Produk rusak",
        resolution_result={"human_authorization_required": True},
    )

    with pytest.raises(PermissionError):

        ticket_tool.update_ticket_status(
            tiket["ticket_id"], "IN_PROGRESS"
        )


def test_approval_membuka_jalan_ke_in_progress(db_sementara):

    tiket = ticket_tool.create_ticket(
        complaint="Refund tidak masuk",
        resolution_result={"human_authorization_required": True},
    )

    approval_tool.review_ticket(
        tiket["ticket_id"],
        decision="APPROVED",
        reviewed_by="tester",
        review_notes="Sesuai kebijakan",
    )

    assert ticket_tool.update_ticket_status(
        tiket["ticket_id"], "IN_PROGRESS"
    ) is True

    riwayat = approval_tool.get_approval_history(tiket["ticket_id"])

    assert len(riwayat) == 1
    assert riwayat[0]["decision"] == "APPROVED"
