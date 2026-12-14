"""
Konfigurasi terpusat AURA.

Sumber nilai, berurutan:
1. st.secrets      -> dipakai saat deploy di Streamlit (Community Cloud / Server)
2. environment     -> dibaca dari .env saat development lokal

Modul ini TIDAK langsung error saat key belum diisi, supaya aplikasi tetap
bisa start dan menampilkan pesan yang jelas ke pengguna. Gunakan
require_setting() di tempat yang benar-benar butuh nilainya.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

ENV_FILE = BASE_DIR / ".env"

# .env hanya ada saat development lokal.
if ENV_FILE.is_file():
    load_dotenv(ENV_FILE)


DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"

DEFAULT_VISION_MODEL = "qwen/qwen3.8-27b"


class MissingConfigError(RuntimeError):
    """Konfigurasi wajib belum tersedia."""


def _from_streamlit_secrets(name):
    """Ambil nilai dari st.secrets bila sedang berjalan di Streamlit."""

    try:

        import streamlit as st

        value = st.secrets[name]

    except Exception:

        return None

    if isinstance(value, str):

        value = value.strip()

        return value or None

    return value


def get_setting(name, default=None):
    """Cari nilai dari st.secrets lalu environment variable."""

    value = _from_streamlit_secrets(name)

    if value is not None:

        return value

    value = os.getenv(name)

    if value is not None and str(value).strip():

        return str(value).strip()

    return default


def require_setting(name, hint=""):
    """Ambil nilai wajib; kalau kosong, lempar error yang mudah dibaca."""

    value = get_setting(name)

    if not value:

        message = f"{name} belum dikonfigurasi."

        if hint:

            message += f" {hint}"

        raise MissingConfigError(message)

    return value


# ==========================================
# NILAI KONFIGURASI
# ==========================================

GROQ_API_KEY = get_setting("GROQ_API_KEY")

GROQ_MODEL = get_setting("GROQ_MODEL", DEFAULT_GROQ_MODEL)

VISION_MODEL = get_setting("VISION_MODEL", DEFAULT_VISION_MODEL)

AURA_ADMIN_KEY = get_setting("AURA_ADMIN_KEY")


def describe_config():
    """Ringkasan status konfigurasi untuk ditampilkan di UI."""

    return {
        "groq_api_key": bool(GROQ_API_KEY),
        "groq_model": GROQ_MODEL,
        "vision_model": VISION_MODEL,
        "admin_key": bool(AURA_ADMIN_KEY)
    }
