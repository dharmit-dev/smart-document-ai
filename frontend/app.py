import re
import time
from html import escape

import requests
import streamlit as st


API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Smart Document AI",
    page_icon="📄",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root {
        --slate-950: #0f172a;
        --slate-900: #111827;
        --slate-700: #334155;
        --indigo-600: #4f46e5;
        --indigo-500: #6366f1;
        --slate-100: #f1f5f9;
    }
    [data-testid="stHeader"] { background: rgba(15, 23, 42, 0.72); backdrop-filter: blur(12px); }
    [data-testid="stAppViewContainer"] > .main { padding-top: 5.25rem; }
    [data-testid="stSidebar"] { border-right: 1px solid rgba(148, 163, 184, 0.16); }
    [data-testid="stChatMessage"],
    .starter-card,
    .evidence-card,
    .source-block,
    .document-card {
        animation: fadeInUp 0.25s ease-out both;
    }
    [data-testid="stChatMessage"] {
        border-radius: 16px;
        margin-bottom: 0.5rem;
    }
    [data-testid="stButton"] button,
    .starter-card {
        transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
    }
    [data-testid="stButton"] button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(79, 70, 229, 0.16);
    }
    .document-card {
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 0.75rem;
        margin-bottom: 0.55rem;
        background: rgba(30, 41, 59, 0.42);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    .document-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(15, 23, 42, 0.22);
    }
    .file-badge, .page-pill, .citation-badge {
        display: inline-block;
        border-radius: 999px;
        font-weight: 700;
        letter-spacing: 0.02em;
    }
    .file-badge {
        font-size: 0.68rem;
        padding: 0.18rem 0.48rem;
        color: #e0e7ff;
        background: rgba(79, 70, 229, 0.28);
        border: 1px solid rgba(129, 140, 248, 0.32);
    }
    .page-pill {
        font-size: 0.75rem;
        padding: 0.25rem 0.55rem;
        color: #c7d2fe;
        background: rgba(79, 70, 229, 0.18);
    }
    .citation-badge {
        font-size: 0.78rem;
        padding: 0.12rem 0.42rem;
        margin: 0 0.12rem;
        color: #c7d2fe;
        background: rgba(79, 70, 229, 0.16);
        border: 1px solid rgba(129, 140, 248, 0.24);
        white-space: nowrap;
    }
    .evidence-card {
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 0.8rem;
        margin: 0.65rem 0;
        background: rgba(30, 41, 59, 0.34);
    }
    .evidence-meta {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .welcome-hero {
        padding: 1.35rem 0 1.1rem;
        animation: fadeInUp 0.25s ease-out both;
    }
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.28); border-radius: 999px; }
    * { scrollbar-width: thin; scrollbar-color: rgba(148, 163, 184, 0.28) transparent; }
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(8px); }
        to { opacity: 1; transform: translateY(0); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


@st.cache_resource
def get_http_session():
    session = requests.Session()
    adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=20)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


@st.cache_data(ttl=10)
def get_health():
    try:
        response = get_http_session().get(f"{API_URL}/health", timeout=2)
        return response.status_code == 200
    except requests.RequestException:
        return False


@st.cache_data(ttl=10)
def get_documents_data():
    try:
        response = get_http_session().get(f"{API_URL}/documents", timeout=5)
        response.raise_for_status()
        data = response.json()
        return True, data.get("documents", []), data.get("details", [])
    except requests.RequestException:
        return False, [], []


def render_answer(text):
    pattern = r"\[([^,\]]+),\s*Page\s+([^\]]+)\]"
    replaced = re.sub(
        pattern,
        lambda match: (
            '<span class="citation-badge">'
            f"[{escape(match.group(1).strip())}, Page {escape(match.group(2).strip())}]"
            "</span>"
        ),
        escape(text),
    )
    st.markdown(replaced, unsafe_allow_html=True)


def render_evidence(sources):
    for rank, source in enumerate(sources, 1):
        score = float(source.get("score", 0.0))
        progress = max(0.0, min(1.0, score / 0.03))
        filename = escape(str(source["source"]))
        page = escape(str(source["page"]))
        text = escape(str(source["text"]))
        st.markdown(
            f"""
            <div class="evidence-card">
                <div class="evidence-meta">
                    <strong># Rank {rank}</strong>
                    <span>{filename}</span>
                    <span class="page-pill">Page {page}</span>
                    <span>Hybrid RRF: {score:.6f}</span>
                </div>
                <div>{text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(progress)


def export_chat_markdown():
    lines = ["# Smart Document AI — Chat Export", ""]
    for message in st.session_state.messages:
        role = "You" if message["role"] == "user" else "Assistant"
        lines.append(f"## {role}")
        lines.append(message["content"])
        lines.append("")
        for source in message.get("sources", []):
            lines.append(
                f"- [{source['source']}, Page {source['page']}]"
            )
        if message.get("sources"):
            lines.append("")
    return "\n".join(lines)


backend_online = get_health()
documents_online, indexed_docs, document_details = get_documents_data()
backend_online = backend_online or documents_online

with st.sidebar:
    st.markdown(
        "🟢 **Backend Online**" if backend_online else "🔴 **Backend Offline**"
    )
    st.header("1. Document Management")
    uploaded_files = st.file_uploader(
        "Upload documents",
        type=["pdf", "docx", "txt", "md"],
        accept_multiple_files=True,
    )

    if uploaded_files and st.button(
        "Process & Index Documents",
        use_container_width=True,
    ):
        mime_types = {
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "txt": "text/plain",
            "md": "text/markdown",
        }
        session = get_http_session()
        for file in uploaded_files:
            with st.status(
                f"Indexing {file.name}",
                expanded=True,
            ) as status:
                try:
                    status.update(label=f"Extracting and chunking {file.name}")
                    extension = file.name.lower().rsplit(".", 1)[-1]
                    response = session.post(
                        f"{API_URL}/upload",
                        files={
                            "file": (
                                file.name,
                                file.getvalue(),
                                mime_types[extension],
                            )
                        },
                        timeout=60,
                    )
                    if response.status_code == 200:
                        data = response.json()
                        status.update(
                            label=f"{file.name} indexed — {data['chunks_indexed']} chunks",
                            state="complete",
                            expanded=False,
                        )
                        st.cache_data.clear()
                    else:
                        detail = response.json().get("detail", "Upload failed")
                        status.update(label=f"{file.name}: {detail}", state="error")
                except requests.RequestException:
                    status.update(
                        label=f"Cannot reach backend while indexing {file.name}",
                        state="error",
                    )

    st.divider()
    st.subheader("Indexed Documents")

    details_by_name = {
        item["filename"]: item
        for item in document_details
    }
    if not indexed_docs:
        st.caption("No documents indexed yet.")

    for doc in indexed_docs:
        extension = doc.lower().rsplit(".", 1)[-1].upper()
        if extension not in {"PDF", "DOCX", "TXT", "MD"}:
            extension = "FILE"
        detail = details_by_name.get(doc, {})
        total_pages = detail.get("total_pages", "—")
        total_chunks = detail.get("total_chunks", "—")
        card_col, delete_col = st.columns([5, 1])
        with card_col:
            st.markdown(
                f"""
                <div class="document-card">
                    <span class="file-badge">{extension}</span>
                    <div style="margin-top:0.35rem; overflow-wrap:anywhere;">
                        <strong>{escape(doc)}</strong>
                    </div>
                    <div style="font-size:0.78rem; opacity:0.75; margin-top:0.15rem;">
                        {total_pages} Pages • {total_chunks} Chunks
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with delete_col:
            if st.button("🗑️", key=f"delete_{doc}", help=f"Remove {doc}"):
                try:
                    delete_response = get_http_session().delete(
                        f"{API_URL}/documents/{doc}",
                        timeout=10,
                    )
                    if delete_response.status_code == 200:
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error("Could not delete document.")
                except requests.RequestException:
                    st.error("Could not delete document.")

    if st.session_state.messages:
        st.download_button(
            "📥 Export Chat (.md)",
            data=export_chat_markdown(),
            file_name="smart-document-ai-chat.md",
            mime="text/markdown",
            use_container_width=True,
        )

    st.divider()
    st.header("2. Retrieval Settings")
    top_k = st.slider("Top-K Chunks to Retrieve", 1, 10, 4)
    selected_doc = st.selectbox("Filter by Document", ["All Documents"] + indexed_docs)
    source_filter = None if selected_doc == "All Documents" else selected_doc

    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()


tab_chat, tab_debug = st.tabs(
    ["💬 Grounded Q&A Assistant", "🔬 Retrieval Debugger (/retrieve)"]
)


def process_prompt(prompt):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        history_payload = [
            {"role": message["role"], "content": message["content"]}
            for message in st.session_state.messages[:-1]
        ]
        answer = None
        sources = []
        with st.status("Rewriting query...", expanded=True) as status:
            try:
                status.update(label="Rewriting query...")
                response = get_http_session().post(
                    f"{API_URL}/ask",
                    json={
                        "query": prompt,
                        "top_k": top_k,
                        "source_filter": source_filter,
                        "chat_history": history_payload,
                    },
                    timeout=60,
                )
                if response.status_code == 200:
                    status.update(
                        label="Running hybrid BM25 + vector search..."
                    )
                    data = response.json()
                    answer = data["answer"]
                    sources = data["sources"]
                    status.update(label="Synthesizing cited answer...")
                    status.update(
                        label="Answer ready",
                        state="complete",
                        expanded=False,
                    )
                else:
                    detail = response.json().get("detail", "Backend error.")
                    status.update(label=detail, state="error")
                    st.error(detail)
            except requests.RequestException:
                status.update(
                    label="Backend offline. Please start FastAPI first.",
                    state="error",
                )
                st.error("Backend offline. Please start FastAPI first.")

        if answer is not None:
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                }
            )
            render_answer(answer)
            if sources:
                with st.expander("🔍 Inspect Retrieved Chunks & Citations"):
                    render_evidence(sources)


with tab_chat:
    if not st.session_state.messages:
        st.markdown(
            """
            <div class="welcome-hero">
                <h2>Where should we begin?</h2>
                <p>Ask about your uploaded documents or choose a starter prompt.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        starter_prompts = [
            "Summarize the main objective and system architecture",
            "List all technologies, frameworks, and tools used",
            "Is document me total kitne pages aur main sections hain?",
            "What major challenges were faced and how were they resolved?",
        ]
        for row in range(2):
            columns = st.columns(2)
            for column, prompt_text in zip(columns, starter_prompts[row * 2 : row * 2 + 2]):
                with column:
                    if st.button(prompt_text, key=f"starter_{row}_{prompt_text}", use_container_width=True):
                        st.session_state.pending_prompt = prompt_text
                        st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                render_answer(message["content"])
            else:
                st.markdown(message["content"])
            if message.get("sources"):
                with st.expander("🔍 Inspect Retrieved Chunks & Citations"):
                    render_evidence(message["sources"])

    if st.session_state.pending_prompt:
        pending_prompt = st.session_state.pending_prompt
        st.session_state.pending_prompt = None
        process_prompt(pending_prompt)
    elif prompt := st.chat_input("Ask anything about your documents..."):
        process_prompt(prompt)


with tab_debug:
    st.markdown(
        "Test hybrid retrieval in isolation without invoking the LLM."
    )
    debug_query = st.text_input(
        "Enter a raw search query:",
        placeholder="e.g., What is the home office stipend amount?",
    )
    if st.button("Run Hybrid Search") and debug_query:
        started = time.perf_counter()
        try:
            response = get_http_session().post(
                f"{API_URL}/retrieve",
                json={
                    "query": debug_query,
                    "top_k": top_k,
                    "source_filter": source_filter,
                },
                timeout=30,
            )
            latency_ms = (time.perf_counter() - started) * 1000
            if response.status_code == 200:
                chunks = response.json().get("chunks", [])
                top_score = max(
                    (float(chunk.get("score", 0.0)) for chunk in chunks),
                    default=0.0,
                )
                metric_one, metric_two, metric_three, metric_four = st.columns(4)
                metric_one.metric("Chunks Returned", len(chunks))
                metric_two.metric("Top RRF Score", f"{top_score:.6f}")
                metric_three.metric("Query Latency (ms)", f"{latency_ms:.1f}")
                metric_four.metric("Active Filter", source_filter or "All Documents")

                if not chunks:
                    st.warning("No matching chunks found.")
                for rank, chunk in enumerate(chunks, 1):
                    score = float(chunk.get("score", 0.0))
                    progress = max(0.0, min(1.0, score / 0.03))
                    st.markdown(
                        f"""
                        <div class="evidence-card">
                            <div class="evidence-meta">
                                <strong># Rank {rank}</strong>
                                <span>{escape(str(chunk['source']))}</span>
                                <span class="page-pill">Page {escape(str(chunk['page']))}</span>
                                <span>Hybrid RRF: {score:.6f}</span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.progress(progress)
                    st.code(chunk["text"], language="text", wrap_lines=True)
            else:
                st.error(response.json().get("detail", "Retrieval failed."))
        except requests.RequestException:
            st.error("Backend offline. Please start FastAPI first.")
