
import os
import secrets
import logging
import tempfile

from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from PIL import Image, UnidentifiedImageError

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
    Depends
)

from fastapi.security import APIKeyHeader
from pydantic import (
    BaseModel,
    Field,
    field_validator
)

from orchestration.graph import run_aura
from agents.response_agent import response_agent

from database.ticket_database import init_db

from orchestration.knowledge_base_bootstrap import ensure_knowledge_base

from tools.ticket_tool import (
    get_ticket,
    get_all_tickets
)

from tools.approval_tool import (
    get_pending_approvals,
    review_ticket,
    get_approval_history
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

logger = logging.getLogger("aura")

# Pastikan knowledge base tersedia sebelum workflow dipakai.
try:

    ensure_knowledge_base()

except Exception:

    logger.warning(
        "Knowledge base belum siap; jalankan "
        "scripts/build_knowledge_base.py.",
        exc_info=True
    )

ADMIN_KEY = os.getenv("AURA_ADMIN_KEY")

MAX_IMAGE_SIZE = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000

ALLOWED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png"
}

init_db()


# ==========================================
# 2. FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="AURA API",
    description=(
        "Autonomous Universal Response Agent - "
        "Multimodal Customer Complaint Handling System"
    ),
    version="1.0.0"
)


# ==========================================
# 3. ADMIN AUTHENTICATION
# ==========================================

admin_key_header = APIKeyHeader(
    name="X-Admin-Key",
    auto_error=False
)


def verify_admin(
    key: Optional[str] = Depends(admin_key_header)
):

    if not ADMIN_KEY:

        raise HTTPException(
            status_code=503,
            detail="Admin access is not configured."
        )

    if not key or not secrets.compare_digest(
        key.encode("utf-8"),
        ADMIN_KEY.encode("utf-8")
    ):

        raise HTTPException(
            status_code=403,
            detail="Invalid admin credentials."
        )

    return True


# ==========================================
# 4. REQUEST SCHEMA
# ==========================================

DECISION_ALIASES = {
    "APPROVE": "APPROVED",
    "APPROVED": "APPROVED",
    "ACCEPT": "APPROVED",
    "ACCEPTED": "APPROVED",
    "SETUJU": "APPROVED",
    "REJECT": "REJECTED",
    "REJECTED": "REJECTED",
    "DENY": "REJECTED",
    "DENIED": "REJECTED",
    "TOLAK": "REJECTED"
}


class ApprovalRequest(BaseModel):

    decision: Literal["APPROVED", "REJECTED"] = Field(
        ...,
        description=(
            "Keputusan review: APPROVED atau REJECTED. "
            "Alias approve/accept/setuju/reject/deny/tolak "
            "juga diterima."
        ),
        examples=["APPROVED"]
    )

    reviewed_by: str = Field(
        min_length=1,
        max_length=100
    )

    review_notes: str = Field(
        min_length=1,
        max_length=2000
    )

    @field_validator("decision", mode="before")
    @classmethod
    def normalize_decision(cls, value):

        if isinstance(value, str):

            key = value.strip().upper()

            return DECISION_ALIASES.get(key, key)

        return value


# ==========================================
# 5. ROOT ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "application": "AURA",
        "version": "1.0.0",
        "status": "RUNNING",
        "description": (
            "Multimodal Customer Complaint "
            "Handling System"
        )
    }


# ==========================================
# 6. HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "AURA API"
    }


# ==========================================
# 7. SUBMIT COMPLAINT
# ==========================================

@app.post("/complaints", status_code=201)
def submit_complaint(
    complaint: str = Form(...),
    image: Optional[UploadFile] = File(None)
):

    complaint = complaint.strip()

    if not complaint:

        raise HTTPException(
            status_code=400,
            detail="Complaint cannot be empty."
        )

    if len(complaint) > 5000:

        raise HTTPException(
            status_code=400,
            detail="Complaint is too long."
        )

    image_path = None

    try:

        # Validate uploaded image

        if image is not None and image.filename:

            with tempfile.TemporaryDirectory() as folder:

                temp_path = Path(folder) / "upload"

                content = image.file.read(
                    MAX_IMAGE_SIZE + 1
                )

                if len(content) > MAX_IMAGE_SIZE:

                    raise HTTPException(
                        status_code=413,
                        detail="Maximum image size is 5 MB."
                    )

                if not content:

                    raise HTTPException(
                        status_code=400,
                        detail="Uploaded image is empty."
                    )

                temp_path.write_bytes(content)

                try:

                    with Image.open(temp_path) as img:

                        image_format = img.format

                        if img.width * img.height > MAX_IMAGE_PIXELS:

                            raise HTTPException(
                                status_code=400,
                                detail="Image dimensions are too large."
                            )

                        if image_format not in ALLOWED_FORMATS:

                            raise HTTPException(
                                status_code=400,
                                detail="Only JPG and PNG are supported."
                            )

                        img.verify()

                except (
                    UnidentifiedImageError,
                    OSError,
                    Image.DecompressionBombError
                ):

                    raise HTTPException(
                        status_code=400,
                        detail="Invalid image file."
                    )

                final_path = temp_path.with_suffix(
                    ALLOWED_FORMATS[image_format]
                )

                temp_path.rename(final_path)

                image_path = str(final_path)

                result = run_aura(
                    complaint=complaint,
                    image_path=image_path
                )

        else:

            result = run_aura(
                complaint=complaint
            )

        final_result = result["final_response"]

        # Generate natural customer response.
        # If this step fails, preserve the created ticket.

        try:

            response = response_agent(final_result)

            customer_response = response[
                "customer_response"
            ]

            response_status = "SUCCESS"

        except Exception:

            logger.exception(
                "Customer response generation failed."
            )

            customer_response = (
                "Pengaduan Anda telah berhasil dicatat. "
                "Nomor tiket: "
                f"{final_result['ticket_id']}. "
                "Status tiket: "
                f"{final_result['ticket_status']}. "
            )

            if final_result.get("safety_advice"):

                customer_response += (
                    str(final_result["safety_advice"]) + " "
                )

            customer_response += (
                "Respons lengkap belum tersedia."
            )

            response_status = "FALLBACK"

        return {
            "status": "SUCCESS",
            "workflow_status": result["workflow_status"],
            "response_status": response_status,
            "result": final_result,
            "customer_response": customer_response
        }

    except HTTPException:

        raise

    except Exception:

        logger.exception(
            "Complaint workflow failed."
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Complaint processing failed. "
                "Contact the administrator before retrying."
            )
        )

    finally:

        if image is not None:
            image.file.close()


# ==========================================
# 8. GET TICKET DETAILS
# ==========================================

@app.get("/tickets/{ticket_id}")
def ticket_details(
    ticket_id: str,
    admin: bool = Depends(verify_admin)
):

    ticket = get_ticket(ticket_id)

    if not ticket:

        raise HTTPException(
            status_code=404,
            detail="Ticket not found."
        )

    return {
        "status": "SUCCESS",
        "ticket": ticket
    }


# ==========================================
# 9. GET ALL TICKETS
# ==========================================

@app.get("/admin/tickets")
def all_tickets(
    status: Optional[str] = None,
    admin: bool = Depends(verify_admin)
):

    tickets = get_all_tickets(status=status)

    return {
        "status": "SUCCESS",
        "total": len(tickets),
        "tickets": tickets
    }


# ==========================================
# 10. GET PENDING APPROVALS
# ==========================================

@app.get("/admin/approvals")
def pending_approvals(
    admin: bool = Depends(verify_admin)
):

    tickets = get_pending_approvals()

    return {
        "status": "SUCCESS",
        "total": len(tickets),
        "tickets": tickets
    }


# ==========================================
# 11. REVIEW TICKET
# ==========================================

@app.post("/admin/tickets/{ticket_id}/review")
def approve_or_reject_ticket(
    ticket_id: str,
    request: ApprovalRequest,
    admin: bool = Depends(verify_admin)
):

    try:

        result = review_ticket(
            ticket_id=ticket_id,
            decision=request.decision,
            reviewed_by=request.reviewed_by,
            review_notes=request.review_notes
        )

        return result

    except ValueError as error:

        message = str(error)
        lowered = message.lower()

        if "not found" in lowered:

            status_code = 404

        elif "pending" in lowered:

            status_code = 409

        else:

            status_code = 400

        raise HTTPException(
            status_code=status_code,
            detail=message
        )

    except Exception:

        logger.exception("Ticket review failed.")

        raise HTTPException(
            status_code=500,
            detail="Ticket review failed."
        )


# ==========================================
# 12. APPROVAL HISTORY
# ==========================================

@app.get("/admin/tickets/{ticket_id}/history")
def approval_history(
    ticket_id: str,
    admin: bool = Depends(verify_admin)
):

    if not get_ticket(ticket_id):

        raise HTTPException(
            status_code=404,
            detail="Ticket not found."
        )

    history = get_approval_history(ticket_id)

    return {
        "status": "SUCCESS",
        "ticket_id": ticket_id,
        "total": len(history),
        "history": history
    }
