"""Populate the Chroma collection used by the Langflow retriever.

Defaults match README section 5 / langflow/workflow.json:
  knowledge/*.txt -> RecursiveCharacterTextSplitter(700, 100)
  -> HuggingFaceEmbeddings(sentence-transformers/all-MiniLM-L6-v2)
  -> Chroma collection "kubernetes-support" persisted in chroma_db/

Run inside the container (paths auto-detected):
  docker cp scripts/ingest.py imesh-kubernetes-support:/app/ingest.py
  docker exec imesh-kubernetes-support python3 /app/ingest.py
Or on the host with requirements.txt installed:  python scripts/ingest.py
Re-running deletes the existing collection first, so chunks never duplicate.
"""

import os
from pathlib import Path

COLLECTION = os.environ.get("COLLECTION_NAME", "kubernetes-support")
EMBEDDING_MODEL = os.environ.get(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "700"))
CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", "100"))


def resolve_paths():
    """Container layout (/app/knowledge, /app/chroma_db) or host layout."""
    if Path("/app/knowledge").is_dir():
        return Path("/app/knowledge"), Path(
            os.environ.get("CHROMA_PERSIST_DIR", "/app/chroma_db")
        )
    root = Path(__file__).resolve().parent
    if root.name == "scripts":
        root = root.parent
    return Path(os.environ.get("KNOWLEDGE_DIR", root / "knowledge")), Path(
        os.environ.get("CHROMA_PERSIST_DIR", root / "chroma_db")
    )


def main():
    from langchain_chroma import Chroma
    from langchain_core.documents import Document
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    knowledge_dir, persist_dir = resolve_paths()
    files = sorted(knowledge_dir.glob("*.txt"))
    if not files:
        raise SystemExit(f"No .txt files found in {knowledge_dir}")

    docs = []
    for path in files:
        docs.append(
            Document(
                page_content=path.read_text(encoding="utf-8"),
                metadata={"source": path.name},
            )
        )
        print(f"loaded {path.name}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    splits = splitter.split_documents(docs)
    print(f"{len(files)} files -> {len(splits)} chunks")

    print(f"embedding with {EMBEDDING_MODEL} (first run downloads the model)...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    persist_dir.mkdir(parents=True, exist_ok=True)
    vectorstore = Chroma(
        embedding_function=embeddings,
        collection_name=COLLECTION,
        persist_directory=str(persist_dir),
    )
    try:
        # reset_collection() deletes + re-creates the collection; a plain
        # delete_collection() leaves it uninitialized in langchain-chroma>=1.0.
        vectorstore.reset_collection()
        print(f"reset collection {COLLECTION!r} (idempotent re-run)")
    except Exception:
        print(f"no existing collection {COLLECTION!r} to reset")

    vectorstore.add_documents(splits)
    print(f"collection {COLLECTION!r} count: {vectorstore._collection.count()}")

    for query in (
        "What is a Kubernetes Pod, and why can it contain more than one container?",
        "A Pod is stuck in Pending. What should I check first?",
    ):
        hits = vectorstore.similarity_search(query, k=1)
        if hits:
            print(f"\nQ: {query}\nTop hit [{hits[0].metadata.get('source')}]: "
                  f"{hits[0].page_content[:200]!r}")
        else:
            print(f"\nQ: {query}\nTop hit: NONE")


if __name__ == "__main__":
    main()
