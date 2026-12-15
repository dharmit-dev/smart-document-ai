# Smart Document AI

A portfolio-ready Retrieval-Augmented Generation (RAG) assistant that combines semantic and keyword retrieval to answer questions grounded in user documents. Built with FastAPI, Streamlit, ChromaDB, Google Gemini, and a NotebookLM-inspired SaaS interface.

## Highlights

- **Multi-format ingestion:** PDF via PyMuPDF, DOCX via `python-docx`, plus plain `.txt` and `.md`.
- **Page-aware chunking:** overlapping chunks retain source filename, page number, chunk index, `total_pages`, and `total_chunks` metadata.
- **Document-level awareness:** structural questions can identify uploaded files, page counts, and document chunk counts.
- **Hybrid retrieval:** `gemini-embedding-001` cosine vector search is fused with `rank-bm25` keyword scoring using Reciprocal Rank Fusion (RRF), improving exact acronyms, library names, certificate titles, and error-code recall.
- **Conversational multilingual search:** `gemini-3.5-flash-lite` rewrites ambiguous follow-ups and normalizes Hinglish/Hindi questions into clean English keyword search queries.
- **Grounded generation:** answers use only retrieved context and include inline `[Filename, Page X]` citation pills. Missing context produces the exact refusal: “I could not find the answer to that question in the uploaded documents.”
- **NotebookLM-style interface:** document library cards, live backend status, starter prompts, evidence cards, chat export, and a standalone Retrieval Debugger.

## Architecture

Retrieval and generation remain decoupled:

- `backend/ingestion.py` extracts and chunks documents.
- `backend/vector_store.py` embeds chunks and persists them in ChromaDB.
- `backend/retriever.py` combines vector search and BM25 ranking through RRF.
- `backend/main.py` exposes the API and handles conversational query rewriting.
- `backend/generator.py` performs grounded Gemini synthesis with inline citations.
- `frontend/app.py` provides the cached, animated Streamlit SaaS interface.

```text
smart-document-ai/
├── .streamlit/
│   └── config.toml          # Slate/indigo Streamlit theme
├── backend/
│   ├── config.py            # Environment and model settings
│   ├── ingestion.py         # PDF/DOCX/TXT/MD extraction and chunking
│   ├── vector_store.py      # Gemini embeddings and ChromaDB storage
│   ├── retriever.py         # Hybrid vector + BM25 RRF retrieval
│   ├── generator.py         # Grounded multilingual answer synthesis
│   └── main.py              # FastAPI routes and query rewriting
├── data/
│   ├── .gitkeep
│   └── chroma_db/           # Existing local ChromaDB persistence
├── frontend/
│   └── app.py               # Streamlit chat, evidence cards, and debugger
├── sample_docs/
│   ├── acme_remote_work_policy.pdf
│   ├── project_apollo_architecture.pdf
│   └── generate_samples.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | `GET` | Report backend health |
| `/upload` | `POST` | Upload PDF, DOCX, TXT, or MD documents |
| `/documents` | `GET` | List indexed filenames and document summaries |
| `/documents/{filename}` | `DELETE` | Remove one indexed document |
| `/retrieve` | `POST` | Run standalone hybrid retrieval debugging |
| `/ask` | `POST` | Rewrite, retrieve, and generate a cited answer |

## Local Setup (3 Steps)

### 1. Create the environment and install dependencies

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Gemini

Copy the example environment file:

```bash
cp .env.example .env
```

Add a valid key in `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
EMBEDDING_MODEL=gemini-embedding-001
GENERATION_MODEL=gemini-3.5-flash-lite
```

The existing `./data/chroma_db` collection can be reused; setup does not require re-indexing or deleting it.

### 3. Start the application

Terminal 1:

```bash
uvicorn backend.main:app --reload --port 8000
```

Terminal 2:

```bash
streamlit run frontend/app.py
```

Open `http://localhost:8501`.

## Example Queries

- “Summarize the main objective and system architecture”
- “List all technologies, frameworks, and tools used”
- “Is document me total kitne pages aur main sections hain?”
- “What major challenges were faced and how were they resolved?”
- “What chunk size and embedding model does Project Apollo use?”

Use the **Retrieval Debugger** tab to inspect hybrid RRF ranking, chunk counts, top RRF score, latency, and active document filters without invoking generation.
