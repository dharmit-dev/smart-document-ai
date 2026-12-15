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

LIGHT_THEME = {
    "canvas": "#F8FAFC",
    "sidebar": "#FFFFFF",
    "card": "#FFFFFF",
    "card_alt": "#FFFFFF",
    "text": "#0F172A",
    "muted": "#475569",
    "border": "#E2E8F0",
    "accent": "#4F46E5",
    "cyan": "#4F46E5",
    "accent_strong": "#4F46E5",
    "accent_tint": "#EEF2FF",
    "input": "#FFFFFF",
    "hover": "#F1F5F9",
    "header": "rgba(248,250,252,0.88)",
    "code": "#F1F5F9",
    "aura": "radial-gradient(ellipse 80% 40% at 50% -10%, rgba(79,70,229,0.08), transparent)",
}
palette = LIGHT_THEME

css = """
<style>
:root {
    --canvas: {canvas}; --sidebar: {sidebar}; --card: {card};
    --card-alt: {card_alt}; --text: {text}; --muted: {muted};
    --border: {border}; --accent: {accent}; --accent-strong: {accent_strong};
    --accent-tint: {accent_tint}; --input: {input}; --hover: {hover};
    --header: {header}; --code: {code}; --aura: {aura}; --cyan: {cyan};
}
html, body, [data-testid="stAppViewContainer"], [data-testid="stAppViewContainer"] > .main {
    background: var(--aura), var(--canvas) !important; color: var(--text) !important;
    font-family: "Inter", "Plus Jakarta Sans", -apple-system, sans-serif;
}
[data-testid="stToolbar"] { visibility: hidden; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
[data-testid="stHeader"] { background: transparent !important; border-bottom: none; }
[data-testid="stSidebar"] { background: var(--sidebar) !important; border-right: 1px solid var(--border); backdrop-filter: blur(18px); }
[data-testid="stSidebar"] * { color: var(--text); }
[data-testid="stAppViewContainer"] > .main { padding-top: 4.5rem; }
[data-testid="stMainBlockContainer"], .block-container { max-width: 860px; margin: 0 auto; padding-top: 1.25rem; padding-bottom: 4rem; }
[data-testid="stAppViewContainer"] > .main .block-container { padding-bottom: 130px; }
[data-testid="stSidebar"] [data-testid="stMainBlockContainer"], [data-testid="stSidebar"] .block-container { max-width: none; }
h1,h2,h3,h4,p,span,label,small { color: var(--text); }
[data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] p { color: var(--muted); }
[data-testid="stChatInput"] { border: 1px solid var(--border) !important; border-radius: 18px !important; background: var(--input) !important; box-shadow: 0 10px 40px rgba(15,23,42,0.08); }
[data-testid="stChatInput"] textarea { color: var(--text) !important; caret-color: var(--accent); }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted) !important; opacity: 1; }
[data-testid="stFileUploader"] section button {
    background: var(--accent-strong) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--accent) !important;
    font-weight: 700;
}
[data-testid="stChatMessage"], .stExpander, [data-testid="stMetric"], [data-testid="stFileUploader"] { background: var(--card) !important; border: 1px solid var(--border) !important; border-radius: 14px; color: var(--text) !important; }
[data-testid="stChatMessage"] { margin-bottom: 0.75rem; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] div, [data-testid="stChatMessage"] span { color: var(--text); }
.stTabs [data-baseweb="tab-list"] { gap: 0.35rem; border-bottom: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] { color: var(--muted); }
.stTabs [aria-selected="true"] { color: var(--accent) !important; border-bottom-color: var(--accent) !important; }
[data-baseweb="select"] > div, [data-baseweb="base-input"], [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea { background: var(--input) !important; color: var(--text) !important; border-color: var(--border) !important; }
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button { background: var(--card) !important; color: var(--text) !important; border: 1px solid var(--border) !important; border-radius: 10px; transition: all 0.2s cubic-bezier(0.16,1,0.3,1); }
[data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover { transform: translateY(-2px); border-color: var(--accent) !important; box-shadow: 0 10px 24px var(--accent-tint); }
[data-testid="stFileUploader"] section { background: var(--card-alt) !important; border: 1px dashed var(--border) !important; }
pre, code, [data-testid="stCodeBlock"] { background: var(--code) !important; color: var(--text) !important; border: 1px solid var(--border); border-radius: 10px; }
code { font-family: "JetBrains Mono", "Fira Code", monospace; }
[data-testid="stChatMessage"], .evidence-card, .document-card { animation: fadeInUp 0.25s ease-out both; }
.document-card { border: 1px solid var(--border); border-radius: 12px; padding: 0.75rem; margin-bottom: 0.55rem; background: var(--card); box-shadow: 0 4px 16px rgba(15,23,42,0.04); transition: all 0.2s cubic-bezier(0.16,1,0.3,1); }
.document-card:hover { transform: translateY(-2px); box-shadow: 0 4px 16px rgba(15,23,42,0.08); border-color: var(--accent); }
.starter-card { min-height: 112px; border: 1px solid var(--border); border-radius: 14px; padding: 1rem; background: var(--card); transition: all 0.2s cubic-bezier(0.16,1,0.3,1); }
.starter-card:hover { transform: translateY(-2px); box-shadow: 0 12px 28px var(--accent-tint); border-color: var(--accent); }
.welcome-hero ~ [data-testid="stHorizontalBlock"] [data-testid="stButton"] button {
    min-height: 112px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    text-align: left;
    align-items: flex-start;
    white-space: normal;
    line-height: 1.35;
    transition: all 0.2s cubic-bezier(0.16,1,0.3,1);
}
.welcome-hero ~ [data-testid="stHorizontalBlock"] [data-testid="stButton"] button:hover {
    transform: translateY(-2px);
    border-color: var(--accent) !important;
    box-shadow: 0 12px 28px var(--accent-tint);
}
.workspace-header { border: none; padding: 0.25rem 0 1.15rem; margin: 0 0 1.15rem; background: transparent; }
.workspace-header h1 { margin: 0; font-size: 2.15rem; font-weight: 800; letter-spacing: -0.045em; background: linear-gradient(100deg, var(--text) 10%, var(--accent) 58%, var(--cyan)); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.workspace-header p { margin: 0.25rem 0 0; color: var(--muted); }
.micro-label { font-size: 0.68rem; letter-spacing: 0.14em; font-weight: 800; color: var(--muted) !important; margin: 0.75rem 0 0.45rem; }
.status-pill::before {
    content: "";
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: #22C55E;
    box-shadow: 0 0 0 0 rgba(34,197,94,0.55);
    animation: statusPulse 1.8s ease-out infinite;
}
.status-pill { display: inline-flex; align-items: center; gap: 0.38rem; border-radius: 999px; border: 1px solid var(--border); background: var(--accent-tint); color: var(--accent); padding: 0.28rem 0.62rem; font-size: 0.78rem; font-weight: 700; font-family: "JetBrains Mono", "Fira Code", monospace; }
.file-badge,.page-pill,.citation-badge { display: inline-block; border-radius: 999px; font-weight: 700; letter-spacing: 0.02em; }
.file-badge { font-size: 0.68rem; padding: 0.18rem 0.48rem; color: var(--accent); background: var(--accent-tint); border: 1px solid var(--border); }
.page-pill { font-size: 0.75rem; padding: 0.25rem 0.55rem; color: var(--accent); background: var(--accent-tint); font-family: "JetBrains Mono","Fira Code",monospace; }
.citation-badge { font-size: 0.78rem; padding: 0.12rem 0.42rem; margin: 0 0.12rem; color: var(--accent); background: var(--accent-tint); border: 1px solid var(--border); white-space: nowrap; }
.evidence-card { border: 1px solid var(--border); border-radius: 12px; padding: 0.8rem; margin: 0.65rem 0; background: var(--card-alt); }
.evidence-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem; }
.welcome-hero { text-align: center; padding: 1.35rem 0 1.1rem; animation: fadeInUp 0.25s ease-out both; }
[data-testid="stMetric"] { padding: 0.75rem; border-radius: 12px; }
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color: var(--text) !important; }
[data-testid="stMetricValue"] { font-family: "JetBrains Mono","Fira Code",monospace; }
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(100,116,139,0.28); border-radius: 999px; }
* { scrollbar-width: thin; scrollbar-color: rgba(100,116,139,0.28) transparent; }
@keyframes fadeInUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
@keyframes statusPulse { 0% { box-shadow: 0 0 0 0 rgba(34,197,94,0.55); } 70% { box-shadow: 0 0 0 7px rgba(34,197,94,0); } 100% { box-shadow: 0 0 0 0 rgba(34,197,94,0); } }
</style>
"""
for key, value in palette.items():
    css = css.replace("{" + key + "}", value)
st.markdown(css, unsafe_allow_html=True)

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
    st.markdown('<div class="micro-label">KNOWLEDGE BASE</div>', unsafe_allow_html=True)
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
    st.markdown('<div class="micro-label">INDEXED SOURCES</div>', unsafe_allow_html=True)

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
            display_name = doc if len(doc) <= 38 else doc[:35] + "..."
            st.markdown(
                f"""
                <div class="document-card">
                    <span class="file-badge">{extension}</span>
                    <div style="margin-top:0.35rem; overflow-wrap:anywhere;">
                        <strong title="{escape(doc)}">{escape(display_name)}</strong>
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
    st.markdown('<div class="micro-label">RETRIEVAL ENGINE</div>', unsafe_allow_html=True)
    top_k = st.slider("Top-K Chunks to Retrieve", 1, 10, 4)
    selected_doc = st.selectbox("Filter by Document", ["All Documents"] + indexed_docs)
    source_filter = None if selected_doc == "All Documents" else selected_doc

    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()


workspace_status = "Hybrid RAG Active" if backend_online else "Offline"
total_chunks = sum(
    int(detail.get("total_chunks", 0))
    for detail in document_details
    if str(detail.get("total_chunks", "")).isdigit()
)
st.markdown(
    f"""
    <div class="workspace-header">
        <h1>Smart Document AI</h1>
        <p>Grounded answers across your knowledge base</p>
        <div style="display:flex; gap:0.45rem; flex-wrap:wrap; margin-top:0.7rem;">
            <span class="status-pill">{workspace_status}</span>
            <span class="status-pill">{len(indexed_docs)} {'Doc' if len(indexed_docs) == 1 else 'Docs'}</span>
            <span class="status-pill">{total_chunks} Chunks</span>
            <span class="status-pill">RRF Search</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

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
        st.rerun()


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
            "📐 Architecture\nSummarize the main objective and system architecture",
            "🛠️ Tech Stack\nList all technologies, frameworks, and tools used",
            "⚡ Challenges\nWhat major challenges were faced and how were they resolved?",
        ]
        columns = st.columns(3)
        for column, prompt_text in zip(columns, starter_prompts):
            with column:
                if st.button(
                    prompt_text,
                    key=f"starter_{prompt_text}",
                    use_container_width=True,
                ):
                    st.session_state.pending_prompt = prompt_text
                    st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                render_answer(message["content"])
            else:
                st.markdown(message["content"])
            if message.get("sources"):
                with st.expander("🔍 Sources & Retrieved Evidence"):
                    render_evidence(message["sources"])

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

if st.session_state.pending_prompt:
    pending_prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None
    process_prompt(pending_prompt)
elif prompt := st.chat_input("Ask anything about your documents..."):
    process_prompt(prompt)
