"""
Deep Investigation Agent — Streamlit UI

Connects to the FastAPI backend at http://localhost:8123 and exposes
three investigation modes: Search, Research, and Insight.
"""

import json
import os

import requests
import streamlit as st

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8123")

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Deep Investigation Agent",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0;
    }
    .sub-header {
        color: #888;
        font-size: 1rem;
        margin-top: -0.5rem;
        margin-bottom: 1.5rem;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 2rem; }
    .stTabs [data-baseweb="tab"] {
        font-size: 1rem;
        font-weight: 600;
    }
    .citation-box {
        background: #1e1e2e;
        border-left: 3px solid #6c63ff;
        padding: 0.6rem 1rem;
        border-radius: 4px;
        margin-bottom: 0.5rem;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown('<p class="main-header">🔍 Deep Investigation Agent</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-header">Search-first deep research &bull; Venice AI + Neo4j knowledge graph</p>',
    unsafe_allow_html=True,
)


# ── Helpers ──────────────────────────────────────────────────────────────────
def _api(method: str, path: str, payload: dict | None = None, params: dict | None = None, timeout: int = 300):
    """Call the FastAPI backend and return JSON or raise."""
    url = f"{API_BASE}{path}"
    try:
        resp = requests.request(method, url, json=payload, params=params, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot reach the backend. Is the FastAPI server running on port 8123?")
        return None
    except requests.exceptions.HTTPError as exc:
        detail = ""
        try:
            detail = exc.response.json().get("detail", "")
        except Exception:
            detail = exc.response.text[:300]
        st.error(f"Backend error ({exc.response.status_code}): {detail}")
        return None
    except Exception as exc:
        st.error(f"Request failed: {exc}")
        return None


def _render_citations(citations):
    """Render a list of citation dicts or strings."""
    if not citations:
        return
    st.markdown("**Sources / Citations**")
    for i, c in enumerate(citations, 1):
        if isinstance(c, dict):
            title = c.get("title", c.get("url", f"Source {i}"))
            url = c.get("url", "")
            snippet = c.get("snippet", c.get("text", ""))
            link = f"[{title}]({url})" if url else title
            st.markdown(f"<div class='citation-box'>{i}. {link}<br/><small>{snippet}</small></div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='citation-box'>{i}. {c}</div>", unsafe_allow_html=True)


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    api_url = st.text_input("Backend URL", value=API_BASE, help="FastAPI server address")
    if api_url != API_BASE:
        API_BASE = api_url

    st.divider()

    # Health check
    if st.button("🩺 Check Backend Health"):
        with st.spinner("Pinging backend…"):
            data = _api("GET", "/health", timeout=10)
        if data:
            st.success(f"Backend OK — v{data.get('version', '?')}")

    st.divider()
    st.caption("Deep Investigation Agent v2.0.0")
    st.caption("Venice AI · Neo4j · FastAPI")


# ── Tabs ─────────────────────────────────────────────────────────────────────
tab_search, tab_research, tab_insight, tab_chat = st.tabs(
    ["🌐 Web Search", "📚 Deep Research", "🧠 Deep Insight", "💬 Insight Chat"]
)

# ── Tab 1: Web Search ───────────────────────────────────────────────────────
with tab_search:
    st.subheader("Web Search")
    st.caption("Quick real-time web search powered by Venice AI.")

    query = st.text_input("Search query", key="search_q", placeholder="e.g. Jeffrey Epstein flight logs")

    if st.button("Search", key="search_btn", type="primary"):
        if not query.strip():
            st.warning("Enter a search query.")
        else:
            with st.spinner("Searching the web…"):
                result = _api("POST", "/search", {"query": query})
            if result:
                # Display main answer
                answer = result.get("answer") or result.get("result") or result.get("response") or ""
                if answer:
                    st.markdown("### Results")
                    st.markdown(answer)

                # Citations
                cites = result.get("citations") or result.get("sources") or []
                _render_citations(cites)

                # Raw JSON expander
                with st.expander("Raw response"):
                    st.json(result)

# ── Tab 2: Deep Research ────────────────────────────────────────────────────
with tab_research:
    st.subheader("Deep Research")
    st.caption("Multi-query web research with parallel search and LLM synthesis.")

    col1, col2 = st.columns([3, 1])
    with col1:
        case_id_r = st.text_input("Case ID", key="research_case", value="case_001", help="Unique identifier for the investigation")
        topic_r = st.text_area("Research Topic", key="research_topic", placeholder="e.g. Connections between Epstein and financial institutions", height=100)
    with col2:
        depth_r = st.slider("Depth", min_value=1, max_value=5, value=3, key="research_depth", help="1 = quick, 3 = thorough, 5 = exhaustive")

    if st.button("Run Research", key="research_btn", type="primary"):
        if not topic_r.strip():
            st.warning("Enter a research topic.")
        else:
            with st.spinner(f"Running deep research (depth={depth_r})… this may take a few minutes."):
                result = _api("POST", "/research", {
                    "case_id": case_id_r,
                    "topic": topic_r,
                    "depth": depth_r,
                })
            if result:
                report = result.get("report") or result.get("result") or result.get("response") or ""
                if report:
                    st.markdown("### Research Report")
                    st.markdown(report)

                # Timings
                timings = result.get("timings_ms") or result.get("timings") or {}
                if timings:
                    st.markdown("**⏱ Timings**")
                    for k, v in timings.items():
                        st.caption(f"{k}: {v}")

                cites = result.get("citations") or result.get("sources") or []
                _render_citations(cites)

                with st.expander("Raw response"):
                    st.json(result)

# ── Tab 3: Deep Insight ─────────────────────────────────────────────────────
with tab_insight:
    st.subheader("Deep Insight (Graph-RAG)")
    st.caption("Build a knowledge graph corpus then run graph-RAG analysis.")

    col1, col2 = st.columns([3, 1])
    with col1:
        case_id_i = st.text_input("Case ID", key="insight_case", value="case_001")
        topic_i = st.text_area("Topic", key="insight_topic", placeholder="e.g. Epstein island visitor network", height=80)
        question_i = st.text_area("Question (optional)", key="insight_q", placeholder="e.g. Who visited the island most frequently?", height=80)
    with col2:
        depth_i = st.slider("Depth", min_value=1, max_value=5, value=3, key="insight_depth")

    if st.button("Run Insight", key="insight_btn", type="primary"):
        if not topic_i.strip():
            st.warning("Enter a topic.")
        else:
            with st.spinner(f"Running deep insight (depth={depth_i})… this may take several minutes."):
                result = _api("POST", "/insight", {
                    "case_id": case_id_i,
                    "topic": topic_i,
                    "question": question_i,
                    "depth": depth_i,
                })
            if result:
                report = result.get("report") or result.get("result") or result.get("response") or ""
                if report:
                    st.markdown("### Insight Report")
                    st.markdown(report)

                # Entity summary
                entities = result.get("entities") or result.get("entity_summary") or []
                if entities:
                    st.markdown("**Entities Found**")
                    if isinstance(entities, list):
                        for e in entities[:30]:
                            if isinstance(e, dict):
                                st.markdown(f"- **{e.get('name', '?')}** ({e.get('type', '')})")
                            else:
                                st.markdown(f"- {e}")
                    else:
                        st.write(entities)

                cites = result.get("citations") or result.get("sources") or []
                _render_citations(cites)

                with st.expander("Raw response"):
                    st.json(result)

    # Graph visualization section
    st.divider()
    st.markdown("#### Knowledge Graph Explorer")
    graph_case = st.text_input("Case ID for graph", key="graph_case", value="case_001")
    graph_limit = st.number_input("Node limit", min_value=10, max_value=1000, value=350, step=50, key="graph_limit")

    if st.button("Load Graph", key="graph_btn"):
        with st.spinner("Fetching graph data…"):
            gdata = _api("GET", f"/insight/{graph_case}/graph", params={"limit": graph_limit})
        if gdata:
            nodes = gdata.get("nodes", [])
            edges = gdata.get("edges") or gdata.get("relationships") or gdata.get("links") or []
            st.metric("Nodes", len(nodes))
            st.metric("Edges", len(edges))

            if nodes:
                with st.expander(f"Nodes ({len(nodes)})"):
                    st.dataframe(nodes[:200])
            if edges:
                with st.expander(f"Edges ({len(edges)})"):
                    st.dataframe(edges[:200])

            with st.expander("Raw graph data"):
                st.json(gdata)

# ── Tab 4: Insight Chat ─────────────────────────────────────────────────────
with tab_chat:
    st.subheader("Insight Chat")
    st.caption("Fast follow-up questions against an existing case corpus in Neo4j.")

    case_id_c = st.text_input("Case ID", key="chat_case", value="case_001")
    question_c = st.text_area("Question", key="chat_q", placeholder="e.g. What connections exist between Person A and Organization B?", height=100)

    if st.button("Ask", key="chat_btn", type="primary"):
        if not question_c.strip():
            st.warning("Enter a question.")
        else:
            with st.spinner("Querying case corpus…"):
                result = _api("POST", "/insight/chat", {
                    "case_id": case_id_c,
                    "question": question_c,
                })
            if result:
                answer = result.get("answer") or result.get("result") or result.get("response") or ""
                if answer:
                    st.markdown("### Answer")
                    st.markdown(answer)

                cites = result.get("citations") or result.get("sources") or []
                _render_citations(cites)

                with st.expander("Raw response"):
                    st.json(result)
