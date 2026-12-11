
import json
import re

from tools.groq_client import generate_response


def supervisor_agent(complaint, has_image=False):
    """
    Menganalisis kebutuhan awal pelanggan
    dan menentukan Agent berikutnya.
    """

    prompt = f"""
You are the Supervisor Agent of AURA,
an autonomous customer complaint resolution system.

Analyze the customer complaint and return ONLY valid JSON.

Available complaint categories:
ACCOUNT, ORDER, REFUND, CONTACT, INVOICE,
PAYMENT, FEEDBACK, DELIVERY, SHIPPING,
SUBSCRIPTION, CANCEL, OTHER.

Determine:
1. complaint_category
2. priority: LOW, MEDIUM, HIGH, CRITICAL
3. needs_visual_inspection: true or false
4. next_agent: complaint_analysis or visual_inspection
5. reasoning: short explanation

Rules:
- Use visual_inspection if an image is available
  and visual evidence is relevant to the complaint.
- Otherwise use complaint_analysis.
- Do not invent facts not stated by the customer.
- CRITICAL is reserved for urgent situations involving
  serious safety or security risks.

Customer complaint:
{complaint}

Image attached: {has_image}

Required JSON format:
{{
    "complaint_category": "OTHER",
    "priority": "MEDIUM",
    "needs_visual_inspection": false,
    "next_agent": "complaint_analysis",
    "reasoning": "Short explanation"
}}
"""

    response = generate_response(prompt)

    try:
        # Extract JSON from the model response
        match = re.search(r"\{.*\}", response, re.DOTALL)

        if not match:
            raise ValueError("JSON not found in model response.")

        result = json.loads(match.group())

        required_fields = [
            "complaint_category",
            "priority",
            "needs_visual_inspection",
            "next_agent",
            "reasoning"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(f"Missing field: {field}")

        return result

    except (json.JSONDecodeError, ValueError) as error:
        raise ValueError(
            f"Supervisor Agent returned invalid output: {error}"
        ) from error
