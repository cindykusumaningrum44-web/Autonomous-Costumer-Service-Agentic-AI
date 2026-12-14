
from pathlib import Path
from langgraph.graph import StateGraph, START, END

from orchestration.state import AURAState
from orchestration.multimodal_fusion import fuse_multimodal_data

from tools.decision_validator import validate_decision

from agents.supervisor_agent import supervisor_agent
from agents.complaint_analysis_agent import complaint_analysis_agent
from agents.visual_inspection_agent import visual_inspection_agent
from agents.policy_resolution_agent import policy_resolution_agent
from agents.action_agent import action_agent


# ==========================================
# 1. INPUT VALIDATION
# ==========================================

def validate_input(state: AURAState):

    print("\n[WORKFLOW] Validating input...", flush=True)

    complaint = state.get("complaint", "").strip()
    image_path = state.get("image_path")

    if not complaint:
        raise ValueError(
            "Customer complaint cannot be empty."
        )

    if image_path and not Path(image_path).is_file():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    return {
        "complaint": complaint,
        "workflow_status": "PROCESSING"
    }


# ==========================================
# 2. SUPERVISOR AGENT
# ==========================================

def supervisor_node(state: AURAState):

    print(
        "\n[AGENT 1] Supervisor Agent...",
        flush=True
    )

    result = supervisor_agent(
        complaint=state["complaint"],
        has_image=bool(state.get("image_path"))
    )

    return {
        "supervisor_result": result
    }


# ==========================================
# 3. COMPLAINT ANALYSIS AGENT
# ==========================================

def complaint_analysis_node(state: AURAState):

    print(
        "\n[AGENT 2] Complaint Analysis Agent...",
        flush=True
    )

    result = complaint_analysis_agent(
        complaint=state["complaint"],
        supervisor_result=state["supervisor_result"]
    )

    return {
        "analysis_result": result
    }


# ==========================================
# 4. CONDITIONAL ROUTING
# ==========================================

def route_visual_inspection(state: AURAState):

    has_image = bool(state.get("image_path"))

    needs_inspection = (
        state["supervisor_result"].get(
            "needs_visual_inspection",
            False
        ) is True
    )

    if has_image and needs_inspection:

        print(
            "[ROUTING] Visual inspection selected.",
            flush=True
        )

        return "visual_inspection"

    print(
        "[ROUTING] Skipping visual inspection.",
        flush=True
    )

    return "multimodal_fusion"


# ==========================================
# 5. VISUAL INSPECTION AGENT
# ==========================================

def visual_inspection_node(state: AURAState):

    print(
        "\n[AGENT 3] Visual Inspection Agent...",
        flush=True
    )

    try:

        result = visual_inspection_agent(
            image_path=state["image_path"],
            complaint=state["complaint"]
        )

    except Exception as error:

        # Kegagalan gambar TIDAK boleh menggagalkan seluruh keluhan.
        # Workflow lanjut sebagai analisis teks saja, dan alasannya
        # disimpan supaya bisa ditampilkan ke pengguna.
        message = f"{type(error).__name__}: {error}"

        print(
            "[WORKFLOW] Analisis gambar gagal, lanjut mode teks:",
            message[:200],
            flush=True
        )

        return {
            "visual_inspection_result": None,
            "visual_inspection_error": message
        }

    return {
        "visual_inspection_result": result,
        "visual_inspection_error": None
    }


# ==========================================
# 6. ADVANCED MULTIMODAL FUSION
# ==========================================

def multimodal_fusion_node(state: AURAState):

    print(
        "\n[WORKFLOW] Advanced Multimodal Fusion...",
        flush=True
    )

    fusion_result = fuse_multimodal_data(
        text_result=state.get("analysis_result"),
        visual_result=state.get(
            "visual_inspection_result"
        )
    )

    print(
        "Modality:",
        fusion_result["modality"],
        flush=True
    )

    print(
        "Evidence alignment:",
        fusion_result["evidence_alignment"],
        flush=True
    )

    print(
        "Fusion confidence:",
        fusion_result["fusion_confidence"],
        flush=True
    )

    print(
        "Additional evidence required:",
        fusion_result["additional_evidence_required"],
        flush=True
    )

    return {
        "fusion_result": fusion_result
    }


# ==========================================
# 7. POLICY & RESOLUTION AGENT
# ==========================================

def policy_resolution_node(state: AURAState):

    print(
        "\n[AGENT 4] Policy & Resolution Agent...",
        flush=True
    )

    fusion = state["fusion_result"]

    result = policy_resolution_agent(
        complaint=state["complaint"],
        complaint_analysis_result=fusion["text_analysis"],
        visual_inspection_result=fusion["visual_analysis"]
    )

    return {
        "resolution_result": result
    }


# ==========================================
# 8. DECISION VALIDATION
# ==========================================

def decision_validation_node(state: AURAState):

    print(
        "\n[WORKFLOW] Decision Validation...",
        flush=True
    )

    result = validate_decision(
        complaint=state["complaint"],
        supervisor_result=state["supervisor_result"],
        analysis_result=state["analysis_result"],
        fusion_result=state["fusion_result"],
        resolution_result=state["resolution_result"]
    )

    print(
        "Original priority:",
        result["original_priority"],
        flush=True
    )

    print(
        "Validated priority:",
        result["validated_priority"],
        flush=True
    )

    print(
        "Risk type:",
        result["risk_type"],
        flush=True
    )

    print(
        "Human review required:",
        result["human_review_required"],
        flush=True
    )

    return {
        "validation_result": result,
        "supervisor_result": result["supervisor_result"],
        "resolution_result": result["resolution_result"]
    }


# ==========================================
# 9. ACTION AGENT
# ==========================================

def action_node(state: AURAState):

    print(
        "\n[AGENT 5] Action Agent...",
        flush=True
    )

    # Ensure decision validation has been completed
    validation = state.get("validation_result")

    if not validation:
        raise RuntimeError(
            "Action blocked: decision validation is missing."
        )

    if validation.get("validation_status") != "COMPLETED":
        raise RuntimeError(
            "Action blocked: decision validation is incomplete."
        )

    result = action_agent(
        complaint=state["complaint"],
        supervisor_result=state["supervisor_result"],
        analysis_result=state["analysis_result"],
        resolution_result=state["resolution_result"],
        visual_inspection_result=state.get(
            "visual_inspection_result"
        )
    )

    if result.get("action_status") != "SUCCESS":
        raise RuntimeError(
            "Action Agent failed to create a ticket."
        )

    return {
        "action_result": result
    }


# ==========================================
# 10. FINAL RESPONSE
# ==========================================

def final_response_node(state: AURAState):

    print(
        "\n[WORKFLOW] Generating final response...",
        flush=True
    )

    supervisor = state["supervisor_result"]
    analysis = state["analysis_result"]
    resolution = state["resolution_result"]
    action = state["action_result"]
    fusion = state["fusion_result"]
    validation = state["validation_result"]

    final_response = {

        "complaint": state["complaint"],

        "category": supervisor.get(
            "complaint_category"
        ),

        "original_priority": validation[
            "original_priority"
        ],

        "priority": validation[
            "validated_priority"
        ],

        "risk_type": validation["risk_type"],

        "problem_summary": analysis.get(
            "problem_summary"
        ),

        "customer_request": analysis.get(
            "customer_request"
        ),

        "modality": fusion["modality"],

        "image_inspected": fusion[
            "image_inspected"
        ],

        # Terisi bila gambar diunggah tetapi analisisnya gagal;
        # workflow tetap selesai memakai analisis teks.
        "visual_inspection_error": state.get(
            "visual_inspection_error"
        ),

        "evidence_alignment": fusion[
            "evidence_alignment"
        ],

        "fusion_confidence": fusion[
            "fusion_confidence"
        ],

        "additional_evidence_required": fusion[
            "additional_evidence_required"
        ],

        "fusion_notes": fusion.get(
            "fusion_notes", []
        ),

        "applicable_policy": resolution.get(
            "applicable_policy", []
        ),

        "resolution": resolution.get(
            "resolution_recommendation"
        ),

        "required_information": resolution.get(
            "required_information", []
        ),

        "safety_advice": validation.get(
            "safety_advice"
        ),

        "validation_notes": validation.get(
            "validation_notes", []
        ),

        "human_authorization_required": action.get(
            "human_authorization_required"
        ),

        "escalation_reason": resolution.get(
            "escalation_reason"
        ),

        "action_status": action.get(
            "action_status"
        ),

        "ticket_id": action.get(
            "ticket_id"
        ),

        "ticket_status": action.get(
            "ticket_status"
        ),

        "message": action.get(
            "message"
        )
    }

    return {
        "final_response": final_response,
        "workflow_status": "COMPLETED"
    }


# ==========================================
# 11. BUILD GRAPH
# ==========================================

builder = StateGraph(AURAState)


# Register all nodes

builder.add_node(
    "validate_input",
    validate_input
)

builder.add_node(
    "supervisor",
    supervisor_node
)

builder.add_node(
    "complaint_analysis",
    complaint_analysis_node
)

builder.add_node(
    "visual_inspection",
    visual_inspection_node
)

builder.add_node(
    "multimodal_fusion",
    multimodal_fusion_node
)

builder.add_node(
    "policy_resolution",
    policy_resolution_node
)

builder.add_node(
    "decision_validation",
    decision_validation_node
)

builder.add_node(
    "action",
    action_node
)

builder.add_node(
    "final_response",
    final_response_node
)


# ==========================================
# 12. CONNECT GRAPH
# ==========================================

# Start workflow

builder.add_edge(
    START,
    "validate_input"
)

# Input validation to Supervisor

builder.add_edge(
    "validate_input",
    "supervisor"
)

# Supervisor to Complaint Analysis

builder.add_edge(
    "supervisor",
    "complaint_analysis"
)

# Conditional visual inspection

builder.add_conditional_edges(
    "complaint_analysis",
    route_visual_inspection,
    {
        "visual_inspection": "visual_inspection",
        "multimodal_fusion": "multimodal_fusion"
    }
)

# Visual Inspection to Multimodal Fusion

builder.add_edge(
    "visual_inspection",
    "multimodal_fusion"
)

# Multimodal Fusion to Policy & Resolution

builder.add_edge(
    "multimodal_fusion",
    "policy_resolution"
)

# Policy & Resolution to Decision Validation

builder.add_edge(
    "policy_resolution",
    "decision_validation"
)

# Decision Validation to Action Agent

builder.add_edge(
    "decision_validation",
    "action"
)

# Action Agent to Final Response

builder.add_edge(
    "action",
    "final_response"
)

# End workflow

builder.add_edge(
    "final_response",
    END
)


# ==========================================
# 13. COMPILE GRAPH
# ==========================================

aura_graph = builder.compile()


# ==========================================
# 14. RUN AURA
# ==========================================

def run_aura(complaint, image_path=None):

    initial_state = {
        "complaint": complaint,
        "image_path": image_path,
        "visual_inspection_result": None,
        "workflow_status": "STARTED"
    }

    result = aura_graph.invoke(initial_state)

    return result
