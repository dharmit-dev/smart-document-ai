# 📄 Smart Document AI — Hybrid RAG from Scratch

A production-grade, decoupled **Retrieval-Augmented Generation (RAG)** system built from scratch—without heavy black-box orchestration wrappers. Smart Document AI ingests multi-format documents, indexes them into a persistent hybrid search engine (**Semantic Vector + BM25 Keyword via Reciprocal Rank Fusion**), rewrites conversational and multilingual/Hinglish follow-ups, and generates strictly grounded answers with inline page-level citations.

---

## ✨ Key Features

* **Multi-Format Document Ingestion (`.pdf`, `.docx`, `.txt`, `.md`)**
  * Page-aware PDF parsing via **PyMuPDF (`pymupdf`)** and structured paragraph/table extraction for Word documents via **`python-docx`**.
  * Overlapping recursive text chunking enriched with document-level and page-level metadata (`source`, `page`, `total_pages`, `total_chunks`).
* **Hybrid Retrieval Engine (Vector + BM25 + RRF)**
  * **Dense Semantic Search:** High-dimensional embeddings via Google **`gemini-embedding-001`** stored locally in **ChromaDB** (`./data/chroma_db`).
  * **Sparse Lexical Search:** Exact keyword matching via **`rank-bm25`** to capture technical acronyms, identifiers, and domain terms.
  * **Reciprocal Rank Fusion (RRF):** Merges dense and sparse rankings ($\text{RRF}(d) = \sum \frac{1}{60 + \text{rank}_i(d)}$) with metadata filtering by specific document or across the entire knowledge base.
* **Conversational & Hinglish Query Rewriting**
  * Resolves pronoun references (`"Explain its architecture"`, `"How was that fixed?"`) and translates/normalizes **Hinglish** queries into standalone English retrieval queries using **`gemini-3.5-flash-lite`** while replying naturally in the user's preferred language.
* **Strictly Grounded Generation & Inline Citations**
  * Enforces inline `[Filename, Page X]` citation badges for every factual claim and explicitly refuses out-of-scope questions to prevent hallucinations.
* **Modern Light-Mode RAG Workspace & Standalone Retrieval Debugger**
  * Clean, Light Mode **Streamlit** SaaS workspace with live telemetry pills, starter prompt cards, expandable evidence cards with RRF relevance bars, and one-click `.md` chat transcript export.
  * Dedicated **Retrieval Debugger (`/retrieve`)** tab to inspect raw RRF scores, retrieved passages, and search latency in milliseconds without invoking the LLM.

---

## 🏗️ System Architecture

```text
┌──────────────────────────────────────────────────────────────────────────┐
│                     Streamlit Frontend (frontend/app.py)                 │
│   • Knowledge Base Manager (.pdf / .docx / .txt / .md) & Top-K Controls  │
│   • Grounded Q&A Assistant (Inline Citations + Expandable Evidence)      │
│   • Standalone Retrieval Debugger (/retrieve) & Markdown Chat Export     │
└────────────────────────────────────┬─────────────────────────────────────┘
                                     │ REST API (JSON / Multipart)
                                     ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                       FastAPI Backend (backend/main.py)                  │
│   POST /upload   │   GET /documents   │   POST /retrieve   │   POST /ask │
└────────┬────────────────────┬───────────────────┬──────────────────┬─────┘
         │                    │                   │                  │
         ▼                    ▼                   ▼                  ▼
┌─────────────────┐  ┌─────────────────┐  ┌────────────────┐  ┌────────────┐
│  ingestion.py   │  │ vector_store.py │  │  retriever.py  │  │generator.py│
│ PyMuPDF + Docx  │─▶│    ChromaDB     │─▶│ Vector + BM25  │─▶│  Gemini    │
│ Page Chunking   │  │ gemini-embed-001│  │  RRF Fusion    │  │3.5-flash-lt│
└─────────────────┘  └─────────────────┘  └────────────────┘  └────────────┘
```

---

## 📂 Project Structure

```text
smart-document-ai/
├── .streamlit/
│   └── config.toml             # Light Mode UI theme configuration
├── backend/
│   ├── __init__.py
│   ├── config.py               # Environment & model configuration
│   ├── ingestion.py            # Multi-format parser (.pdf, .docx, .txt, .md) & chunker
│   ├── vector_store.py         # Persistent ChromaDB wrapper & Gemini embeddings
│   ├── retriever.py            # Hybrid Vector + BM25 search with Reciprocal Rank Fusion
│   ├── generator.py            # Query rewriting & citation-grounded Gemini generation
│   └── main.py                 # FastAPI server & REST endpoints
├── frontend/
│   └── app.py                  # Streamlit RAG workspace & Retrieval Debugger UI
├── data/
│   └── .gitkeep                # Local ChromaDB persistence directory (git-ignored)
├── sample_docs/                # Sample documents for quick testing
├── .env.example                # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🚀 Quickstart (Local Setup)

### 1. Clone & Create a Virtual Environment

```bash
git clone https://github.com/dharmit-dev/smart-document-ai.git
cd smart-document-ai

python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate
```

### 2. Install Dependencies & Configure API Key

```bash
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and add your Google Gemini API key:

```env
GEMINI_API_KEY=your_google_gemini_api_key_here
EMBEDDING_MODEL=gemini-embedding-001
GENERATION_MODEL=gemini-3.5-flash-lite
CHROMA_PERSIST_DIR=./data/chroma_db
```

### 3. Run the Backend & Frontend

Open **two terminals** with the virtual environment activated:

**Terminal 1 — Start FastAPI Backend (`http://127.0.0.1:8000`):**

```bash
uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Start Streamlit Workspace (`http://localhost:8501`):**

```bash
streamlit run frontend/app.py
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Returns backend status, active models, and total indexed chunks. |
| `POST` | `/upload` | Ingests `.pdf`, `.docx`, `.txt`, or `.md` files, chunks text with page metadata, and indexes into ChromaDB. |
| `GET` | `/documents` | Lists all indexed documents with `total_pages` and `total_chunks` telemetry. |
| `DELETE` | `/documents/{filename}` | Deletes all vector chunks associated with a specific document. |
| `POST` | `/retrieve` | Runs pure Hybrid Search (Vector + BM25 RRF) and returns ranked chunks, RRF scores, and latency without LLM generation. |
| `POST` | `/ask` | Rewrites conversational/Hinglish queries, retrieves Top-K hybrid chunks, and generates a citation-grounded answer. |

---

## 🛠️ Tech Stack

* **Backend & API:** Python, FastAPI, Uvicorn, Pydantic
* **Embeddings & LLM:** Google GenAI SDK (`gemini-embedding-001`, `gemini-3.5-flash-lite`)
* **Vector Database & Search:** ChromaDB (Cosine Similarity), `rank-bm25`, Reciprocal Rank Fusion (RRF)
* **Document Processing:** PyMuPDF (`pymupdf`), `python-docx`
* **Frontend UI:** Streamlit (Custom Light Mode SaaS Workspace)

---

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).