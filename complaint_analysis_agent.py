
import json
import re

from tools.groq_client import generate_response


def complaint_analysis_agent(complaint, supervisor_result=None):
    """
    Menganalisis keluhan pelanggan secara lebih mendalam.
    Menghasilkan informasi terstruktur untuk Agent berikutnya.
    """

    supervisor_context = json.dumps(
        supervisor_result or {},
        ensure_ascii=False
    )

    prompt = f"""
You are the Complaint Analysis Agent of AURA,
an autonomous customer complaint resolution system.

Your task is to analyze the customer's complaint
and extract important information.

Return ONLY valid JSON. Do not include markdown.

Analyze these fields:

1. problem_summary:
   A short summary of the customer's problem.

2. product_or_service:
   The product or service involved.
   Use "Unknown" if not mentioned.

3. issue_type:
   The specific type of problem.

4. customer_request:
   What the customer wants to happen.
   Use "Not specified" if unclear.

5. facts:
   A list of facts explicitly stated by the customer.
   Do not invent information.

6. missing_information:
   A list of information needed to investigate the issue.
   Only include relevant missing details.

7. customer_sentiment:
   Choose one: POSITIVE, NEUTRAL, NEGATIVE, ANGRY.

8. analysis_confidence:
   Choose one: LOW, MEDIUM, HIGH.

Rules:
- Do not invent order IDs, dates, names, or product details.
- Separate stated facts from assumptions.
- If information is unavailable, use "Unknown".
- Keep the analysis concise and objective.
- Do not promise refunds, replacements, or other resolutions.

Supervisor analysis:
{supervisor_context}

Customer complaint:
{complaint}

Required JSON format:
{{
    "problem_summary": "",
    "product_or_service": "Unknown",
    "issue_type": "",
    "customer_request": "Not specified",
    "facts": [],
    "missing_information": [],
    "customer_sentiment": "NEGATIVE",
    "analysis_confidence": "MEDIUM"
}}
"""

    response = generate_response(prompt)

    try:
        match = re.search(r"\{.*\}", response, re.DOTALL)

        if not match:
            raise ValueError("JSON not found in model response.")

        result = json.loads(match.group())

        required_fields = [
            "problem_summary",
            "product_or_service",
            "issue_type",
            "customer_request",
            "facts",
            "missing_information",
            "customer_sentiment",
            "analysis_confidence"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(f"Missing field: {field}")

        if not isinstance(result["facts"], list):
            raise ValueError("Field 'facts' must be a list.")

        if not isinstance(result["missing_information"], list):
            raise ValueError(
                "Field 'missing_information' must be a list."
            )

        valid_sentiments = [
            "POSITIVE", "NEUTRAL", "NEGATIVE", "ANGRY"
        ]

        if result["customer_sentiment"] not in valid_sentiments:
            raise ValueError("Invalid customer_sentiment.")

        valid_confidence = ["LOW", "MEDIUM", "HIGH"]

        if result["analysis_confidence"] not in valid_confidence:
            raise ValueError("Invalid analysis_confidence.")

        return result

    except (json.JSONDecodeError, ValueError) as error:
        raise ValueError(
            f"Complaint Analysis Agent returned invalid output: {error}"
        ) from error
