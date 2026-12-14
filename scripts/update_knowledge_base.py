
import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings


BASE_DIR = Path(__file__).resolve().parent.parent

POLICY_PATH = (
    BASE_DIR / "knowledge_base" / "extended_policy.txt"
)

CHROMA_PATH = BASE_DIR / "database" / "chroma_db"

COLLECTION_NAME = "aura_customer_policies"


def update_knowledge_base():

    print("=" * 60)
    print("AURA - KNOWLEDGE BASE UPDATE")
    print("=" * 60)

    # 1. Validate policy file

    print("\n[1] Loading extended customer policies...")

    if not POLICY_PATH.is_file():
        raise FileNotFoundError(
            f"Policy file not found: {POLICY_PATH}"
        )

    content = POLICY_PATH.read_text(
        encoding="utf-8-sig"
    ).strip()

    print("File location:", POLICY_PATH)
    print("Total characters:", len(content))

    if not content:
        raise ValueError(
            "extended_policy.txt is empty. "
            "Please add the policy content and save the file."
        )

    # 2. Extract policy sections

    print("\n[2] Extracting policy sections...")

    pattern = r"^[ \t]*={3,}[ \t]*(.+?)[ \t]*={3,}[ \t]*$"

    matches = list(
        re.finditer(
            pattern,
            content,
            re.MULTILINE
        )
    )

    documents = []
    document_ids = []

    for index, match in enumerate(matches):

        title = match.group(1).strip()

        start = match.end()

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(content)
        )

        body = content[start:end].strip()

        if not body:
            continue

        document = Document(
            page_content=f"{title}\n\n{body}",
            metadata={
                "source": "extended_policy.txt",
                "policy_title": title,
                "policy_type": "SIMULATED"
            }
        )

        documents.append(document)

        policy_id = (
            "extended_" +
            re.sub(
                r"[^a-z0-9]+",
                "_",
                title.lower()
            ).strip("_")
        )

        document_ids.append(policy_id)

        print("Policy detected:", title)

    if not documents:
        raise ValueError(
            "No valid policy sections found. "
            "Use headings such as "
            "=== FOOD QUALITY AND SAFETY POLICY ==="
        )

    print("\nTotal policies detected:", len(documents))

    # 3. Load embedding model

    print("\n[3] Loading embedding model...")

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={
            "normalize_embeddings": True
        }
    )

    # 4. Connect to existing ChromaDB

    print("\n[4] Connecting to ChromaDB...")

    vector_db = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=str(CHROMA_PATH),
        embedding_function=embeddings
    )

    before_count = len(vector_db.get()["ids"])

    print("Existing documents:", before_count)

    if before_count == 0:
        raise RuntimeError(
            "Existing knowledge base is empty."
        )

    # 5. Update knowledge base

    print("\n[5] Updating knowledge base...")

    vector_db.add_documents(
        documents=documents,
        ids=document_ids
    )

    after_count = len(vector_db.get()["ids"])

    print("Documents before update:", before_count)
    print("Documents after update:", after_count)

    # 6. Verify retrieval

    print("\n[6] Testing food safety retrieval...")

    results = vector_db.similarity_search(
        "Customer received spoiled stale rice "
        "and unsafe contaminated food",
        k=4
    )

    food_policy_found = False

    for index, result in enumerate(results, start=1):

        title = result.metadata.get(
            "policy_title",
            "Original Policy"
        )

        print(f"\nResult {index}: {title}")
        print(result.page_content)

        if title == "FOOD QUALITY AND SAFETY POLICY":
            food_policy_found = True

    if not food_policy_found:
        raise RuntimeError(
            "Food safety policy was not retrieved."
        )

    print("\nFood safety retrieval: SUCCESS")

    print("\n" + "=" * 60)
    print("KNOWLEDGE BASE UPDATE SUCCESSFUL!")
    print("=" * 60)


if __name__ == "__main__":
    update_knowledge_base()