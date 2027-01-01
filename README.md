---
title: AURA - Customer Complaint
emoji: 🤖
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 8501
pinned: false
url : https://autonomous-costumer-service-agentic-ai-gkjspa6xpug5fvmckknkxm.streamlit.app/
---

# AURA

Autonomous Universal Response Agent — sistem penanganan keluhan pelanggan
multimodal (teks + gambar).

## Arsitektur singkat

| Lapisan | File | Peran |
|---|---|---|
| UI deployment | `streamlit_app.py` | Aplikasi Streamlit, memanggil workflow langsung (tanpa HTTP) |
| REST API opsional | `app/main.py` | FastAPI untuk integrasi/backend |
| Orkestrasi | `orchestration/graph.py` | LangGraph: supervisor → analisis → fusi → kebijakan → validasi → aksi |
| Agen | `agents/` | 5 agen (supervisor, complaint analysis, visual inspection, policy resolution, response) |
| Tools | `tools/` | Groq client, ticket DB, decision validator, approval |
| Knowledge base | `database/chroma_db` | ChromaDB dari `knowledge_base/*.txt` |
| Konfigurasi | `config/settings.py` | Baca `st.secrets` lalu `.env` |

## 1. Jalankan lokal (Streamlit — target deployment)

```bash
# sekali saja
python -m pip install -r requirements.txt

# isi kredensial
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # atau pakai .env

# jalankan
python -m streamlit run streamlit_app.py --server.port 8501
```

Buka http://localhost:8501. Konfigurasi Streamlit ada di `.streamlit/config.toml`
(batas upload 5 MB, tema, headless).

## 2. Jalankan lokal (REST API, opsional)

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

- Swagger / **UI dokumentasi API**: http://127.0.0.1:8001/docs
- Skema OpenAPI mentah: http://127.0.0.1:8001/openapi.json
- Health check: http://127.0.0.1:8001/health
- Header admin: `X-Admin-Key: <AURA_ADMIN_KEY>`
- Smoke test end-to-end: `python -u -m scripts.test_api`

> **Port wajib sama dengan `AURA_API_URL` di `.env`.**
> `frontend/streamlit_app.py` (UI berbasis REST) membaca `AURA_API_URL`,
> jadi kalau uvicorn jalan di port berbeda, UI frontend akan gagal konek.
> Cek nilainya dengan `grep AURA_API_URL .env`.

## 3. Konfigurasi kredensial

Nilai dibaca dengan urutan: **`st.secrets` → `.env`**.

| Key | Wajib | Keterangan |
|---|---|---|
| `GROQ_API_KEY` | ya | API key Groq |
| `GROQ_MODEL` | tidak | default `openai/gpt-oss-20b` |
| `VISION_MODEL` | tidak | default `qwen/qwen3.8-27b` |
| `AURA_ADMIN_KEY` | ya untuk halaman review | kunci acak panjang |

`config/settings.py` sengaja tidak crash saat key kosong — UI menampilkan
status konfigurasi di sidebar sehingga penyebab error langsung kelihatan.

## 4. Deploy ke Hugging Face Spaces

Space ini memakai **SDK `docker`**, bukan SDK Streamlit. Sejak
2025-04-30 Hugging Face tidak lagi menyediakan Streamlit sebagai SDK bawaan,
sehingga app Streamlit dibuat lewat template Docker.

File yang dipakai:

| File | Peran |
|---|---|
| `Dockerfile` | Install `requirements-space.txt`, jalankan Streamlit di `0.0.0.0:8501` |
| `requirements-space.txt` | Versi ringkas `requirements.txt` (tanpa dependency scripts/notebooks) |
| `.dockerignore` | Mengeluarkan `.env`, `secrets.toml`, `.venv`, `datasets/`, `frontend/` |
| YAML di atas `README.md` | `sdk: docker` + `app_port: 8501` |

### Langkah deploy

1. Buat Space baru → **SDK: Docker** → hardware **CPU basic** (gratis) sudah cukup.
2. Push repo ini ke Space tersebut:

   ```bash
   git remote add space https://huggingface.co/spaces/<username>/<nama-space>
   git push space main       # atau: hf upload <username>/<nama-space> . --repo-type=space
   ```

3. Buka **Space → Settings → Variables and secrets**, lalu tambahkan sebagai
   **Secret** (bukan Variable, karena ini kredensial):

   | Name | Value |
   |---|---|
   | `GROQ_API_KEY` | API key Groq |
   | `AURA_ADMIN_KEY` | kunci acak panjang untuk halaman review |
   | `GROQ_MODEL` | opsional, default `openai/gpt-oss-20b` |
   | `VISION_MODEL` | opsional, default `qwen/qwen3.8-27b` |

   Secret HF Spaces di-inject sebagai **environment variable**, dan
   `config/settings.py` sudah membaca `os.getenv`, jadi tidak perlu file
   `.env` atau `secrets.toml` di dalam image.

4. Tunggu build selesai, lalu buka tab **App**.

### Kenapa `app_port: 8501` wajib

Port bawaan Space Docker adalah **7860**, sedangkan Streamlit memakai **8501**.
Tanpa `app_port: 8501` di YAML `README.md`, container jalan tapi halaman tetap
503 / "Preparing Space".

### Kenapa `.streamlit/config.toml` tidak diubah

`config.toml` berisi `address = "127.0.0.1"` yang benar untuk lokal, tapi salah
untuk container. Daripada mengubahnya, `Dockerfile` menimpanya lewat flag CMD
`--server.address=0.0.0.0` (flag command line menang atas `config.toml`),
sehingga lokal dan Space tetap jalan dari config yang sama. Port tetap 8501 di
keduanya.

### Catatan khusus HF Spaces

- **Tiket disimpan di PostgreSQL (Supabase)**, jadi tetap ada setelah Space
  restart/redeploy. Wajib mengisi secret `DATABASE_URL` di Space; tanpa itu
  aplikasi akan menolak jalan (lihat bagian Database di bawah).
- **`database/chroma_db` sengaja ikut ter-commit** (±550 KB) supaya Policy &
  Resolution Agent tidak perlu membangun ulang vector store saat boot. Kalau
  folder itu tidak ada, `knowledge_base_bootstrap.py` akan membuatnya otomatis
tapi butuh unduh model embedding ±90 MB pada request pertama.
- **Cold start** Space gratis yang menganggur akan tidur; request pertama
  setelah bangun terasa lambat (muat model + ChromaDB).
- **Build pertama** bisa 5–15 menit karena `torch` + `sentence-transformers`.
  Jangan mengubah `requirements-space.txt` tanpa alasan — layer `pip install`
  akan ter-cache selama file itu tidak berubah.

## 5. Deploy ke Streamlit Community Cloud

1. Commit & push repo ke GitHub. `.env` dan `.streamlit/secrets.toml` sudah
   di-`.gitignore`, jadi jangan dipaksa ikut.
2. https://share.streamlit.io → **New app** → pilih repo/branch.
3. **Main file path**: `streamlit_app.py`
4. **Advanced settings → Python version**: 3.11 atau 3.12.
5. **Secrets**: tempel isi `.streamlit/secrets.toml.example` yang sudah diisi
   (`GROQ_API_KEY`, `GROQ_MODEL`, `VISION_MODEL`, `AURA_ADMIN_KEY`).
6. Deploy.

### Catatan deploy

- **Knowledge base**: bila `database/chroma_db` tidak ikut ter-commit,
  `orchestration/knowledge_base_bootstrap.py` akan membangunnya otomatis
  dari `knowledge_base/*.txt` saat pertama kali dipakai (butuh unduh model
  embedding `all-MiniLM-L6-v2` ±90 MB).
- **PyTorch**: `requirements.txt` memakai index CPU-only. Jangan hapus baris
  `--extra-index-url` karena wheel CUDA (±2 GB) membuat build gagal.
- **Database tiket**: PostgreSQL di Supabase, alamatnya dari secret
  `DATABASE_URL` (format `postgresql://<user>.<ref>:<password>@aws-N-<region>.pooler.supabase.com:5432/postgres?sslmode=require`). Karena
  database di luar container, tiket tidak hilang saat reboot/redeploy.
  Jangan tempel `DATABASE_URL` ke file yang ter-commit — pakai
  `.streamlit/secrets.toml` (lokal) atau menu Secrets (deploy).
- **Upload**: batas 5 MB, hanya JPG/PNG, divalidasi ulang dengan Pillow.

## 6. Script bantu

```bash
python -u -m scripts.build_knowledge_base   # bangun ulang ChromaDB
python -u -m scripts.test_workflow          # uji graph end-to-end via terminal
python -u -m scripts.test_api               # smoke test REST API
python -u -m scripts.check_db               # cek koneksi DATABASE_URL
python -u -m scripts.migrate_sqlite_to_postgres  # salin tiket SQLite lama
```

## 7. Database (PostgreSQL / Supabase)

Tiket dan riwayat approval disimpan di PostgreSQL. Konfigurasi hanya lewat
env var / secret:

| Nama | Wajib | Isi |
|---|---|---|
| `DATABASE_URL` | ya | connection string Postgres (pakai **Session pooler**, port 5432) |
| `AURA_DB_SCHEMA` | tidak | schema khusus; dipakai test supaya tabel asli tidak tersentuh |

Role database sengaja bukan `postgres` (least privilege). Di SQL Editor Supabase:

```sql
CREATE ROLE aura_app WITH LOGIN PASSWORD '<password-kuat>';
GRANT USAGE, CREATE ON SCHEMA public TO aura_app;
GRANT CREATE ON DATABASE postgres TO aura_app;   -- dipakai isolasi schema test
```

Tabel dibuat otomatis oleh `init_db()` dari `database/schema.sql` saat aplikasi
pertama kali menyentuh database. Verifikasi koneksi: `python -u -m scripts.check_db`.

### Siklus tiket

AURA membedakan tiga hal yang sering dianggap sama:

| Tahap | Disimpan di | Arti |
|---|---|---|
| Rekomendasi | `tickets.resolution_recommendation` | usulan agen |
| Disetujui | `approval_history` | manusia mengizinkan |
| Dikerjakan | `business_actions` (status `EXECUTED`) | tindakan benar-benar terjadi |

Tiket hanya boleh `RESOLVED` kalau sudah ada `business_actions` berstatus
`EXECUTED`. AURA tidak terhubung ke payment gateway; operator yang menandai
tindakan selesai lewat UI.

## 8. Evaluasi kualitas

30 kasus buatan berlabel (`datasets/evaluation/eval_cases.json`) dan 33 kasus
dari dataset keluhan Bitext (`eval_cases_bitext.json`, lihat
`scripts/build_eval_cases.py`).

```bash
python -m scripts.evaluate_quality --limit 5         # coba cepat
python -m scripts.evaluate_quality --resume          # lanjutkan yang belum
python -m scripts.evaluate_quality --cases datasets/evaluation/eval_cases_bitext.json
```

Evaluator membuat schema Postgres sementara lalu men-drop-nya, jadi tabel asli
tidak kemasukan tiket uji. Hasil ditulis ke `reports/eval_report.json` dan
`reports/eval_report.md`.

**Baseline** (model `openai/gpt-oss-20b`, 30 kasus): akurasi kategori 70,4%,
ketepatan gate persetujuan 70,6%, kasus mendesak terdeteksi 50%, latensi
rata-rata 19,9 s. Kuota Groq gratis 100 request/hari, sedangkan satu kasus
memakai ~3 request, jadi evaluasi dicicil dengan `--resume`.

## 9. Keterbatasan yang diketahui

- **Kategori tumpang tindih.** Dataset sumber membedakan SHIPPING (ubah alamat,
pelacakan) dan DELIVERY (metode pengiriman) dengan tipis; 6 dari 27 kasus
tertukar di situ.
- **Gate persetujuan hampir selalu `true`.** `decision_validator` memaksa
`human_review = True` untuk prioritas HIGH/CRITICAL, sehingga tiket biasa pun
masuk antrean review. Konsekuensinya metrik gate belum banyak membedakan.
- **`escalation_reason` bukan sinyal eskalasi.** Field itu ikut terisi setiap
kali butuh otorisasi manusia. Karena itu eskalasi diukur dari naiknya prioritas
ke HIGH/CRITICAL.
- **Model bisa mengembalikan JSON tidak lengkap.** Ditangani dengan nilai
konservatif (`tools/result_fallback.py`): tiket otomatis minta peninjauan
manusia, bukan ditebak.
- **Belum ada autentikasi per pengguna.** Halaman review memakai satu kunci
admin bersama (`AURA_ADMIN_KEY`), belum ada akun dan peran.
- **Belum ada integrasi tindakan bisnis.** Refund/pengganti dicatat manual oleh
operator.
