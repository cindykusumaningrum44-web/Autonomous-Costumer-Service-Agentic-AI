#!/usr/bin/env bash
# Deploy AURA ke Hugging Face Spaces (SDK: docker).
#
# Pakai:
#   scripts/deploy_hf_space.sh <username>/<nama-space>
#
# Prasyarat:
#   pip install -r requirements.txt      # menyediakan CLI `hf`
#   hf auth login                        # token dengan scope "write"
#
# Script ini idempoten: aman dijalankan ulang untuk update Space yang sama.

set -euo pipefail

SPACE_ID="${1:-}"

if [ -z "$SPACE_ID" ]; then
    echo "Usage: $0 <username>/<nama-space>" >&2
    exit 1
fi

if ! command -v hf >/dev/null 2>&1; then
    echo "CLI 'hf' tidak ditemukan. Jalankan: pip install -r requirements.txt" >&2
    exit 1
fi

if ! hf auth whoami 2>/dev/null | grep -q .; then
    echo "Belum login ke Hugging Face. Jalankan: hf auth login" >&2
    exit 1
fi

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# File/folder yang TIDAK boleh naik ke Space.
# .env dan secrets.toml wajib di sini: Space publik, token akan bocor.
EXCLUDES=(
    ".env"
    ".streamlit/secrets.toml"
    ".venv/*"
    "venv/*"
    "__pycache__/*"
    "*/__pycache__/*"
    "*.pyc"
    ".git/*"
    "datasets/*"
    "notebooks/*"
    "reports/*"
    "shots/*"
    "logs/*"
    "frontend/*"
    "database/aura_tickets.db"
    ".tmp_test/*"
)

EXCLUDE_ARGS=()
for pattern in "${EXCLUDES[@]}"; do
    EXCLUDE_ARGS+=(--exclude "$pattern")
done

echo "==> Membuat / memastikan Space '$SPACE_ID' ada (SDK docker)"
hf repos create "$SPACE_ID" --repo-type space --space_sdk docker --exist-ok 2>/dev/null \
    || hf repos create "$SPACE_ID" --repo-type space --space_sdk docker

echo "==> Upload kode"
hf upload "$SPACE_ID" . . \
    --repo-type space \
    --commit-message "Deploy AURA" \
    "${EXCLUDE_ARGS[@]}"

echo
echo "Selesai. Space: https://huggingface.co/spaces/$SPACE_ID"
echo
echo "Jangan lupa isi Secrets di: https://huggingface.co/spaces/$SPACE_ID/settings"
echo "  GROQ_API_KEY    (wajib)"
echo "  AURA_ADMIN_KEY  (wajib untuk halaman review)"
echo "  GROQ_MODEL      (opsional)"
echo "  VISION_MODEL    (opsional)"
echo
echo "Setelah secret disimpan, Space akan restart otomatis."
