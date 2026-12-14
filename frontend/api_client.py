
import os
from pathlib import Path

import requests
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

API_URL = os.getenv(
    "AURA_API_URL",
    "http://127.0.0.1:8001"
).rstrip("/")


class AURAAPIError(Exception):
    pass


def api_request(
    method,
    endpoint,
    admin_key=None,
    binary=False,
    **kwargs
):

    headers = {}

    if admin_key:
        headers["X-Admin-Key"] = admin_key

    try:

        response = requests.request(
            method=method,
            url=f"{API_URL}{endpoint}",
            headers=headers,
            timeout=(10, 600),
            **kwargs
        )

    except requests.exceptions.Timeout as error:

        raise AURAAPIError(
            "Permintaan mengalami timeout. "
            "Hubungi admin sebelum mengirim ulang pengaduan."
        ) from error

    except requests.exceptions.ConnectionError as error:

        raise AURAAPIError(
            "Tidak dapat terhubung ke FastAPI. "
            "Pastikan backend AURA sedang berjalan."
        ) from error

    except requests.exceptions.RequestException as error:

        raise AURAAPIError(
            "Terjadi kesalahan komunikasi dengan backend."
        ) from error

    if not response.ok:

        try:
            detail = response.json().get(
                "detail",
                "Unknown error"
            )
        except ValueError:
            detail = "Backend returned an invalid response."

        raise AURAAPIError(
            f"HTTP {response.status_code}: {detail}"
        )

    if binary:
        return response.content

    try:
        return response.json()
    except ValueError as error:
        raise AURAAPIError(
            "Respons backend bukan JSON yang valid."
        ) from error


# ==========================================
# HEALTH CHECK
# ==========================================

def check_health():

    return api_request(
        "GET",
        "/health"
    )


def get_backend_info():

    return api_request(
        "GET",
        "/"
    )


# ==========================================
# CUSTOMER COMPLAINT
# ==========================================

def submit_complaint(
    complaint,
    uploaded_image=None
):

    data = {
        "complaint": complaint
    }

    files = None

    if uploaded_image is not None:

        files = {
            "image": (
                uploaded_image.name,
                uploaded_image.getvalue(),
                uploaded_image.type
            )
        }

    return api_request(
        "POST",
        "/complaints",
        data=data,
        files=files
    )


# ==========================================
# ADMIN AUTHENTICATION
# ==========================================

def verify_admin(admin_key):

    api_request(
        "GET",
        "/admin/tickets",
        admin_key=admin_key
    )

    return True


# ==========================================
# TICKET MANAGEMENT
# ==========================================

def get_tickets(admin_key, status=None):

    params = {}

    if status:
        params["status"] = status

    return api_request(
        "GET",
        "/admin/tickets",
        admin_key=admin_key,
        params=params
    )


def get_ticket_details(
    ticket_id,
    admin_key
):

    return api_request(
        "GET",
        f"/tickets/{ticket_id}",
        admin_key=admin_key
    )


# ==========================================
# EVIDENCE MANAGEMENT
# ==========================================

def get_ticket_evidence(
    ticket_id,
    admin_key
):

    return api_request(
        "GET",
        f"/admin/tickets/{ticket_id}/evidence",
        admin_key=admin_key
    )


def get_ticket_image(
    ticket_id,
    admin_key
):

    return api_request(
        "GET",
        f"/admin/tickets/{ticket_id}/image",
        admin_key=admin_key,
        binary=True
    )


# ==========================================
# HUMAN APPROVAL
# ==========================================

def get_pending_approvals(admin_key):

    return api_request(
        "GET",
        "/admin/approvals",
        admin_key=admin_key
    )


def review_ticket(
    ticket_id,
    decision,
    reviewed_by,
    review_notes,
    admin_key
):

    payload = {
        "decision": decision,
        "reviewed_by": reviewed_by,
        "review_notes": review_notes
    }

    return api_request(
        "POST",
        f"/admin/tickets/{ticket_id}/review",
        admin_key=admin_key,
        json=payload
    )


def get_approval_history(
    ticket_id,
    admin_key
):

    return api_request(
        "GET",
        f"/admin/tickets/{ticket_id}/history",
        admin_key=admin_key
    )

