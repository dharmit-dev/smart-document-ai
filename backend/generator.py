from google import genai
from google.genai import types
from typing import List, Dict, Any, Optional
from backend.config import settings

SYSTEM_PROMPT = """You are a strict, accurate Smart Document Assistant.
Answer the user's question using ONLY the provided context passages below.

RULES:
1. Every factual claim MUST be supported by an inline citation in the exact format: [Filename, Page X].
2. If the provided context does NOT contain enough information to answer the question, respond ONLY with:
   "I could not find the answer to that question in the uploaded documents."
3. Do NOT extrapolate, guess, or bring in outside knowledge.
4. Reply in the same language or style as the user's question (for example, use Hinglish
   for a Hinglish question and English for an English question).
5. Keep citations in the exact [Filename, Page X] format regardless of the response language.
6. Keep answers clear, structured, and concise."""


def generate_grounded_answer(
    query: str,
    retrieved_chunks: List[Dict[str, Any]],
    chat_history: Optional[List[Dict[str, str]]] = None,
    document_summary: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """
    Standalone generation module.
    Synthesizes an answer strictly grounded in retrieved_chunks with inline page citations.
    """
    settings.validate_api_key()
    client = genai.Client(api_key=settings.gemini_api_key)

    if not retrieved_chunks and not document_summary:
        return "No documents are indexed yet, or no relevant passages were found. Please upload a PDF first."

    context_blocks = []
    for idx, chunk in enumerate(retrieved_chunks, start=1):
        header = (
            f"--- PASSAGE {idx} | Source: {chunk['source']} | Page: {chunk['page']} ---"
        )
        context_blocks.append(f"{header}\n{chunk['text']}")
    formatted_context = "\n\n".join(context_blocks)

    overview_text = ""
    if document_summary:
        overview_lines = [
            (
                f"- {item['filename']}: {item['total_pages']} pages, "
                f"{item['total_chunks']} chunks"
            )
            for item in document_summary
        ]
        overview_text = (
            "INDEXED DOCUMENTS OVERVIEW:\n"
            + "\n".join(overview_lines)
            + "\n\n"
            "For document-level structural facts from this overview, cite "
            "[Filename, Page 1].\n\n"
        )

    history_text = ""
    if chat_history:
        recent = chat_history[-4:]
        history_lines = [f"{msg['role'].upper()}: {msg['content']}" for msg in recent]
        history_text = "RECENT CONVERSATION:\n" + "\n".join(history_lines) + "\n\n"

    user_prompt = (
        f"{history_text}"
        f"{overview_text}"
        f"{'CONTEXT PASSAGES:' + chr(10) + formatted_context + chr(10) + chr(10) if formatted_context else ''}"
        f"USER QUESTION: {query}"
    )

    response = client.models.generate_content(
        model=settings.generation_model,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
        ),
    )
    return response.text
