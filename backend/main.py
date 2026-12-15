from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import re
from google import genai
from google.genai import types
from backend.config import settings
from backend.ingestion import extract_and_chunk_document, SUPPORTED_EXTENSIONS
from backend.vector_store import (
    add_document_chunks,
    list_indexed_documents,
    delete_document,
    get_documents_summary,
)
from backend.retriever import retrieve_context
from backend.generator import generate_grounded_answer

app = FastAPI(title="Smart Document AI — RAG API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    query: str
    top_k: int = 4
    source_filter: Optional[str] = None
    chat_history: List[Dict[str, str]] = Field(default_factory=list)


def rewrite_follow_up_query(query: str, chat_history: List[Dict[str, str]]) -> str:
    """Rewrite the user's query into a standalone English search query."""

    settings.validate_api_key()
    ambiguous_pattern = (
        r"\b(it|that|those|these|this|them|he|she|they|him|her|"
        r"uska|uski|uske|unka|unki|unke|iska|iski|iske|inka|inki|inke|"
        r"wo|woh|is|in)\b"
    )
    contains_ambiguous_reference = bool(
        re.search(ambiguous_pattern, query.lower())
    )

    history_text = ""
    if chat_history and contains_ambiguous_reference:
        recent_history = chat_history[-4:]
        history_text = "\n".join(
            f"{message.get('role', 'unknown').upper()}: {message.get('content', '')}"
            for message in recent_history
        )
    prompt = (
        "Rewrite the latest user question as a clean, keyword-rich, standalone English "
        "search query for searching English documents.\n"
        "Always output English, even when the input is Hinglish or Hindi.\n"
        "Translate Hinglish or Hindi concepts into natural English while preserving "
        "acronyms, technical names, error codes, and important keywords.\n"
        "Use chat_history ONLY when the latest question contains an ambiguous pronoun or "
        "reference such as it, that, those, uska, wo, or woh.\n"
        "If the latest question is standalone, ignore earlier turns and do not mix topics "
        "from chat_history.\n"
        "If the question is standalone Hinglish or Hindi, translate only that question "
        "directly into a concise English keyword search query.\n"
        "Resolve pronouns and references using chat_history only for ambiguous questions.\n"
        "Include enough relevant keywords for maximum recall in both keyword and vector search.\n"
        "Return only the rewritten query, with no explanation or quotes.\n\n"
        f"{'Conversation:' + chr(10) + history_text + chr(10) + chr(10) if history_text else ''}"
        f"Latest question: {query}"
    )

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model=settings.generation_model,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.1),
    )
    rewritten = (response.text or "").strip()
    return rewritten or query


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="A filename is required.")

    extension = f".{file.filename.lower().rsplit('.', 1)[-1]}" if "." in file.filename else ""
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported formats: {supported}",
        )

    try:
        file_bytes = await file.read()
        chunks = extract_and_chunk_document(
            file_bytes=file_bytes,
            filename=file.filename,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )
        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No extractable text found in the uploaded document.",
            )

        count = add_document_chunks(chunks)
        return {"filename": file.filename, "chunks_indexed": count}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")


@app.get("/documents")
def get_documents():
    return {
        "documents": list_indexed_documents(),
        "details": get_documents_summary(),
    }


@app.delete("/documents/{filename:path}")
def remove_document(filename: str):
    delete_document(filename)
    return {"deleted": filename}


@app.post("/retrieve")
def debug_retrieve(req: QueryRequest):
    """Standalone retrieval endpoint for inspecting vector search quality."""
    try:
        chunks = retrieve_context(
            req.query, top_k=req.top_k, source_filter=req.source_filter
        )
        return {"chunks": chunks}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Retrieval error: {str(e)}")


@app.post("/ask")
def ask_question(req: QueryRequest):
    """Full RAG endpoint combining decoupled retrieval and generation modules."""
    try:
        search_query = rewrite_follow_up_query(req.query, req.chat_history)
        chunks = retrieve_context(
            search_query, top_k=req.top_k, source_filter=req.source_filter
        )
        document_summary = get_documents_summary()
        answer = generate_grounded_answer(
            req.query,
            chunks,
            req.chat_history,
            document_summary,
        )
        return {
            "answer": answer,
            "sources": chunks,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG pipeline error: {str(e)}")
