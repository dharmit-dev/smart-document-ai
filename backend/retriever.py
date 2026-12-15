from typing import List, Dict, Any, Optional
import re
from rank_bm25 import BM25Okapi
from backend.vector_store import get_collection, embed_texts


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9._/-]*", text.lower())


def retrieve_context(
    query: str,
    top_k: int = 4,
    source_filter: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Standalone retrieval module.
    Combines ChromaDB cosine search with BM25 keyword search using RRF.
    Kept completely decoupled from LLM generation for isolated debugging.
    """
    collection = get_collection()
    total_chunks = collection.count()
    if total_chunks == 0:
        return []

    query_vector = embed_texts([query], task_type="RETRIEVAL_QUERY")[0]
    where_clause = {"source": source_filter} if source_filter else None

    vector_candidate_count = min(max(top_k * 2, 8), total_chunks)
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=vector_candidate_count,
        where=where_clause,
        include=["documents", "metadatas", "distances"],
    )

    vector_ids = results.get("ids", [[]])[0]
    vector_documents = results.get("documents", [[]])[0]
    vector_metadatas = results.get("metadatas", [[]])[0]
    vector_distances = results.get("distances", [[]])[0]

    corpus = collection.get(
        where=where_clause,
        include=["documents", "metadatas"],
    )
    corpus_ids = corpus.get("ids", [])
    corpus_documents = corpus.get("documents", [])
    corpus_metadatas = corpus.get("metadatas", [])

    tokenized_corpus = [_tokenize(doc) for doc in corpus_documents]
    bm25 = (
        BM25Okapi(tokenized_corpus)
        if tokenized_corpus and any(tokenized_corpus)
        else None
    )
    bm25_scores = bm25.get_scores(_tokenize(query)).tolist() if bm25 else []
    bm25_ranking = sorted(
        range(len(corpus_ids)),
        key=lambda index: bm25_scores[index],
        reverse=True,
    ) if bm25_scores else []

    rrf_scores: Dict[str, float] = {}
    candidates: Dict[str, Dict[str, Any]] = {}
    rrf_k = 60

    for rank, chunk_id in enumerate(vector_ids, start=1):
        rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + 1.0 / (rrf_k + rank)
        index = vector_ids.index(chunk_id)
        meta = vector_metadatas[index] or {}
        candidates[chunk_id] = {
            "text": vector_documents[index],
            "source": meta.get("source", "Unknown"),
            "page": meta.get("page", "N/A"),
            "chunk_index": meta.get("chunk_index", 0),
            "vector_similarity": round(
                max(0.0, 1.0 - (vector_distances[index] / 2.0)),
                4,
            ),
        }

    for rank, corpus_index in enumerate(bm25_ranking, start=1):
        chunk_id = corpus_ids[corpus_index]
        rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + 1.0 / (rrf_k + rank)
        meta = corpus_metadatas[corpus_index] or {}
        candidates.setdefault(
            chunk_id,
            {
                "text": corpus_documents[corpus_index],
                "source": meta.get("source", "Unknown"),
                "page": meta.get("page", "N/A"),
                "chunk_index": meta.get("chunk_index", 0),
            },
        )

    fused_ids = sorted(rrf_scores, key=lambda chunk_id: rrf_scores[chunk_id], reverse=True)
    retrieved: List[Dict[str, Any]] = []
    for chunk_id in fused_ids[:top_k]:
        item = candidates[chunk_id].copy()
        item["score"] = round(rrf_scores[chunk_id], 6)
        retrieved.append(item)

    return retrieved
