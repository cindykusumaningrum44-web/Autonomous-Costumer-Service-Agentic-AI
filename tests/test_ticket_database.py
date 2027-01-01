import importlib

import pytest

from database import ticket_database as db
from tools import ticket_tool


@pytest.fixture()
def db_sementara(tmp_path, monkeypatch):
    """Tiap test dapat file SQLite baru — database asli proyek tidak disentuh."""
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "test.db")
    db.reset_initialization_cache()
    db.init_db()
    yield
    db.reset_initialization_cache()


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
            "SELECT complaint FROM tickets WHERE ticket_id = ?",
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
        ticket_tool.update_ticket_status(tiket["ticket_id"], "IN_PROGRESS")


def test_env_var_mengubah_lokasi_database(tmp_path, monkeypatch):
    monkeypatch.setenv("AURA_DATABASE_PATH", str(tmp_path / "custom.db"))
    importlib.reload(db)

    try:
        assert db.DATABASE_PATH == (tmp_path / "custom.db").resolve()
    finally:
        monkeypatch.delenv("AURA_DATABASE_PATH")
        importlib.reload(db)
        db.reset_initialization_cache()
