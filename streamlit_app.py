"""
AURA - Multimodal Customer Complaint Handling System.

Entry point Streamlit (dipakai untuk deployment):
    streamlit run streamlit_app.py

UI ini memanggil workflow LangGraph langsung di dalam proses Python,
jadi tidak butuh server FastAPI terpisah saat deploy ke Streamlit Cloud.
API di app/main.py tetap bisa dipakai terpisah untuk kebutuhan integrasi.
"""

import secrets
import tempfile
from pathlib import Path

import streamlit as st
from PIL import Image, UnidentifiedImageError

from config.settings import AURA_ADMIN_KEY, describe_config

MAX_IMAGE_MB = 5

ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png"}

# Status database diterjemahkan jadi kalimat yang bisa dimengerti operator.
STATUS_LABELS = {
    "PENDING_APPROVAL": "Menunggu review",
    "OPEN": "Terbuka (tanpa persetujuan)",
    "APPROVED": "Disetujui - belum dikerjakan",
    "REJECTED": "Ditolak",
    "IN_PROGRESS": "Sedang dikerjakan",
    "RESOLVED": "Selesai dikerjakan",
    "CLOSED": "Ditutup",
    "ESCALATED": "Dinaikkan ke atasan"
}


ACTION_STATUS_LABELS = {
    "PENDING": "Belum dikerjakan",
    "EXECUTED": "Sudah dikerjakan",
    "FAILED": "Gagal dikerjakan",
    "CANCELLED": "Dibatalkan"
}


def status_label(status):
    """Terjemahkan kode status jadi teks yang enak dibaca."""

    return STATUS_LABELS.get(status or "", status or "-")

st.set_page_config(
    page_title="AURA - Customer Complaint",
    page_icon=":material/support_agent:",
    layout="wide"
)


# ==========================================
# RESOURCE YANG DIMUAT SEKALI
# ==========================================

@st.cache_resource(show_spinner="Memuat AURA workflow...")
def load_workflow():
    """Import berat (LangGraph, embeddings, Chroma) cukup sekali per proses."""

    from orchestration.knowledge_base_bootstrap import ensure_knowledge_base

    # Saat deploy, database/chroma_db bisa belum ada di repo.
    ensure_knowledge_base()

    from agents.response_agent import response_agent
    from orchestration.graph import run_aura

    return run_aura, response_agent


@st.cache_resource(show_spinner="Memuat modul back office...")
def load_back_office():

    from tools.approval_tool import get_pending_approvals, review_ticket
    from tools.business_action_tool import (
        execute_business_action,
        get_business_actions,
        mark_business_action_failed,
    )
    from tools.ticket_tool import get_all_tickets, get_ticket

    return {
        "get_ticket": get_ticket,
        "get_all_tickets": get_all_tickets,
        "get_pending_approvals": get_pending_approvals,
        "review_ticket": review_ticket,
        "get_business_actions": get_business_actions,
        "execute_business_action": execute_business_action,
        "mark_business_action_failed": mark_business_action_failed
    }


# ==========================================
# HELPER
# ==========================================

def save_uploaded_image(uploaded):
    """Simpan gambar unggahan ke file sementara, kembalikan path-nya."""

    content = uploaded.getvalue()

    if len(content) > MAX_IMAGE_MB * 1024 * 1024:

        raise ValueError(f"Ukuran gambar maksimal {MAX_IMAGE_MB} MB.")

    folder = Path(tempfile.mkdtemp(prefix="aura_upload_"))

    raw_path = folder / "upload"

    raw_path.write_bytes(content)

    try:

        with Image.open(raw_path) as image:

            image_format = image.format

            image.verify()

    except (UnidentifiedImageError, OSError):

        raise ValueError("File gambar tidak valid.")

    if image_format not in ALLOWED_FORMATS:

        raise ValueError("Format gambar harus JPG atau PNG.")

    final_path = raw_path.with_suffix(ALLOWED_FORMATS[image_format])

    raw_path.rename(final_path)

    return final_path


def render_key_values(mapping):
    """Tampilkan pasangan label-nilai sebagai paragraf markdown."""

    st.markdown(
        "\n\n".join(
            f"**{label}:** {value}"
            for label, value in mapping.items()
        )
    )


def render_result(result):
    """Tampilkan hasil workflow dalam bentuk yang mudah dibaca."""

    final = result["final_response"]

    columns = st.columns(4)

    columns[0].metric("Tiket", final.get("ticket_id") or "-")

    columns[1].metric(
        "Status tiket",
        status_label(final.get("ticket_status"))
    )

    columns[2].metric("Kategori", final.get("category") or "-")

    columns[3].metric("Prioritas", final.get("priority") or "-")

    if final.get("human_authorization_required"):

        st.warning(
            "Kasus ini menunggu review manusia sebelum tindakan dijalankan.",
            icon=":material/gavel:"
        )

    if final.get("visual_inspection_error"):

        st.warning(
            "Gambar berhasil diunggah, tetapi analisisnya gagal. "
            "Keluhan tetap diproses memakai analisis teks saja. "
            f"Penyebab: {final['visual_inspection_error']}",
            icon=":material/image_not_supported:"
        )

    st.subheader("Respons untuk pelanggan")

    with st.container(border=True):

        st.markdown(
            result.get("customer_response")
            or "Respons pelanggan tidak tersedia."
        )

    with st.expander("Detail hasil analisis"):

        render_key_values(
            {
                "Ringkasan masalah": final.get("problem_summary") or "-",
                "Permintaan pelanggan": final.get("customer_request") or "-",
                "Modalitas": final.get("modality") or "-",
                "Gambar diperiksa": "ya" if final.get("image_inspected") else "tidak",
                "Kesesuaian bukti": final.get("evidence_alignment") or "-",
                "Keyakinan fusi": final.get("fusion_confidence") or "-",
                "Kebijakan terkait": ", ".join(final.get("applicable_policy") or []) or "-",
                "Rekomendasi penyelesaian": final.get("resolution") or "-",
                "Informasi yang diminta": ", ".join(final.get("required_information") or []) or "-",
                "Saran keamanan": final.get("safety_advice") or "-",
                "Alasan eskalasi": final.get("escalation_reason") or "-"
            }
        )


# ==========================================
# SIDEBAR
# ==========================================

config_status = describe_config()

with st.sidebar:

    st.subheader("Status konfigurasi")

    st.badge(
        "GROQ_API_KEY siap" if config_status["groq_api_key"] else "GROQ_API_KEY kosong",
        color="green" if config_status["groq_api_key"] else "red",
        icon=":material/key:"
    )

    st.badge(
        "AURA_ADMIN_KEY siap" if config_status["admin_key"] else "AURA_ADMIN_KEY kosong",
        color="green" if config_status["admin_key"] else "red",
        icon=":material/admin_panel_settings:"
    )

    st.caption(f"Model teks: `{config_status['groq_model']}`")

    st.caption(f"Model gambar: `{config_status['vision_model']}`")

    st.divider()

    st.caption(
        "Sumber konfigurasi: `st.secrets` (Streamlit Cloud) "
        "lalu `.env` (lokal)."
    )


# ==========================================
# HALAMAN
# ==========================================

st.title("AURA")

st.caption(
    "Autonomous Universal Response Agent - penanganan keluhan pelanggan "
    "multimodal (teks + gambar)."
)

tab_complaint, tab_review, tab_tickets = st.tabs(
    ["Kirim pengaduan", "Antrean review", "Semua tiket"]
)


# ---------- Tab 1: kirim pengaduan ----------

with tab_complaint:

    with st.form("complaint_form", clear_on_submit=False):

        complaint = st.text_area(
            "Isi keluhan",
            height=160,
            max_chars=5000,
            placeholder="Contoh: Paket saya tiba dalam kondisi penyok dan isinya pecah."
        )

        uploaded = st.file_uploader(
            "Foto pendukung (opsional)",
            type=["jpg", "jpeg", "png"],
            help=f"Maksimal {MAX_IMAGE_MB} MB, format JPG atau PNG."
        )

        submitted = st.form_submit_button(
            "Proses pengaduan",
            type="primary",
            icon=":material/send:"
        )

    if submitted:

        if not complaint.strip():

            st.error("Isi keluhan tidak boleh kosong.", icon=":material/error:")

        elif not config_status["groq_api_key"]:

            st.error(
                "GROQ_API_KEY belum diisi. Tambahkan lewat .env (lokal) "
                "atau secrets (Streamlit Cloud).",
                icon=":material/error:"
            )

        else:

            image_path = None

            try:

                if uploaded is not None:

                    image_path = str(save_uploaded_image(uploaded))

                run_aura, response_agent = load_workflow()

                with st.status("Memproses pengaduan...", expanded=True) as status:

                    st.write("Menjalankan workflow supervisor, analisis, kebijakan, validasi, aksi...")

                    result = run_aura(
                        complaint=complaint.strip(),
                        image_path=image_path
                    )

                    st.write("Menyusun respons pelanggan...")

                    try:

                        customer_response = response_agent(
                            result["final_response"]
                        )["customer_response"]

                        response_status = "SUCCESS"

                    except Exception:

                        customer_response = (
                            "Pengaduan Anda telah dicatat dengan nomor tiket "
                            f"{result['final_response']['ticket_id']}."
                        )

                        response_status = "FALLBACK"

                    status.update(
                        label="Pengaduan selesai diproses.",
                        state="complete"
                    )

                st.session_state["last_result"] = {
                    "final_response": result["final_response"],
                    "workflow_status": result["workflow_status"],
                    "customer_response": customer_response,
                    "response_status": response_status
                }

            except ValueError as error:

                st.error(str(error), icon=":material/error:")

            except Exception as error:

                st.error(
                    f"Pemrosesan gagal: {error}",
                    icon=":material/error:"
                )

    if st.session_state.get("last_result"):

        st.divider()

        render_result(st.session_state["last_result"])


# ---------- Tab 2: antrean review ----------

with tab_review:

    if not config_status["admin_key"]:

        st.info(
            "AURA_ADMIN_KEY belum diisi, jadi halaman review tidak aktif.",
            icon=":material/info:"
        )

    elif not st.session_state.get("admin_ok"):

        with st.form("admin_login"):

            key_input = st.text_input(
                "Kunci admin",
                type="password",
                help="Nilai AURA_ADMIN_KEY pada .env atau secrets."
            )

            login = st.form_submit_button(
                "Buka halaman review",
                type="primary",
                icon=":material/lock_open:"
            )

        if login:

            if secrets.compare_digest(key_input, AURA_ADMIN_KEY):

                st.session_state["admin_ok"] = True

                st.rerun()

            else:

                st.error("Kunci admin salah.", icon=":material/error:")

    else:

        back_office = load_back_office()

        pending = back_office["get_pending_approvals"]()

        # Diisi di blok "ada tiket pending"; dipakai panel tindakan di bawah.
        selected = None

        if not pending:

            st.success(
                "Tidak ada tiket yang menunggu review.",
                icon=":material/task_alt:"
            )

        else:

            st.write(f"{len(pending)} tiket menunggu review.")

            ticket_ids = [item["ticket_id"] for item in pending]

            selected = st.selectbox(
                "Pilih tiket",
                options=ticket_ids,
                format_func=lambda tid: tid
            )

            ticket = back_office["get_ticket"](selected) or {}

            with st.container(border=True):

                render_key_values(
                    {
                        "Keluhan": ticket.get("complaint", "-"),
                        "Kategori": ticket.get("complaint_category", "-"),
                        "Prioritas": ticket.get("priority", "-"),
                        "Rekomendasi": ticket.get("resolution_recommendation", "-")
                    }
                )

            with st.form("review_form"):

                decision = st.segmented_control(
                    "Keputusan",
                    options=["APPROVED", "REJECTED"],
                    default="APPROVED",
                    format_func=lambda value: (
                        "Setujui" if value == "APPROVED" else "Tolak"
                    )
                )

                reviewed_by = st.text_input("Nama reviewer", max_chars=100)

                review_notes = st.text_area(
                    "Catatan review",
                    height=100,
                    max_chars=2000
                )

                save_review = st.form_submit_button(
                    "Simpan keputusan",
                    type="primary",
                    icon=":material/check:"
                )

            if save_review and not decision:

                st.error(
                    "Pilih keputusan Setujui atau Tolak.",
                    icon=":material/error:"
                )

            elif save_review:

                try:

                    back_office["review_ticket"](
                        ticket_id=selected,
                        decision=decision,
                        reviewed_by=reviewed_by,
                        review_notes=review_notes
                    )

                    st.session_state["review_message"] = (
                        f"Tiket {selected} berhasil di-review: {decision}."
                    )

                    st.rerun()

                except ValueError as error:

                    st.error(str(error), icon=":material/error:")

                except Exception as error:

                    st.error(
                        f"Review gagal: {error}",
                        icon=":material/error:"
                    )

        # ---------- panel tindakan bisnis ----------

        st.divider()

        st.subheader("Tindakan bisnis")

        st.caption(
            "Persetujuan hanya izin. Tindakan nyata (refund, kirim ulang) "
            "dikerjakan di sistem lain, lalu ditandai di sini. AURA tidak "
            "terhubung ke payment gateway."
        )

        kandidat = [
            item for item in back_office["get_all_tickets"]()
            if item["ticket_status"] in (
                "APPROVED", "IN_PROGRESS", "RESOLVED", "CLOSED"
            )
        ]

        if not kandidat:

            st.caption(
                "Belum ada tiket yang sudah disetujui, jadi belum ada "
                "tindakan untuk ditandai."
            )

            aksi_list = []

        else:

            opsi = [item["ticket_id"] for item in kandidat]

            indeks_awal = opsi.index(selected) if selected in opsi else 0

            selected = st.selectbox(
                "Tiket",
                options=opsi,
                index=indeks_awal,
                key="tiket_aksi"
            )

            aksi_list = back_office["get_business_actions"](selected)

            if not aksi_list:

                st.caption(
                    "Tiket ini belum punya tindakan. Setujui tiket dulu "
                    "supaya tindakan tercatat di sini."
                )

        for aksi in aksi_list:

            st.markdown(
                f"**{aksi['action_type']}** — "
                f"{ACTION_STATUS_LABELS.get(aksi['action_status'], aksi['action_status'])}"
            )

            st.caption(aksi.get("action_detail") or "-")

            if aksi["action_status"] != "PENDING":

                st.caption(
                    f"Oleh {aksi.get('executed_by') or '-'} "
                    f"pada {aksi.get('executed_at') or '-'}"
                )

                continue

            with st.form(f"aksi_form_{aksi['id']}"):

                pelaksana = st.text_input(
                    "Nama pelaksana",
                    max_chars=100,
                    key=f"aksi_pelaksana_{aksi['id']}"
                )

                catatan = st.text_area(
                    "Catatan pelaksanaan",
                    height=80,
                    max_chars=1000,
                    key=f"aksi_catatan_{aksi['id']}"
                )

                kolom_aksi = st.columns(2)

                tombol_selesai = kolom_aksi[0].form_submit_button(
                    "Tandai sudah dikerjakan",
                    type="primary",
                    icon=":material/check:"
                )

                tombol_gagal = kolom_aksi[1].form_submit_button(
                    "Tandai gagal",
                    icon=":material/block:"
                )

            if tombol_selesai or tombol_gagal:

                try:

                    if tombol_selesai:

                        back_office["execute_business_action"](
                            ticket_id=selected,
                            action_id=aksi["id"],
                            executed_by=pelaksana,
                            execution_note=catatan
                        )

                        st.session_state["review_message"] = (
                            f"Tindakan {selected} ditandai selesai. Tiket "
                            "sekarang berstatus selesai dikerjakan."
                        )

                    else:

                        back_office["mark_business_action_failed"](
                            ticket_id=selected,
                            action_id=aksi["id"],
                            executed_by=pelaksana,
                            execution_note=catatan
                        )

                        st.session_state["review_message"] = (
                            f"Tindakan {selected} ditandai gagal. Tiket tetap "
                            "belum selesai."
                        )

                    st.rerun()

                except (ValueError, PermissionError) as error:

                    st.error(str(error), icon=":material/error:")

                except Exception as error:

                    st.error(
                        f"Gagal memperbarui tindakan: {error}",
                        icon=":material/error:"
                    )

        if st.session_state.get("review_message"):

            st.success(
                st.session_state.pop("review_message"),
                icon=":material:check_circle:"
            )


# ---------- Tab 3: semua tiket ----------

with tab_tickets:

    if not st.session_state.get("admin_ok"):

        st.info(
            "Buka halaman review terlebih dahulu untuk mengakses daftar tiket.",
            icon=":material/info:"
        )

    else:

        back_office = load_back_office()

        status_filter = st.segmented_control(
            "Filter status",
            options=[
                "Semua", "PENDING_APPROVAL", "APPROVED", "REJECTED",
                "RESOLVED"
            ],
            default="Semua",
            format_func=lambda value: (
                value if value == "Semua" else status_label(value)
            )
        )

        tickets = back_office["get_all_tickets"](
            status=None if status_filter == "Semua" else status_filter
        )

        for item in tickets:

            item["status"] = status_label(item["ticket_status"])

        if not tickets:

            st.info("Belum ada tiket.", icon=":material/inbox:")

        else:

            st.dataframe(
                tickets,
                hide_index=True,
                width="stretch",
                column_order=[
                    "ticket_id",
                    "complaint",
                    "complaint_category",
                    "priority",
                    "status",
                    "created_at"
                ],
                alt="Daftar tiket pengaduan pelanggan"
            )
