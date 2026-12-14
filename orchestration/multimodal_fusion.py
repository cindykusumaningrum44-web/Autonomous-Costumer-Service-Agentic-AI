
def fuse_multimodal_data(
    text_result,
    visual_result=None
):

    text_result = text_result or {}

    fusion_result = {
        "modality": "TEXT_ONLY",
        "text_analysis": text_result,
        "visual_analysis": visual_result,
        "image_inspected": False,
        "evidence_alignment": "NOT_AVAILABLE",
        "fusion_confidence": "LOW",
        "additional_evidence_required": False,
        "human_review_required": False,
        "fusion_notes": []
    }

    text_confidence = str(
        text_result.get("analysis_confidence", "LOW")
    ).upper()

    if text_confidence not in ("LOW", "MEDIUM", "HIGH"):
        text_confidence = "LOW"

    # Text-only processing
    if not visual_result:

        fusion_result["fusion_confidence"] = text_confidence

        fusion_result["fusion_notes"].append(
            "Complaint analyzed using textual information only."
        )

        return fusion_result

    # Text and image processing
    fusion_result["modality"] = "TEXT_IMAGE"
    fusion_result["image_inspected"] = True

    alignment = str(
        visual_result.get("issue_match", "UNKNOWN")
    ).upper()

    image_quality = str(
        visual_result.get("image_quality", "UNKNOWN")
    ).upper()

    visual_confidence = str(
        visual_result.get("inspection_confidence", "LOW")
    ).upper()

    fusion_result["evidence_alignment"] = alignment

    # Evaluate consistency of evidence
    if alignment == "MATCH":

        fusion_result["fusion_notes"].append(
            "Visual evidence appears consistent with "
            "the customer complaint."
        )

        if (
            image_quality == "GOOD"
            and visual_confidence == "HIGH"
            and text_confidence == "HIGH"
        ):
            fusion_result["fusion_confidence"] = "HIGH"
        else:
            fusion_result["fusion_confidence"] = "MEDIUM"

    elif alignment == "PARTIAL_MATCH":

        fusion_result["fusion_confidence"] = "MEDIUM"
        fusion_result["additional_evidence_required"] = True

        fusion_result["fusion_notes"].append(
            "Visual evidence only partially supports "
            "the complaint."
        )

    elif alignment == "NO_MATCH":

        fusion_result["fusion_confidence"] = "LOW"
        fusion_result["additional_evidence_required"] = True
        fusion_result["human_review_required"] = True

        fusion_result["fusion_notes"].append(
            "Text and visual evidence appear inconsistent. "
            "Human review is recommended."
        )

    else:

        fusion_result["evidence_alignment"] = "UNKNOWN"
        fusion_result["fusion_confidence"] = "LOW"
        fusion_result["additional_evidence_required"] = True
        fusion_result["human_review_required"] = True

    # Evaluate evidence quality
    if (
        image_quality not in ("GOOD", "FAIR")
        or visual_confidence not in ("MEDIUM", "HIGH")
    ):

        fusion_result["fusion_confidence"] = "LOW"
        fusion_result["additional_evidence_required"] = True
        fusion_result["human_review_required"] = True

        fusion_result["fusion_notes"].append(
            "Image quality or inspection confidence "
            "is insufficient."
        )

    if text_confidence == "LOW":
        fusion_result["fusion_confidence"] = "LOW"

    fusion_result["fusion_notes"].append(
        "Visual consistency does not independently "
        "prove the customer claim."
    )

    return fusion_result
