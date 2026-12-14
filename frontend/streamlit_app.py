
import io

import pandas as pd
import streamlit as st

from api_client import (
    AURAAPIError,
    check_health,
    get_backend_info,
    submit_complaint,
    verify_admin,
    get_tickets,
    get_ticket_details,
    get_ticket_image,
    get_pending_approvals,
    review_ticket,
    get_approval_history
)


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AURA | Intelligent Complaint System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# 2. CUSTOM CSS
# ==========================================

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

.aura-hero {
    background: linear-gradient(
        135deg,
        #0F172A,
        #1E3A8A,
        #2563EB
    );
    border-radius: 20px;
    padding: 35px;
    color: white;
    margin-bottom: 25px;
}

.aura-title {
    font-size: 42px;
    font-weight: 800;
    letter-spacing: 5px;
    margin-bottom: 5px;
}

.aura-subtitle {
    font-size: 17px;
    opacity: 0.9;
}

.aura-description {
    font-size: 14px;
    opacity: 0.8;
    margin-top: 12px;
}

div[data-testid="stMetric"] {
    border: 1px solid #CBD5E1;
    border-radius: 12px;
    padding: 15px;
}

.stButton > button {
    border-radius: 10px;
    font-weight: 600;
}

.aura-footer {
    text-align: center;
    color: #64748B;
    font-size: 13px;
    padding: 25px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. SESSION STATE
# ==========================================

defaults = {
    "admin_authenticated": False,
    "admin_key": "",
    "last_result": None,
    "customer_tickets": [],
    "review_notification": None
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# 4. HELPER FUNCTIONS
# ==========================================

def render_header(title, subtitle):

    st.markdown(
        '<div class="aura-hero">'
        '<div class="aura-title">AURA</div>'
        '<div class="aura-subtitle">'
        'Autonomous Universal Response Agent'
        '</div>'
        '<div class="aura-description">'
        'Intelligent Multimodal Complaint Management System'
        '</div>'
        '</div>',
        unsafe_allow_html=True
    )

    st.title(title)
    st.caption(subtitle)


def format_status(status):

    labels = {
        "OPEN": "Terbuka",
        "PENDING_APPROVAL": "Menunggu Persetujuan",
        "APPROVED": "Disetujui",
        "REJECTED": "Ditolak",
        "IN_PROGRESS": "Dalam Proses",
        "RESOLVED": "Diselesaikan",
        "CLOSED": "Ditutup",
        "ESCALATED": "Dieskalasikan"
    }

    return labels.get(status, status or "-")


def show_priority(priority):

    if priority == "CRITICAL":

        st.error(
            "CRITICAL — Membutuhkan perhatian segera."
        )

    elif priority == "HIGH":

        st.warning(
            "HIGH — Prioritas penanganan tinggi."
        )

    elif priority == "MEDIUM":

        st.info(
            "MEDIUM — Prioritas penanganan sedang."
        )

    else:

        st.write(
            f"Prioritas: {priority or '-'}"
        )


def show_text_list(items):

    if not items:

        st.caption("Tidak ada informasi tambahan.")
        return

    if not isinstance(items, list):

        st.text(str(items))
        return

    for item in items:
        st.text("• " + str(item))


# ==========================================
# 5. ADMIN LOGIN
# ==========================================

def require_admin():

    if st.session_state.admin_authenticated:
        return True

    st.subheader("🔐 Admin Login")

    st.info(
        "Halaman ini hanya dapat diakses oleh "
        "administrator yang memiliki kunci akses."
    )

    with st.form("admin_login_form"):

        admin_key = st.text_input(
            "Admin Key",
            type="password"
        )

        submitted = st.form_submit_button(
            "Masuk sebagai Admin",
            type="primary"
        )

    if submitted:

        if not admin_key.strip():

            st.warning("Masukkan Admin Key.")
            return False

        try:

            verify_admin(admin_key.strip())

            st.session_state.admin_key = (
                admin_key.strip()
            )

            st.session_state.admin_authenticated = True

            st.rerun()

        except AURAAPIError as error:

            st.error(str(error))

    return False


# ==========================================
# 6. CUSTOMER RESULT
# ==========================================

def render_customer_result(response):

    result = response.get("result", {})

    st.divider()

    st.subheader("Hasil Analisis Pengaduan")

    ticket_id = result.get("ticket_id", "-")

    st.success(
        f"Pengaduan berhasil dicatat: {ticket_id}"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Prioritas",
        result.get("priority", "-")
    )

    col2.metric(
        "Kategori",
        result.get("category", "-")
    )

    col3.metric(
        "Modalitas",
        result.get("modality", "-")
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "Risk Type",
        result.get("risk_type", "-")
    )

    col5.metric(
        "Evidence Alignment",
        result.get("evidence_alignment", "-")
    )

    col6.metric(
        "Fusion Confidence",
        result.get("fusion_confidence", "-")
    )

    show_priority(
        result.get("priority")
    )

    if result.get("safety_advice"):

        st.warning(
            result["safety_advice"]
        )

    # Natural customer response

    st.subheader("🤖 Respons AURA")

    with st.chat_message("assistant"):

        st.text(
            response.get(
                "customer_response",
                "Respons pelanggan belum tersedia."
            )
        )

    if response.get("response_status") == "FALLBACK":

        st.info(
            "Respons lengkap AI belum tersedia, "
            "tetapi tiket telah dibuat."
        )

    # Ticket information

    st.subheader("Informasi Tiket")

    left, right = st.columns(2)

    with left:

        st.caption("Nomor Tiket")

        st.code(
            ticket_id,
            language=None
        )

    with right:

        st.caption("Status Tiket")

        st.write(
            format_status(
                result.get("ticket_status")
            )
        )

    if result.get(
        "human_authorization_required"
    ):

        st.info(
            "Pengaduan ini membutuhkan "
            "pemeriksaan petugas sebelum "
            "tindakan lebih lanjut."
        )

    if response.get("image_saved") is True:

        st.success(
            "Bukti foto berhasil disimpan."
        )

    elif result.get("modality") == "TEXT_IMAGE":

        st.warning(
            "Foto telah dianalisis, tetapi "
            "penyimpanan permanennya belum "
            "dikonfirmasi oleh backend."
        )

    if result.get("additional_evidence_required"):

        st.warning(
            "Sistem membutuhkan bukti "
            "atau informasi tambahan."
        )

    with st.expander("Informasi yang Dibutuhkan"):

        show_text_list(
            result.get("required_information", [])
        )

    with st.expander("Kebijakan yang Digunakan"):

        show_text_list(
            result.get("applicable_policy", [])
        )

    with st.expander("Detail Analisis AI"):

        st.json(result)

    # Download result

    st.download_button(
        label="Unduh Nomor Tiket",
        data=(
            f"AURA Complaint Ticket\n"
            f"Ticket ID: {ticket_id}\n"
            f"Priority: {result.get('priority')}\n"
            f"Status: {result.get('ticket_status')}\n"
        ),
        file_name=f"{ticket_id}.txt",
        mime="text/plain"
    )


# ==========================================
# 7. CUSTOMER COMPLAINT PAGE
# ==========================================

def customer_page():

    render_header(
        "Layanan Pengaduan Pelanggan",
        "Sampaikan keluhan produk atau layanan Anda."
    )

    st.markdown(
        "AURA menggunakan AI multimodal "
        "untuk memahami keluhan, memeriksa "
        "bukti foto, dan merekomendasikan "
        "langkah penanganan."
    )

    with st.form(
        "complaint_form",
        clear_on_submit=False
    ):

        complaint = st.text_area(
            "Deskripsi Pengaduan",
            placeholder=(
                "Contoh: Saya menerima produk "
                "dalam kondisi rusak..."
            ),
            height=150,
            max_chars=5000
        )

        uploaded_image = st.file_uploader(
            "Upload Bukti Foto (Opsional)",
            type=["jpg", "jpeg", "png"],
            help="Maksimal ukuran gambar 5 MB."
        )

        st.caption(
            "Hindari mengunggah identitas pribadi "
            "atau informasi sensitif. Keluhan "
            "dan foto dapat diproses oleh layanan "
            "AI eksternal dan disimpan untuk "
            "pemeriksaan petugas."
        )

        consent = st.checkbox(
            "Saya memahami dan menyetujui "
            "pemrosesan serta penyimpanan "
            "data pengaduan untuk keperluan demo."
        )

        submitted = st.form_submit_button(
            "Analisis Pengaduan",
            type="primary",
            use_container_width=True
        )

    if uploaded_image is not None:

        with st.expander(
            "Preview Bukti Foto",
            expanded=True
        ):

            try:
                st.image(
                    uploaded_image.getvalue(),
                    width=350
                )
            except Exception:
                st.warning(
                    "Preview gambar tidak tersedia."
                )

    if submitted:

        st.session_state.last_result = None

        if not complaint.strip():

            st.error(
                "Deskripsi pengaduan tidak boleh kosong."
            )

        elif not consent:

            st.warning(
                "Persetujuan pemrosesan data diperlukan."
            )

        elif (
            uploaded_image is not None
            and uploaded_image.size > 5 * 1024 * 1024
        ):

            st.error(
                "Ukuran foto maksimal 5 MB."
            )

        else:

            try:

                with st.spinner(
                    "AURA sedang menganalisis pengaduan..."
                ):

                    response = submit_complaint(
                        complaint=complaint.strip(),
                        uploaded_image=uploaded_image
                    )

                st.session_state.last_result = response

                result = response.get("result", {})

                st.session_state.customer_tickets.append({
                    "ticket_id": result.get("ticket_id"),
                    "complaint": complaint.strip(),
                    "priority": result.get("priority"),
                    "status": result.get("ticket_status")
                })

            except AURAAPIError as error:

                st.error(str(error))

                st.warning(
                    "Jika sebelumnya tiket mungkin "
                    "telah dibuat, hubungi admin "
                    "sebelum mengirim ulang."
                )

    if st.session_state.last_result:

        render_customer_result(
            st.session_state.last_result
        )


# ==========================================
# 8. CUSTOMER SESSION HISTORY
# ==========================================

def customer_history_page():

    render_header(
        "Riwayat Pengaduan",
        "Pengaduan yang dikirim selama sesi ini."
    )

    tickets = st.session_state.customer_tickets

    if not tickets:

        st.info(
            "Belum ada pengaduan dalam sesi ini."
        )

        return

    df = pd.DataFrame(tickets)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Status di atas merupakan status ketika "
        "pengaduan dibuat, bukan status terkini. "
        "Riwayat sesi akan hilang ketika sesi "
        "browser berakhir."
    )


# ==========================================
# 9. ADMIN DASHBOARD
# ==========================================

def admin_dashboard_page():

    render_header(
        "Dashboard Administrator",
        "Monitoring seluruh pengaduan pelanggan."
    )

    if not require_admin():
        return

    admin_key = st.session_state.admin_key

    if st.session_state.review_notification:

        st.success(
            st.session_state.review_notification
        )

        st.session_state.review_notification = None

    try:

        response = get_tickets(admin_key)

        tickets = response.get("tickets", [])

    except AURAAPIError as error:

        st.error(str(error))
        return

    if not tickets:

        st.info("Belum ada tiket pengaduan.")
        return

    df = pd.DataFrame(tickets)

    # Statistics

    total = len(df)

    pending = int(
        (df["ticket_status"] == "PENDING_APPROVAL").sum()
    )

    approved = int(
        (df["ticket_status"] == "APPROVED").sum()
    )

    rejected = int(
        (df["ticket_status"] == "REJECTED").sum()
    )

    critical = int(
        (df["priority"] == "CRITICAL").sum()
    )

    high = int(
        (df["priority"] == "HIGH").sum()
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Tiket", total)
    c2.metric("Pending Approval", pending)
    c3.metric("Approved", approved)
    c4.metric("Rejected", rejected)

    c5, c6 = st.columns(2)

    c5.metric("High Priority", high)
    c6.metric("Critical Priority", critical)

    # Charts

    st.divider()

    chart1, chart2 = st.columns(2)

    with chart1:

        st.subheader("Kategori Pengaduan")

        category_counts = (
            df["complaint_category"]
            .fillna("OTHER")
            .value_counts()
        )

        st.bar_chart(category_counts)

    with chart2:

        st.subheader("Distribusi Status")

        status_counts = (
            df["ticket_status"]
            .value_counts()
        )

        st.bar_chart(status_counts)

    # Filter

    st.subheader("Daftar Tiket")

    filter1, filter2 = st.columns(2)

    with filter1:

        status_filter = st.selectbox(
            "Filter Status",
            [
                "ALL",
                "OPEN",
                "PENDING_APPROVAL",
                "APPROVED",
                "REJECTED",
                "IN_PROGRESS",
                "RESOLVED",
                "ESCALATED",
                "CLOSED"
            ]
        )

    with filter2:

        priority_filter = st.selectbox(
            "Filter Prioritas",
            [
                "ALL",
                "LOW",
                "MEDIUM",
                "HIGH",
                "CRITICAL"
            ]
        )

    filtered = df.copy()

    if status_filter != "ALL":

        filtered = filtered[
            filtered["ticket_status"] == status_filter
        ]

    if priority_filter != "ALL":

        filtered = filtered[
            filtered["priority"] == priority_filter
        ]

    search = st.text_input(
        "Cari Nomor Tiket atau Keluhan"
    )

    if search.strip():

        search = search.strip()

        filtered = filtered[
            filtered["ticket_id"]
            .astype(str)
            .str.contains(
                search,
                case=False,
                regex=False,
                na=False
            )
            |
            filtered["complaint"]
            .astype(str)
            .str.contains(
                search,
                case=False,
                regex=False,
                na=False
            )
        ]

    display_columns = [
        "ticket_id",
        "complaint",
        "complaint_category",
        "priority",
        "ticket_status",
        "created_at"
    ]

    available_columns = [
        column for column in display_columns
        if column in filtered.columns
    ]

    st.dataframe(
        filtered[available_columns],
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"Menampilkan {len(filtered)} tiket."
    )

    if filtered.empty:
        return

    # Ticket details

    st.subheader("Detail Pengaduan")

    selected_ticket = st.selectbox(
        "Pilih Nomor Tiket",
        filtered["ticket_id"].tolist()
    )

    render_admin_ticket(
        selected_ticket,
        admin_key
    )


# ==========================================
# 10. ADMIN TICKET DETAIL
# ==========================================

def render_admin_ticket(
    ticket_id,
    admin_key
):

    try:

        response = get_ticket_details(
            ticket_id,
            admin_key
        )

    except AURAAPIError as error:

        st.error(str(error))
        return

    ticket = response.get("ticket", {})

    evidence = response.get("evidence") or {}

    st.markdown("#### Informasi Pengaduan")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Prioritas",
        ticket.get("priority", "-")
    )

    col2.metric(
        "Status",
        ticket.get("ticket_status", "-")
    )

    col3.metric(
        "Kategori",
        ticket.get("complaint_category", "-")
    )

    st.write("**Keluhan Pelanggan**")

    st.text(
        ticket.get("complaint", "-")
    )

    st.write("**Ringkasan Masalah**")

    st.text(
        ticket.get("problem_summary", "-")
    )

    st.write("**Rekomendasi Penyelesaian**")

    st.text(
        ticket.get(
            "resolution_recommendation",
            "-"
        )
    )

    st.write("**Alasan Eskalasi**")

    st.text(
        ticket.get("escalation_reason") or "-"
    )

    # Permanent evidence

    st.markdown("#### Bukti Foto Pengaduan")

    if evidence.get("image_filename"):

        try:

            image_bytes = get_ticket_image(
                ticket_id,
                admin_key
            )

            st.image(
                io.BytesIO(image_bytes),
                width=400,
                caption="Bukti foto tersimpan"
            )

        except AURAAPIError as error:

            st.error(str(error))

    else:

        st.info(
            "Tidak ada bukti foto tersimpan "
            "untuk tiket ini."
        )

    # AI analysis

    if evidence:

        with st.expander(
            "Hasil Supervisor Agent"
        ):

            st.json(
                evidence.get("supervisor_analysis")
                or {}
            )

        with st.expander(
            "Hasil Complaint Analysis Agent"
        ):

            st.json(
                evidence.get("complaint_analysis")
                or {}
            )

        with st.expander(
            "Hasil Visual Inspection Agent"
        ):

            st.json(
                evidence.get("visual_analysis")
                or {}
            )

        with st.expander(
            "Hasil Multimodal Fusion"
        ):

            st.json(
                evidence.get("fusion_analysis")
                or {}
            )

        with st.expander(
            "Hasil Policy & Resolution Agent"
        ):

            st.json(
                evidence.get("resolution_analysis")
                or {}
            )

        with st.expander(
            "Hasil Decision Validation"
        ):

            st.json(
                evidence.get("validation_analysis")
                or {}
            )

        with st.expander(
            "Respons Pelanggan"
        ):

            st.text(
                evidence.get("customer_response")
                or "Tidak tersedia."
            )

    else:

        st.caption(
            "Tiket ini mungkin dibuat sebelum "
            "fitur penyimpanan bukti ditambahkan."
        )

    # Approval history

    st.markdown("#### Riwayat Persetujuan")

    try:

        history_response = get_approval_history(
            ticket_id,
            admin_key
        )

        history = history_response.get(
            "history", []
        )

        if history:

            st.dataframe(
                pd.DataFrame(history),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.caption(
                "Belum ada riwayat persetujuan."
            )

    except AURAAPIError as error:

        st.warning(str(error))


# ==========================================
# 11. HUMAN APPROVAL PAGE
# ==========================================

def approval_page():

    render_header(
        "Human-in-the-Loop",
        "Pemeriksaan dan persetujuan pengaduan."
    )

    if not require_admin():
        return

    admin_key = st.session_state.admin_key

    if st.session_state.review_notification:

        st.success(
            st.session_state.review_notification
        )

        st.session_state.review_notification = None

    try:

        response = get_pending_approvals(
            admin_key
        )

        tickets = response.get("tickets", [])

    except AURAAPIError as error:

        st.error(str(error))
        return

    st.metric(
        "Menunggu Persetujuan",
        len(tickets)
    )

    if not tickets:

        st.success(
            "Tidak ada pengaduan yang "
            "menunggu persetujuan."
        )

        return

    ticket_ids = [
        ticket["ticket_id"]
        for ticket in tickets
    ]

    selected_ticket = st.selectbox(
        "Pilih Tiket untuk Diperiksa",
        ticket_ids
    )

    render_admin_ticket(
        selected_ticket,
        admin_key
    )

    st.divider()

    st.subheader("Keputusan Administrator")

    st.info(
        "Persetujuan hanya mencatat keputusan "
        "petugas. AURA tidak melakukan refund "
        "atau replacement secara nyata."
    )

    with st.form(
        f"approval_form_{selected_ticket}"
    ):

        reviewer = st.text_input(
            "Nama Reviewer",
            max_chars=100
        )

        decision = st.radio(
            "Keputusan",
            ["APPROVED", "REJECTED"],
            horizontal=True
        )

        review_notes = st.text_area(
            "Alasan Keputusan",
            height=120,
            max_chars=2000
        )

        confirmed = st.checkbox(
            "Saya telah memeriksa pengaduan "
            "dan bukti yang tersedia."
        )

        submitted = st.form_submit_button(
            "Simpan Keputusan",
            type="primary"
        )

    if submitted:

        if not reviewer.strip():

            st.error(
                "Nama reviewer wajib diisi."
            )

        elif not review_notes.strip():

            st.error(
                "Alasan keputusan wajib diisi."
            )

        elif not confirmed:

            st.warning(
                "Konfirmasi pemeriksaan diperlukan."
            )

        else:

            try:

                result = review_ticket(
                    ticket_id=selected_ticket,
                    decision=decision,
                    reviewed_by=reviewer.strip(),
                    review_notes=review_notes.strip(),
                    admin_key=admin_key
                )

                if result.get(
                    "approval_status"
                ) != "SUCCESS":

                    st.error(
                        "Keputusan belum berhasil disimpan."
                    )

                    return

                st.session_state.review_notification = (
                    f"Tiket {selected_ticket} "
                    f"berhasil diperbarui menjadi "
                    f"{decision}."
                )

                st.rerun()

            except AURAAPIError as error:

                st.error(str(error))


# ==========================================
# 12. ABOUT PAGE
# ==========================================

def about_page():

    render_header(
        "Tentang AURA",
        "Autonomous Universal Response Agent"
    )

    st.markdown("""
    ### Project Overview

    AURA adalah prototipe sistem penanganan
    pengaduan pelanggan berbasis Multimodal
    Artificial Intelligence dan Agentic AI.

    Sistem mampu menerima pengaduan dalam bentuk
    teks serta bukti gambar, kemudian melakukan
    analisis dan rekomendasi penanganan.

    ### Multi-Agent Architecture

    1. Supervisor Agent
    2. Complaint Analysis Agent
    3. Visual Inspection Agent
    4. Policy & Resolution Agent
    5. Action Agent
    6. Customer Response Agent

    ### Supporting Components

    - Advanced Multimodal Fusion
    - Retrieval-Augmented Generation (RAG)
    - Decision Validation
    - Human-in-the-Loop
    - Ticket Management
    - Evidence Storage

    ### Technology Stack

    - Python
    - Groq API
    - LangChain
    - LangGraph
    - ChromaDB
    - SQLite
    - FastAPI
    - Streamlit

    ### System Limitations

    AURA merupakan prototipe akademik dengan
    kebijakan pelanggan yang bersifat simulasi.

    Hasil analisis AI tidak selalu akurat dan
    keputusan sensitif membutuhkan pemeriksaan
    manusia.

    Sistem tidak melakukan transaksi refund
    atau penggantian barang secara nyata.
    """)


# ==========================================
# 13. SIDEBAR NAVIGATION
# ==========================================

with st.sidebar:

    st.title("🤖 AURA")

    st.caption(
        "Intelligent Complaint System"
    )

    st.divider()

    page = st.radio(
        "Navigasi",
        [
            "🏠 Pengaduan Pelanggan",
            "📋 Riwayat Pengaduan",
            "📊 Dashboard Admin",
            "✅ Human Approval",
            "ℹ️ Tentang AURA"
        ]
    )

    st.divider()

    st.subheader("System Status")

    try:

        health = check_health()

        if health.get("status") == "healthy":

            st.success("Backend Online")

        else:

            st.warning("Backend Status Unknown")

    except AURAAPIError:

        st.error("Backend Offline")

    st.divider()

    if st.session_state.admin_authenticated:

        st.success("Admin Authenticated")

        if st.button(
            "Logout Admin",
            use_container_width=True
        ):

            st.session_state.admin_authenticated = False
            st.session_state.admin_key = ""
            st.session_state.review_notification = None

            st.rerun()

    else:

        st.caption("Customer Mode")

    st.caption("AURA Academic Prototype")


# ==========================================
# 14. PAGE ROUTER
# ==========================================

if page == "🏠 Pengaduan Pelanggan":

    customer_page()

elif page == "📋 Riwayat Pengaduan":

    customer_history_page()

elif page == "📊 Dashboard Admin":

    admin_dashboard_page()

elif page == "✅ Human Approval":

    approval_page()

elif page == "ℹ️ Tentang AURA":

    about_page()


# ==========================================
# 15. FOOTER
# ==========================================

st.markdown(
    '<div class="aura-footer">'
    'AURA — Autonomous Universal Response Agent<br>'
    'Multimodal Artificial Intelligence & Agentic AI<br>'
    'Academic Project'
    '</div>',
    unsafe_allow_html=True
)
