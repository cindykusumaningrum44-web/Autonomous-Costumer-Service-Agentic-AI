
from typing import Optional, Dict, Any
from typing_extensions import TypedDict


class AURAState(TypedDict, total=False):

    # Customer input
    complaint: str
    image_path: Optional[str]

    # Supervisor Agent
    supervisor_result: Dict[str, Any]

    # Complaint Analysis Agent
    analysis_result: Dict[str, Any]

    # Visual Inspection Agent
    visual_inspection_result: Optional[Dict[str, Any]]

    # Advanced Multimodal Fusion
    fusion_result: Dict[str, Any]

    # Policy & Resolution Agent
    resolution_result: Dict[str, Any]

    # Decision Validation
    validation_result: Dict[str, Any]

    # Action Agent
    action_result: Dict[str, Any]

    # Final output
    final_response: Dict[str, Any]

    # Workflow status
    workflow_status: str