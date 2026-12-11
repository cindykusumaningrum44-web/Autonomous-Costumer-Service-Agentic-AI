
from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma


# ==========================================
# 1. PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

POLICY_FILE = BASE_DIR / "knowledge_base" / "customer_policy.txt"

VECTOR_DB_DIR = BASE_DIR / "database" / "chroma_db"


# ==========================================
# 2. LOAD POLICY DOCUMENT
# ==========================================

print("=" * 60)
print("AURA - KNOWLEDGE BASE BUILDER")
print("=" * 60)

print("\n[1] Loading policy document...")

if not POLICY_FILE.exists():
    raise FileNotFoundError(
        f"Policy document not found: {POLICY_FILE}"
    )

loader = TextLoader(
    str(POLICY_FILE),
    encoding="utf-8"
)

documents = loader.load()

print(f"Document loaded: {len(documents)}")


# ==========================================
# 3. SPLIT DOCUMENT INTO CHUNKS
# ==========================================

print("\n[2] Splitting document...")

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=700,
    chunk_overlap=100
)

chunks = text_splitter.split_documents(documents)

print(f"Total chunks: {len(chunks)}")


# ==========================================
# 4. CREATE EMBEDDINGS
# ==========================================

print("\n[3] Loading embedding model...")

embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

print("Embedding model loaded.")


# ==========================================
# 5. STORE DOCUMENTS IN CHROMADB
# ==========================================

print("\n[4] Saving documents to ChromaDB...")

vector_db = Chroma.from_documents(
    documents=chunks,
    embedding=embedding_model,
    collection_name="aura_customer_policies",
    persist_directory=str(VECTOR_DB_DIR)
)

print(f"Vector database saved at: {VECTOR_DB_DIR}")


# ==========================================
# 6. VERIFY DATABASE
# ==========================================

print("\n[5] Verifying knowledge base...")

retrieved_docs = vector_db.similarity_search(
    "What should happen when a customer receives a damaged product?",
    k=2
)

for index, document in enumerate(retrieved_docs, start=1):
    print(f"\nRetrieved Document {index}:")
    print(document.page_content[:500])

print("\nKNOWLEDGE BASE BUILD SUCCESSFUL!")
