
import json
import re
from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from tools.groq_client import generate_response


# ==========================================
# 1. DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

VECTOR_DB_DIR = BASE_DIR / "database" / "chroma_db"

COLLECTION_NAME = "aura_customer_policies"


# ==========================================
# 2. LOAD EMBEDDING MODEL AND VECTOR DATABASE
# ==========================================

embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

vector_db = Chroma(
    collection_name=COLLECTION_NAME,
    persist_directory=str(VECTOR_DB_DIR),
    embedding_function=embedding_model
)


# ==========================================
# 3. POLICY & RESOLUTION AGENT
# ==========================================

def policy_resolution_agent(
    complaint,
    complaint_analysis_result,
    visual_inspection_result=None
):
    """
    Mencari kebijakan yang relevan dan menghasilkan
    rekomendasi penyelesaian keluhan pelanggan.
    """

    if not VECTOR_DB_DIR.exists():
        raise FileNotFoundError(
            "ChromaDB tidak ditemukan. "
            "Jalankan build_knowledge_base.py terlebih dahulu."
        )

    analysis_context = json.dumps(
        complaint_analysis_result or {},
        ensure_ascii=False
    )

    visual_context = json.dumps(
        visual_inspection_result or {},
        ensure_ascii=False
    )

    # ======================================
    # 4. RETRIEVE RELEVANT POLICIES
    # ======================================

    search_query = f"""
    Customer complaint: {complaint}

    Complaint analysis: {analysis_context}

    Visual inspection: {visual_context}
    """

    retrieved_docs = vector_db.similarity_search(
        search_query,
        k=4
    )

    if not retrieved_docs:
        raise ValueError(
            "No relevant policy documents were retrieved."
        )

    policy_context = "\n\n".join(
        document.page_content
        for document in retrieved_docs
    )

    # ======================================
    # 5. GENERATE RESOLUTION RECOMMENDATION
    # ======================================

    prompt = f"""
You are the Policy & Resolution Agent of AURA,
an autonomous customer complaint resolution system.

Your task is to recommend an appropriate resolution
based strictly on the retrieved policy documents.

CUSTOMER COMPLAINT:
{complaint}

COMPLAINT ANALYSIS:
{analysis_context}

VISUAL INSPECTION:
{visual_context}

RETRIEVED POLICY DOCUMENTS:
{policy_context}

Return ONLY valid JSON using this structure:

{{
    "applicable_policy": [],
    "policy_evidence": [],
    "resolution_recommendation": "",
    "recommendation_reason": "",
    "required_information": [],
    "human_authorization_required": false,
    "escalation_reason": "None",
    "decision_confidence": "MEDIUM"
}}

RULES:
- Use only the retrieved policy documents as policy evidence.
- Do not invent company policies or eligibility conditions.
- If no relevant policy is found, state that clearly.
- Distinguish recommendations from approved actions.
- Refunds and sensitive actions require human authorization.
- Do not claim that an action has already been executed.
- Use LOW, MEDIUM, or HIGH for decision_confidence.
- Set human_authorization_required to true when required.
- If policy information is insufficient, recommend escalation.
"""

    response = generate_response(prompt)

    # ======================================
    # 6. VALIDATE MODEL RESPONSE
    # ======================================

    try:
        match = re.search(r"\{.*\}", response, re.DOTALL)

        if not match:
            raise ValueError(
                "JSON not found in model response."
            )

        result = json.loads(match.group())

        required_fields = [
            "applicable_policy",
            "policy_evidence",
            "resolution_recommendation",
            "recommendation_reason",
            "required_information",
            "human_authorization_required",
            "escalation_reason",
            "decision_confidence"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(f"Missing field: {field}")

        if not isinstance(result["applicable_policy"], list):
            raise ValueError(
                "applicable_policy must be a list."
            )

        if not isinstance(result["policy_evidence"], list):
            raise ValueError(
                "policy_evidence must be a list."
            )

        if not isinstance(result["required_information"], list):
            raise ValueError(
                "required_information must be a list."
            )

        if not isinstance(result["human_authorization_required"], bool):
            raise ValueError(
                "human_authorization_required must be boolean."
            )

        valid_confidence = ["LOW", "MEDIUM", "HIGH"]

        if result["decision_confidence"] not in valid_confidence:
            raise ValueError(
                "Invalid decision_confidence."
            )

        return result

    except (json.JSONDecodeError, ValueError) as error:
        raise ValueError(
            f"Policy & Resolution Agent returned invalid output: {error}"
        ) from error
