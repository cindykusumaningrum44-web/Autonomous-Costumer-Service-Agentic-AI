"""
Bootstrap knowledge base untuk deployment.

Di lokal, ChromaDB biasanya sudah dibangun manual lewat
scripts/build_knowledge_base.py. Saat deploy (misalnya Streamlit Cloud),
folder database/chroma_db bisa tidak ikut ter-commit, sehingga aplikasi
akan gagal di Policy & Resolution Agent. Fungsi di sini membangunnya
otomatis dari knowledge_base/*.txt bila belum ada.
"""

from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import TextLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).resolve().parent.parent

KNOWLEDGE_BASE_DIR = BASE_DIR / "knowledge_base"

VECTOR_DB_DIR = BASE_DIR / "database" / "chroma_db"

COLLECTION_NAME = "aura_customer_policies"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def is_ready():
    """Cek apakah file ChromaDB sudah ada."""

    return (VECTOR_DB_DIR / "chroma.sqlite3").is_file()


def ensure_knowledge_base(force=False):
    """
    Bangun vector database bila belum tersedia.

    Mengembalikan True jika database baru saja dibangun,
    False jika sudah ada dan tidak perlu apa-apa.
    """

    if is_ready() and not force:

        return False

    policy_files = sorted(
        path
        for path in KNOWLEDGE_BASE_DIR.glob("*.txt")
        if path.is_file() and path.stat().st_size > 0
    )

    if not policy_files:

        raise FileNotFoundError(
            "Tidak ada dokumen kebijakan di "
            f"{KNOWLEDGE_BASE_DIR}. Tambahkan minimal satu file .txt."
        )

    documents = []

    for path in policy_files:

        loaded = TextLoader(
            str(path),
            encoding="utf-8"
        ).load()

        for document in loaded:

            document.metadata["source"] = path.name

        documents.extend(loaded)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=100
    )

    chunks = splitter.split_documents(documents)

    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )

    VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)

    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=str(VECTOR_DB_DIR)
    )

    return True
