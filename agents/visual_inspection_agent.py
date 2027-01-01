
import base64
import json
import mimetypes
import os
import time

from groq import Groq

from config.settings import VISION_MODEL, require_setting

_client = None


def get_client():
    """Buat Groq client sekali saja, saat benar-benar dipakai."""

    global _client

    if _client is None:

        api_key = require_setting(
            "GROQ_API_KEY",
            "Dibutuhkan untuk analisis gambar."
        )

        _client = Groq(api_key=api_key)

    return _client


def visual_inspection_agent(image_path, complaint):
    """
    Menganalisis gambar pelanggan berdasarkan keluhan
    menggunakan model vision dari Groq.
    """

    if not os.path.isfile(image_path):
        raise FileNotFoundError(
            f"Gambar tidak ditemukan: {image_path}"
        )

    mime_type, _ = mimetypes.guess_type(image_path)

    if not mime_type or not mime_type.startswith("image/"):
        raise ValueError("File yang diberikan bukan gambar.")

    with open(image_path, "rb") as image_file:
        image_data = base64.b64encode(
            image_file.read()
        ).decode("utf-8")

    image_url = f"data:{mime_type};base64,{image_data}"

    prompt = f"""
You are the Visual Inspection Agent of AURA,
an autonomous customer complaint resolution system.

Analyze the attached customer image in relation
to the customer's complaint.

Customer complaint:
{complaint}

Return ONLY valid JSON with these fields:

{{
    "visible_objects": [],
    "visible_damage": [],
    "visual_evidence": [],
    "image_quality": "GOOD",
    "issue_match": "MATCH",
    "additional_observations": [],
    "inspection_confidence": "MEDIUM"
}}

Rules:
- Describe only what is visibly observable.
- Do not invent damage or product details.
- Do not assume the cause of the damage.
- If damage cannot be identified, state that clearly.
- Do not promise refunds or replacements.
- Use MATCH, PARTIAL_MATCH, or NO_MATCH
  for issue_match.
- Use GOOD, FAIR, or POOR for image_quality.
- Use LOW, MEDIUM, or HIGH for inspection_confidence.
"""

    # Model vision punya rate limit sendiri dan lebih sering gagal
    # daripada model teks (429 / timeout / output kosong), jadi dicoba
    # dua kali sebelum menyerah.
    last_error = None

    for attempt in range(2):

        print(
            f"[VISION] Analisis gambar - percobaan {attempt + 1}/2",
            flush=True
        )

        try:

            response = get_client().chat.completions.create(
                model=VISION_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_url
                                }
                            }
                        ]
                    }
                ],
                response_format={"type": "json_object"},
                max_completion_tokens=1024
            )

        except Exception as error:

            last_error = error

            print(
                "[VISION] Permintaan gagal:",
                type(error).__name__,
                str(error)[:200],
                flush=True
            )

            if attempt == 0:

                time.sleep(2)

                continue

            break

        content = response.choices[0].message.content or ""

        print(
            "[VISION] Panjang respons:",
            len(content),
            flush=True
        )

        if not content.strip():

            last_error = ValueError("Respons vision kosong.")

            continue

        try:

            result = json.loads(content)

            if not isinstance(result, dict):

                raise ValueError("Respons vision bukan objek JSON.")

            return result

        except ValueError as error:

            last_error = error

            continue

    raise ValueError(
        "Analisis gambar gagal setelah 2 percobaan: "
        f"{type(last_error).__name__}: {last_error}"
    )
