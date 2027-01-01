
import json
import time

import httpx
from groq import Groq, RateLimitError

from config.settings import GROQ_MODEL, require_setting

_client = None

# Jeda (detik) sebelum mengulang saat Groq membalas 429.
RATE_LIMIT_DELAYS = (5, 15, 30)


def _create_with_retry(client, params):
    """Panggil API; kalau kena rate limit, tunggu lalu coba lagi."""

    for index, delay in enumerate(RATE_LIMIT_DELAYS):

        try:

            return client.chat.completions.create(**params)

        except RateLimitError:

            if index == len(RATE_LIMIT_DELAYS) - 1:

                raise

            print(
                f"[GROQ] Kena rate limit, menunggu {delay}s...",
                flush=True
            )

            time.sleep(delay)


def get_client():
    """Buat Groq client sekali saja, saat benar-benar dipakai."""

    global _client

    if _client is None:

        api_key = require_setting(
            "GROQ_API_KEY",
            "Isi di .env (lokal) atau di st.secrets (Streamlit)."
        )

        _client = Groq(
            api_key=api_key,
            timeout=httpx.Timeout(60.0, connect=30.0),
            max_retries=2
        )

    return _client


def generate_response(prompt, json_mode=True):

    client = get_client()

    for attempt in range(2):

        print(
            f"[GROQ] Generating response - Attempt {attempt + 1}/2",
            flush=True
        )

        params = {
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are AURA, an autonomous "
                        "customer complaint response assistant."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.2,
            "max_completion_tokens": (
                2048 if attempt == 0 else 4096
            )
        }

        model = GROQ_MODEL or "openai/gpt-oss-20b"

        params["model"] = model

        if model.startswith("openai/gpt-oss-"):
            params["reasoning_effort"] = "low"
            params["reasoning_format"] = "hidden"

        if json_mode:
            params["response_format"] = {
                "type": "json_object"
            }

            params["messages"][1]["content"] += (
                "\nReturn only a valid JSON object. "
                "Do not include Markdown formatting."
            )

        response = _create_with_retry(client, params)

        choice = response.choices[0]
        content = choice.message.content or ""

        print(
            "[GROQ] Finish reason:",
            choice.finish_reason,
            flush=True
        )

        print(
            "[GROQ] Response length:",
            len(content),
            flush=True
        )

        if choice.finish_reason == "length":
            print("[GROQ] Output truncated. Retrying...")
            continue

        if not content.strip():
            print("[GROQ] Empty response. Retrying...")
            continue

        if json_mode:
            try:
                parsed = json.loads(content)

                if not isinstance(parsed, dict):
                    raise ValueError("Expected JSON object.")

                print("[GROQ] JSON validation successful.")

            except ValueError:
                print("[GROQ] Invalid JSON. Retrying...")
                continue

        return content

    raise ValueError(
        "Groq failed to generate a complete valid response."
    )
