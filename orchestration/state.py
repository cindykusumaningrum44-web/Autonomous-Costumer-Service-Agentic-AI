
from typing import Any, Dict, Optional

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

    # Diisi bila agen visual gagal; workflow tetap lanjut mode teks.
    visual_inspection_error: Optional[str]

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
