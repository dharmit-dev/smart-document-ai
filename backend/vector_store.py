import chromadb
from google import genai
from google.genai import types
from typing import List, Dict, Any
from backend.config import settings

chroma_client = chromadb.PersistentClient(path=settings.chroma_persist_dir)


def _get_genai_client() -> genai.Client:
    settings.validate_api_key()
    return genai.Client(api_key=settings.gemini_api_key)


def get_collection():
    return chroma_client.get_or_create_collection(
        name=settings.collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def embed_texts(
    texts: List[str], task_type: str = "RETRIEVAL_DOCUMENT"
) -> List[List[float]]:
    """Generate dense vector embeddings using Gemini embedding model in batches."""
    client = _get_genai_client()
    embeddings: List[List[float]] = []

    for i in range(0, len(texts), 100):
        batch = texts[i : i + 100]
        response = client.models.embed_content(
            model=settings.embedding_model,
            contents=batch,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        embeddings.extend([e.values for e in response.embeddings])

    return embeddings


def add_document_chunks(chunks: List[Dict[str, Any]]) -> int:
    if not chunks:
        return 0

    collection = get_collection()
    texts = [c["text"] for c in chunks]
    ids = [c["id"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]
    vectors = embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")

    collection.upsert(
        ids=ids,
        embeddings=vectors,
        documents=texts,
        metadatas=metadatas,
    )
    return len(chunks)


def list_indexed_documents() -> List[str]:
    collection = get_collection()
    if collection.count() == 0:
        return []
    data = collection.get(include=["metadatas"])
    sources = {
        meta["source"]
        for meta in data.get("metadatas", [])
        if meta and "source" in meta
    }
    return sorted(list(sources))


def get_documents_summary() -> List[Dict[str, Any]]:
    """Return compact per-document metadata for document-level questions."""
    collection = get_collection()
    if collection.count() == 0:
        return []

    data = collection.get(include=["metadatas"])
    summaries: Dict[str, Dict[str, Any]] = {}

    for meta in data.get("metadatas", []):
        if not meta or not meta.get("source"):
            continue

        filename = meta["source"]
        summary = summaries.setdefault(
            filename,
            {
                "filename": filename,
                "total_pages": 1,
                "total_chunks": 0,
            },
        )
        summary["total_chunks"] += 1

        metadata_total_pages = meta.get("total_pages")
        if metadata_total_pages is not None:
            summary["total_pages"] = max(
                summary["total_pages"],
                int(metadata_total_pages),
            )
        else:
            summary["total_pages"] = max(
                summary["total_pages"],
                int(meta.get("page", 1)),
            )

    return sorted(summaries.values(), key=lambda item: item["filename"])


def delete_document(filename: str) -> None:
    collection = get_collection()
    collection.delete(where={"source": filename})
