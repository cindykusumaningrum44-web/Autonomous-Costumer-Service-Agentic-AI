# AURA - image Docker untuk Hugging Face Spaces (SDK: docker).
#
# Catatan penting:
# - HF Spaces memakai port bawaan 7860 untuk Space Docker. App ini jalan di
#   8501, jadi `app_port: 8501` WAJIB diisi di README.md bagian YAML.
# - Server di-bind ke 0.0.0.0 lewat flag CMD (bukan lewat .streamlit/config.toml)
#   supaya file config itu tetap memakai 127.0.0.1 untuk development lokal.
# - Flag command line menang atas config.toml, jadi dua-duanya bisa hidup
#   berdampingan tanpa saling menimpa.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DEBIAN_FRONTEND=noninteractive

# curl  -> HEALTHCHECK
# build-essential -> jaga-jaga bila ada dependency yang perlu compile
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# HF Spaces menjalankan container sebagai user non-root (UID 1000).
RUN useradd -m -u 1000 user

USER user

ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    HF_HOME=/home/user/.cache/huggingface

WORKDIR $HOME/app

# Dependency di-copy lebih dulu supaya layer cache tetap terpakai
# setiap kali hanya kode aplikasi yang berubah.
COPY --chown=user requirements-space.txt ./

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements-space.txt

# Sisa kode aplikasi
COPY --chown=user . .

EXPOSE 8501

# Streamlit menyediakan endpoint health khusus; dipakai HF untuk
# menentukan Space sudah siap atau belum.
HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

CMD ["streamlit", "run", "streamlit_app.py", \
     "--server.address=0.0.0.0", \
     "--server.port=8501", \
     "--server.headless=true"]
