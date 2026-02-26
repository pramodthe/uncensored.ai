"""
Tools for Deep Investigation Agent.

Real web search via Venice AI, corpus building into Neo4j,
entity relationship discovery, and evidence-grounded reporting.
"""

import json
import os
import re
import time
import uuid
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, as_completed, wait
from time import monotonic
from typing import Any

from langchain_core.tools import tool
from openai import OpenAI

from ingestion import DocumentIngestor
from neo4j_store import Neo4jStore, get_neo4j_store

_OPENAI_CLIENT: OpenAI | None = None

_RETRY_ATTEMPTS = int(os.getenv("VENICE_RETRY_ATTEMPTS", "3"))
_RETRY_BACKOFF = [1, 2, 4]  # seconds between retries


def _retry(fn, *args, **kwargs):
    """Call fn with retry + exponential backoff on transient failures."""
    last_exc = None
    for attempt in range(_RETRY_ATTEMPTS):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            last_exc = exc
            err_str = str(exc).lower()
            is_transient = any(k in err_str for k in ("timeout", "timed out", "rate", "429", "500", "502", "503", "504", "connection"))
            if not is_transient or attempt == _RETRY_ATTEMPTS - 1:
                raise
            wait_time = _RETRY_BACKOFF[min(attempt, len(_RETRY_BACKOFF) - 1)]
            print(f"[RETRY] attempt {attempt + 1}/{_RETRY_ATTEMPTS} failed ({exc}), retrying in {wait_time}s")
            time.sleep(wait_time)
    raise last_exc  # unreachable but satisfies type checker


def _build_openai_client() -> OpenAI:
    global _OPENAI_CLIENT
    api_key = os.getenv("VENICE_API_KEY")
    if not api_key:
        raise RuntimeError("VENICE_API_KEY not set")
    if _OPENAI_CLIENT is None:
        base_url = os.getenv("VENICE_BASE_URL", "https://api.venice.ai/api/v1")
        _OPENAI_CLIENT = OpenAI(api_key=api_key, base_url=base_url)
    return _OPENAI_CLIENT


def _elapsed_ms(start: float) -> int:
    return int((monotonic() - start) * 1000)


def _extract_urls_from_text(text: str) -> list[str]:
    """Extract and deduplicate URLs while preserving discovery order."""
    if not text:
        return []
    matches = re.findall(r"https?://[^\s)\]}>\"']+", text)
    urls: list[str] = []
    seen: set[str] = set()
    for raw in matches:
        cleaned = raw.rstrip(".,;:!?")
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            urls.append(cleaned)
    return urls


def _extract_citations(payload: dict[str, Any]) -> list[str]:
    """Extract citations from common text-bearing fields in tool output payloads."""
    text_parts: list[str] = []
    for key in ("results_text", "report", "insight_report", "answer", "brief", "findings"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            text_parts.append(value)
    citations: list[str] = []
    seen: set[str] = set()
    for part in text_parts:
        for url in _extract_urls_from_text(part):
            if url not in seen:
                seen.add(url)
                citations.append(url)
    return citations


def _venice_chat(
    messages: list[dict],
    model: str | None = None,
    temperature: float = 0.1,
    max_tokens: int | None = None,
) -> str:
    """Simple Venice chat helper returning text content (with retry)."""
    client = _build_openai_client()
    chosen_model = model or os.getenv("VENICE_MODEL", "deepseek-v3.2")
    timeout_seconds = float(os.getenv("VENICE_TIMEOUT_SECONDS", "45"))

    def _call():
        kwargs: dict[str, Any] = dict(
            model=chosen_model,
            temperature=temperature,
            timeout=timeout_seconds,
            messages=messages,
        )
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        response = client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    return _retry(_call)


def _venice_chat_json(prompt: str, model: str | None = None) -> dict[str, Any]:
    """Venice chat returning parsed JSON."""
    content = _venice_chat(
        messages=[
            {"role": "system", "content": "Return strictly valid JSON only. No markdown fences."},
            {"role": "user", "content": prompt},
        ],
        model=model,
    )
    cleaned = re.sub(r"^```(?:json)?\s*", "", content.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {"raw": content}


def _venice_web_search(query: str, max_tokens: int = 2000) -> dict[str, Any]:
    """Execute REAL web search using Venice AI's web search feature (with retry).

    Venice enables web search by appending parameters to the model name:
    model_name:enable_web_search=on&enable_web_citations=true

    Returns dict with 'text' and 'citations' keys.
    """
    client = _build_openai_client()
    base_model = os.getenv("VENICE_WEBSEARCH_MODEL", "llama-3.3-70b")
    web_model = f"{base_model}:enable_web_search=on&enable_web_citations=true"
    timeout_seconds = float(os.getenv("VENICE_TIMEOUT_SECONDS", "45"))

    def _call():
        response = client.chat.completions.create(
            model=web_model,
            temperature=0.1,
            timeout=timeout_seconds,
            max_tokens=max_tokens,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a deep research investigator. Search the web thoroughly and "
                        "provide detailed findings with specific facts, names, dates, amounts, "
                        "and source URLs. Include all citations."
                    ),
                },
                {"role": "user", "content": query},
            ],
        )
        text = response.choices[0].message.content or ""

        # Extract Venice citations from the response object.
        # Venice may include citations in: response.citations, response.venice_parameters,
        # or in the choice's annotations/metadata. Try all known locations.
        citations: list[dict[str, str]] = []
        try:
            # Try direct attribute
            raw_resp = response.model_dump() if hasattr(response, "model_dump") else {}
            # Venice puts citations at the top level or inside venice_parameters
            for key in ("citations", "web_citations"):
                if key in raw_resp and isinstance(raw_resp[key], list):
                    for c in raw_resp[key]:
                        if isinstance(c, dict) and c.get("url"):
                            citations.append({"url": c["url"], "title": c.get("title", "")})
            # Also check inside venice_parameters
            vp = raw_resp.get("venice_parameters", {})
            if isinstance(vp, dict):
                for key in ("citations", "web_citations", "web_search_citations"):
                    if key in vp and isinstance(vp[key], list):
                        for c in vp[key]:
                            if isinstance(c, dict) and c.get("url"):
                                citations.append({"url": c["url"], "title": c.get("title", "")})
            # Check choices[0] annotations
            choice = raw_resp.get("choices", [{}])[0]
            msg = choice.get("message", {})
            for key in ("annotations", "citations"):
                if key in msg and isinstance(msg[key], list):
                    for c in msg[key]:
                        if isinstance(c, dict) and c.get("url"):
                            citations.append({"url": c["url"], "title": c.get("title", "")})
                        elif isinstance(c, dict) and c.get("url_citation", {}).get("url"):
                            uc = c["url_citation"]
                            citations.append({"url": uc["url"], "title": uc.get("title", "")})
        except Exception:
            pass  # Don't fail the whole search over citation extraction

        # Debug log the raw response structure (first time only)
        if not citations:
            try:
                raw = response.model_dump() if hasattr(response, "model_dump") else {}
                extra_keys = [k for k in raw.keys() if k not in ("id", "object", "created", "model", "choices", "usage")]
                if extra_keys:
                    print(f"[VENICE_DEBUG] Extra response keys: {extra_keys}")
                choice_keys = [k for k in raw.get("choices", [{}])[0].get("message", {}).keys() if k not in ("role", "content")]
                if choice_keys:
                    print(f"[VENICE_DEBUG] Extra message keys: {choice_keys}")
            except Exception:
                pass

        return {"text": text, "citations": citations}

    return _retry(_call)


def _plan_search_queries(topic: str, num_searches: int) -> tuple[list[str], int]:
    """Plan diverse search queries for a topic."""
    t0 = monotonic()
    plan_prompt = (
        f"Create {num_searches} diverse web search queries to deeply investigate this topic.\n"
        f"Topic: {topic}\n\n"
        'Return JSON: {"queries": ["query1", "query2", ...]}\n'
        "Make queries specific - include names, dates, organizations where relevant.\n"
        "Cover different angles: facts, allegations, connections, timeline, financial ties."
    )
    plan = _venice_chat_json(plan_prompt)
    queries = plan.get("queries", [topic])
    if not isinstance(queries, list) or not queries:
        queries = [topic]
    queries = [str(q).strip() for q in queries if str(q).strip()][:num_searches]
    return queries, _elapsed_ms(t0)


def _plan_search_queries_fast(topic: str, num_searches: int) -> list[str]:
    """Deterministic low-latency planner used by aggressive speed profile."""
    candidates = [
        topic.strip(),
        f"latest developments {topic.strip()}",
        f"controversies risks {topic.strip()}",
    ]
    deduped: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = candidate.lower()
        if candidate and key not in seen:
            seen.add(key)
            deduped.append(candidate)
    return deduped[:max(1, num_searches)]


def _run_web_searches(queries: list[str], max_tokens: int = 3000) -> tuple[list[dict[str, Any]], int]:
    """Run independent web searches in parallel with deterministic ordering."""
    t0 = monotonic()
    search_results: list[dict[str, Any]] = []
    max_workers = max(1, int(os.getenv("WEB_SEARCH_MAX_WORKERS", "3")))

    def _run_one(i: int, query: str) -> dict[str, Any]:
        try:
            result = _venice_web_search(query, max_tokens=max_tokens)
            return {"query": query, "text": result["text"], "citations": result.get("citations", []), "search_index": i}
        except Exception as exc:
            return {"query": query, "error": str(exc), "search_index": i}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_run_one, i, query) for i, query in enumerate(queries)]
        for fut in as_completed(futures):
            search_results.append(fut.result())

    search_results.sort(key=lambda row: row["search_index"])
    return search_results, _elapsed_ms(t0)


def _run_web_searches_with_budget(
    queries: list[str],
    max_tokens: int,
    deadline: float,
    aggressive_mode: bool,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Run searches with hard internal deadline and optional aggressive caps."""
    t0 = monotonic()
    if not queries:
        return [], 0, False

    max_workers_env = max(1, int(os.getenv("WEB_SEARCH_MAX_WORKERS", "3")))
    max_workers = min(max_workers_env, 2) if aggressive_mode else max_workers_env
    results_by_idx: dict[int, dict[str, Any]] = {}
    budget_exhausted = False
    trace_id = uuid.uuid4().hex[:8]

    def _run_one(i: int, query: str) -> dict[str, Any]:
        try:
            result = _venice_web_search(query, max_tokens=max_tokens)
            return {"query": query, "text": result["text"], "citations": result.get("citations", []), "search_index": i}
        except Exception as exc:
            return {"query": query, "error": str(exc), "search_index": i}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_run_one, i, query) for i, query in enumerate(queries)]
        pending = set(futures)
        while pending:
            remaining = deadline - monotonic()
            if remaining <= 0:
                budget_exhausted = True
                for future in pending:
                    future.cancel()
                break
            done, pending = wait(pending, timeout=remaining, return_when=FIRST_COMPLETED)
            if not done:
                budget_exhausted = True
                for future in pending:
                    future.cancel()
                break
            for finished in done:
                try:
                    row = finished.result()
                    results_by_idx[int(row["search_index"])] = row
                except Exception as exc:  # defensive
                    idx = len(results_by_idx)
                    results_by_idx[idx] = {"query": f"unknown_{idx}", "error": str(exc), "search_index": idx}

    ordered_results = [results_by_idx[i] for i in sorted(results_by_idx.keys())]
    print(
        f"[RESEARCH][SEARCH][{trace_id}] completed={len(ordered_results)}/{len(queries)} "
        f"workers={max_workers} max_tokens={max_tokens} budget_exhausted={budget_exhausted}"
    )
    return ordered_results, _elapsed_ms(t0), budget_exhausted


# ---------------------------------------------------------------------------
# TOOLS
# ---------------------------------------------------------------------------

@tool
def web_search_venice(query: str) -> dict[str, Any]:
    """Execute a REAL web search using Venice AI and return findings with citations.

    This performs actual internet search, not just LLM knowledge.

    Args:
        query: Search query for web research

    Returns:
        dict with search results text and metadata
    """
    result = _venice_web_search(query, max_tokens=2500)
    return {
        "query": query,
        "results_text": result["text"],
        "citations": result.get("citations", []),
        "source": "venice_web_search",
        "model": os.getenv("VENICE_WEBSEARCH_MODEL", "llama-3.3-70b"),
    }


@tool
def dispatch_mode_request(
    mode: str,
    message: str,
    case_id: str = "case_demo",
    thread_id: str = "",
) -> dict[str, Any]:
    """Route a user request to search/research/insight pipelines with citations metadata.

    Args:
        mode: One of search|research|insight
        message: User query/topic
        case_id: Investigation case identifier
        thread_id: Optional thread identifier for UI correlation

    Returns:
        dict with normalized answer text and metadata used by frontend rendering
    """
    normalized_mode = (mode or "search").strip().lower()
    query = (message or "").strip()
    if not query:
        return {
            "answer": "Please provide a question or topic.",
            "metadata": {
                "mode": normalized_mode,
                "timings_ms": {},
                "citations": [],
                "thread_id": thread_id,
                "partial_results": False,
            },
        }

    if normalized_mode == "search":
        raw = web_search_venice.invoke({"query": query})
        answer = raw.get("results_text", "").strip() or "No search results returned."
        timings_ms: dict[str, int] = {}
        partial_results = False
    elif normalized_mode == "research":
        raw = deep_research.invoke({"case_id": case_id, "topic": query})
        answer = raw.get("report", "").strip() or "No research report returned."
        timings_ms = raw.get("timings_ms", {}) if isinstance(raw.get("timings_ms"), dict) else {}
        partial_results = bool(raw.get("partial_results", False))
    elif normalized_mode == "insight":
        raw = deep_insight.invoke(
            {
                "case_id": case_id,
                "topic": query,
                "question": query,
                "depth": 3,
            }
        )
        answer = raw.get("insight_report", "").strip() or "No insight report returned."
        timings_ms = raw.get("timings_ms", {}) if isinstance(raw.get("timings_ms"), dict) else {}
        partial_results = False
    else:
        return {
            "answer": f"Unsupported mode '{mode}'. Use one of: search, research, insight.",
            "metadata": {
                "mode": normalized_mode,
                "timings_ms": {},
                "citations": [],
                "thread_id": thread_id,
                "partial_results": False,
            },
        }

    citations = _extract_citations(raw)
    metadata = {
        "mode": normalized_mode,
        "timings_ms": timings_ms,
        "citations": citations,
        "thread_id": thread_id,
        "partial_results": partial_results,
    }
    metadata_json = json.dumps(metadata, ensure_ascii=True)
    rendered_answer = f"{answer}\n\n[META]{metadata_json}"
    return {
        "answer": rendered_answer,
        "metadata": metadata,
        "raw_result": raw,
    }


@tool
def search_and_build_corpus(case_id: str, topic: str, num_searches: int = 3) -> dict[str, Any]:
    """Run multiple web searches on a topic, then save all results as documents in Neo4j.

    This is the core corpus-building tool: search the web -> parse results ->
    chunk -> embed -> extract entities -> store in Neo4j graph.

    Args:
        case_id: Investigation case ID
        topic: Research topic to investigate
        num_searches: Number of different search angles (1-6)

    Returns:
        dict with corpus building stats
    """
    num_searches = max(1, min(num_searches, 6))
    timings_ms = {
        "plan_queries": 0,
        "web_search_total": 0,
        "ingest_total": 0,
    }

    # Step 1: Plan diverse search queries
    queries, timings_ms["plan_queries"] = _plan_search_queries(topic, num_searches)

    # Step 2: Execute real web searches
    search_results, timings_ms["web_search_total"] = _run_web_searches(queries, max_tokens=3000)

    successful = [sr for sr in search_results if "error" not in sr and sr.get("text", "").strip()]
    if not successful:
        return {
            "case_id": case_id,
            "error": "All web searches failed",
            "queries": queries,
            "timings_ms": timings_ms,
        }

    # Step 3: Ingest web search results as documents into Neo4j
    t0 = monotonic()
    ingestor = DocumentIngestor()
    store = get_neo4j_store()
    store.upsert_case(case_id, topic=topic)

    total_chunks = 0
    total_entities = 0
    docs_created = 0

    for sr in successful:
        text = sr["text"]
        doc_id = f"web_{uuid.uuid4().hex[:12]}"
        filename = f"web_search_{sr['search_index']}_{case_id}.txt"

        store.upsert_document(
            case_id=case_id,
            doc_id=doc_id,
            filename=filename,
            mime_type="text/plain",
            source=f"web_search: {sr['query'][:100]}",
        )
        docs_created += 1

        chunks = ingestor.chunk_text(text)
        if not chunks:
            continue

        chunk_ids = [f"chk_{uuid.uuid4().hex}" for _ in chunks]
        embeddings = ingestor.embed_texts(chunks)
        chunk_rows: list[dict[str, Any]] = []
        mention_rows: list[dict[str, Any]] = []

        for idx, chunk_text in enumerate(chunks):
            chunk_rows.append({
                "chunk_id": chunk_ids[idx],
                "text": chunk_text,
                "embedding": embeddings[idx],
                "offset": idx,
                "page": 0,
            })
            total_chunks += 1

            entities = ingestor.extract_entities(chunk_text)
            for ent in entities:
                mention_rows.append({
                    "chunk_id": chunk_ids[idx],
                    "entity_id": f"ent_{uuid.uuid4().hex}",
                    "entity_type": ent["type"],
                    "value": ent["value"],
                    "normalized": ent["value"].lower(),
                    "confidence": ent["confidence"],
                })
                total_entities += 1

        store.upsert_chunks_bulk(case_id=case_id, doc_id=doc_id, items=chunk_rows)
        store.upsert_entity_mentions_bulk(case_id=case_id, items=mention_rows)

    # Step 4: Auto-link entities with matching normalized values
    links_created = store.auto_link_related_entities(case_id)
    timings_ms["ingest_total"] = _elapsed_ms(t0)

    return {
        "case_id": case_id,
        "topic": topic,
        "queries_executed": queries,
        "documents_created": docs_created,
        "chunks_indexed": total_chunks,
        "entities_extracted": total_entities,
        "entity_links_created": links_created,
        "search_results_summary": [
            {"query": sr["query"], "has_results": "error" not in sr}
            for sr in search_results
        ],
        "counts": {
            "documents": docs_created,
            "chunks": total_chunks,
            "entities": total_entities,
            "entity_links": links_created,
            "successful_searches": len(successful),
        },
        "timings_ms": timings_ms,
    }


@tool
def query_case(case_id: str, question: str, k: int = 8) -> dict[str, Any]:
    """Retrieve and summarize internal evidence from Neo4j vector index.

    Searches the corpus built from web research + uploaded docs.

    Args:
        case_id: Investigation case ID
        question: Analyst question
        k: Number of candidate chunks to retrieve

    Returns:
        dict containing answer and evidence snippets
    """
    ingestor = DocumentIngestor()
    query_embedding = ingestor.embed_text(question)

    store = get_neo4j_store()
    chunks = store.query_similar_chunks(case_id=case_id, embedding=query_embedding, k=k)
    chunk_ids = [row["chunk_id"] for row in chunks]
    neighbors = store.get_entity_neighbors(case_id=case_id, chunk_ids=chunk_ids, limit=20)

    if not chunks:
        return {
            "answer": "No evidence found for this case. Run web search or upload documents first.",
            "evidence": [],
            "neighbors": [],
        }

    evidence_payload = []
    for idx, row in enumerate(chunks, start=1):
        text = (row.get("text") or "").strip().replace("\n", " ")[:500]
        evidence_payload.append({
            "index": idx,
            "doc_id": row.get("doc_id"),
            "chunk_id": row.get("chunk_id"),
            "score": row.get("score"),
            "text": text,
        })

    key_points = []
    for ev in evidence_payload[:5]:
        snippet = (ev["text"] or "")[:200]
        key_points.append(f"[{ev['index']}] {snippet}")

    answer = (
        "Evidence from corpus:\n" + "\n".join(key_points)
        if key_points
        else "Evidence exists but could not be summarized."
    )

    return {
        "answer": answer,
        "confidence": "high" if len(evidence_payload) >= 4 else ("medium" if len(evidence_payload) >= 2 else "low"),
        "evidence": evidence_payload,
        "neighbors": neighbors,
    }


@tool
def find_entity_relationships(case_id: str, entity_value: str = "", limit: int = 30) -> dict[str, Any]:
    """Discover relationships between entities in the Neo4j knowledge graph.

    Use this to find hidden connections, co-occurrences, and networks.

    Args:
        case_id: Investigation case ID
        entity_value: Optional specific entity to focus on (empty = all)
        limit: Max relationships to return

    Returns:
        dict with entities, relationships, and connection patterns
    """
    store = get_neo4j_store()
    if entity_value.strip():
        relationships = store.find_entity_connections(case_id, entity_value.strip(), limit)
    else:
        relationships = store.get_all_entity_relationships(case_id, limit)
    entity_summary = store.get_entity_summary(case_id)

    return {
        "case_id": case_id,
        "focus_entity": entity_value or "(all)",
        "relationships": relationships,
        "entity_summary": entity_summary,
        "total_relationships": len(relationships),
    }


@tool
def deep_research(case_id: str, topic: str, depth: int = 3) -> dict[str, Any]:
    """Web-only deep research pipeline: plan -> search -> synthesize.

    This mode does not use Neo4j and is optimized for a Perplexity-style flow.
    Depth controls number of parallel searches and report thoroughness.

    Args:
        case_id: Investigation case ID
        topic: Topic to deeply research
        depth: 1=quick single search, 3=thorough, 5=exhaustive multi-angle

    Returns:
        dict with full research results and synthesis
    """
    depth = max(1, min(depth, 5))
    start = monotonic()
    # Scale budgets with depth
    time_budget_seconds = 40 + depth * 30  # depth=1→70s, depth=3→130s, depth=5→190s
    deadline = start + time_budget_seconds
    search_max_tokens = 1500 + depth * 500  # depth=1→2000, depth=3→3000, depth=5→4000
    synth_max_tokens = 700 + (depth - 1) * 500  # depth=1→700, depth=3→1700, depth=5→2700
    planned_searches = depth  # depth directly controls number of searches
    timings_ms = {
        "plan_queries": 0,
        "web_search_total": 0,
        "synthesis": 0,
    }

    # Step 1: Plan and execute web searches under time budget
    t0 = monotonic()
    if depth <= 1:
        queries = _plan_search_queries_fast(topic, planned_searches)
    else:
        queries, _ = _plan_search_queries(topic, planned_searches)
    timings_ms["plan_queries"] = _elapsed_ms(t0)

    search_results, timings_ms["web_search_total"], budget_exhausted = _run_web_searches_with_budget(
        queries=queries,
        max_tokens=search_max_tokens,
        deadline=deadline,
        aggressive_mode=True,
    )
    successful = [sr for sr in search_results if "error" not in sr and sr.get("text", "").strip()]
    completed_searches = len(search_results)
    partial_results = budget_exhausted or completed_searches < planned_searches

    # Step 2: Synthesize with Venice LLM
    t0 = monotonic()
    budget_note = (
        "Note: This run returned partial coverage because the internal time budget was reached."
        if partial_results
        else "Coverage appears complete for planned searches."
    )
    synth_prompt = (
        "You are an expert analyst producing a deep web-research report.\n"
        "Synthesize the following web findings into a comprehensive, well-structured report.\n\n"
        "Rules:\n"
        "- Every claim must be grounded in the evidence provided\n"
        "- Clearly separate FACTS from INFERENCES\n"
        "- Include confidence levels (high/medium/low) for each finding\n"
        "- Include source URLs whenever available\n"
        "- Note any contradictions or gaps in evidence\n\n"
        f"TOPIC: {topic}\n\n"
        f"BUDGET STATUS: {budget_note}\n\n"
        f"SEARCH QUERIES USED:\n{json.dumps(queries, indent=1)}\n\n"
        f"WEB FINDINGS:\n{json.dumps(successful[:6], indent=1)}\n\n"
        "Write a thorough research report in plain text with clear sections."
    )

    if successful:
        report = _venice_chat(
            messages=[{"role": "user", "content": synth_prompt}],
            model=os.getenv("VENICE_MODEL", "deepseek-v3.2"),
            temperature=0.2,
            max_tokens=synth_max_tokens,
        )
    else:
        report = (
            "No usable web results were returned within the time budget. "
            "Try a narrower topic or run again."
        )
    timings_ms["synthesis"] = _elapsed_ms(t0)
    trace_id = uuid.uuid4().hex[:8]
    print(
        f"[RESEARCH][TIMING][{trace_id}] plan={timings_ms['plan_queries']}ms "
        f"search={timings_ms['web_search_total']}ms synth={timings_ms['synthesis']}ms "
        f"planned={planned_searches} completed={completed_searches} "
        f"search_tokens={search_max_tokens} synth_tokens={synth_max_tokens} "
        f"budget_exhausted={budget_exhausted}"
    )

    return {
        "case_id": case_id,
        "topic": topic,
        "report": report,
        "queries_used": queries,
        "web_results_count": len(successful),
        "search_results_summary": [
            {"query": sr["query"], "has_results": "error" not in sr}
            for sr in search_results
        ],
        "mode": "web_only",
        "budget_exhausted": budget_exhausted,
        "completed_searches": completed_searches,
        "planned_searches": planned_searches,
        "partial_results": partial_results,
        "timings_ms": timings_ms,
    }


@tool
def deep_insight(case_id: str, topic: str, question: str = "", depth: int = 3) -> dict[str, Any]:
    """Graph-RAG insight pipeline using Neo4j: build corpus -> retrieve -> relate -> synthesize.

    If a corpus already exists for this case_id + topic, the expensive corpus-building
    step is skipped and only query/synthesis runs (fast follow-up path).
    """
    depth = max(1, min(depth, 5))
    focus_question = question.strip() or topic
    timings_ms = {
        "plan_queries": 0,
        "web_search_total": 0,
        "ingest_total": 0,
        "query_case": 0,
        "relationships": 0,
        "synthesis": 0,
    }

    # --- Check if corpus already exists for this case+topic ---
    store = get_neo4j_store()
    corpus_check = store.check_corpus_exists(case_id, topic)
    corpus_reused = corpus_check.get("has_corpus", False)
    corpus_result: dict[str, Any] = {}

    if corpus_reused:
        print(f"[INSIGHT] Reusing existing corpus for case={case_id} "
              f"(docs={corpus_check['doc_count']}, chunks={corpus_check['chunk_count']})")
        corpus_result = {
            "documents_created": 0,
            "chunks_indexed": 0,
            "entities_extracted": 0,
            "entity_links_created": 0,
            "queries_executed": [],
        }
    else:
        print(f"[INSIGHT] Building new corpus for case={case_id} topic={topic[:80]}")
        t0 = monotonic()
        corpus_result = search_and_build_corpus.invoke({
            "case_id": case_id,
            "topic": topic,
            "num_searches": depth + 1,
        })
        timings_ms["plan_queries"] = int(corpus_result.get("timings_ms", {}).get("plan_queries", 0))
        timings_ms["web_search_total"] = int(corpus_result.get("timings_ms", {}).get("web_search_total", 0))
        timings_ms["ingest_total"] = int(corpus_result.get("timings_ms", {}).get("ingest_total", _elapsed_ms(t0)))

    # --- Run query_case and find_entity_relationships in parallel ---
    t0 = monotonic()
    with ThreadPoolExecutor(max_workers=2) as executor:
        ev_future = executor.submit(
            query_case.invoke,
            {"case_id": case_id, "question": focus_question, "k": 12},
        )
        rel_future = executor.submit(
            find_entity_relationships.invoke,
            {"case_id": case_id, "entity_value": "", "limit": 30},
        )
        evidence = ev_future.result()
        relationships = rel_future.result()
    timings_ms["query_case"] = _elapsed_ms(t0)
    timings_ms["relationships"] = timings_ms["query_case"]  # ran in parallel, same wall-clock

    t0 = monotonic()
    synth_prompt = (
        "You are an expert analyst producing a graph-RAG insight report.\n"
        "Use corpus evidence and entity relationships to surface non-obvious insights.\n\n"
        "Rules:\n"
        "- Every claim must be grounded in evidence\n"
        "- Separate FACTS and INFERENCES\n"
        "- Provide confidence levels\n"
        "- Highlight connections, clusters, and anomalies\n\n"
        f"TOPIC: {topic}\n"
        f"QUESTION: {focus_question}\n\n"
        f"EVIDENCE:\n{json.dumps(evidence.get('evidence', [])[:10], indent=1)}\n\n"
        f"RELATIONSHIPS:\n{json.dumps(relationships.get('relationships', [])[:20], indent=1)}\n\n"
        f"ENTITY SUMMARY:\n{json.dumps(relationships.get('entity_summary', [])[:20], indent=1)}\n\n"
        "Return a concise but thorough insight report."
    )
    report = _venice_chat(
        messages=[{"role": "user", "content": synth_prompt}],
        model=os.getenv("VENICE_MODEL", "deepseek-v3.2"),
        temperature=0.2,
    )
    timings_ms["synthesis"] = _elapsed_ms(t0)

    return {
        "case_id": case_id,
        "topic": topic,
        "question": focus_question,
        "insight_report": report,
        "corpus_reused": corpus_reused,
        "corpus_stats": {
            "documents_created": corpus_result.get("documents_created", 0),
            "chunks_indexed": corpus_result.get("chunks_indexed", 0),
            "entities_extracted": corpus_result.get("entities_extracted", 0),
            "entity_links": corpus_result.get("entity_links_created", 0),
        },
        "existing_corpus": {
            "doc_count": corpus_check.get("doc_count", 0),
            "chunk_count": corpus_check.get("chunk_count", 0),
        } if corpus_reused else None,
        "evidence_count": len(evidence.get("evidence", [])),
        "relationship_count": relationships.get("total_relationships", 0),
        "entity_summary": relationships.get("entity_summary", []),
        "queries_used": corpus_result.get("queries_executed", []),
        "mode": "graph_rag",
        "timings_ms": timings_ms,
    }


@tool
def insight_chat(case_id: str, question: str) -> dict[str, Any]:
    """Fast follow-up query against an existing Neo4j corpus (no corpus building).

    Use this after deep_insight has already built a corpus for the case_id.
    Retrieves evidence via vector search + entity relationships, then synthesizes.

    Args:
        case_id: Investigation case ID (must have existing corpus)
        question: Follow-up question to ask about the corpus

    Returns:
        dict with answer, evidence, and synthesis
    """
    t0_total = monotonic()
    store = get_neo4j_store()
    corpus_check = store.check_corpus_exists(case_id)
    if not corpus_check.get("has_corpus"):
        return {
            "case_id": case_id,
            "error": "No corpus found for this case. Run Deep Insight first to build one.",
            "has_corpus": False,
        }

    timings_ms = {"query_case": 0, "relationships": 0, "synthesis": 0}

    # Run query + relationships in parallel
    t0 = monotonic()
    with ThreadPoolExecutor(max_workers=2) as executor:
        ev_future = executor.submit(
            query_case.invoke,
            {"case_id": case_id, "question": question, "k": 12},
        )
        rel_future = executor.submit(
            find_entity_relationships.invoke,
            {"case_id": case_id, "entity_value": "", "limit": 30},
        )
        evidence = ev_future.result()
        relationships = rel_future.result()
    timings_ms["query_case"] = _elapsed_ms(t0)
    timings_ms["relationships"] = timings_ms["query_case"]

    t0 = monotonic()
    synth_prompt = (
        "You are an expert analyst answering a follow-up question using graph-RAG evidence.\n"
        "Ground every claim in the evidence provided.\n\n"
        f"QUESTION: {question}\n\n"
        f"EVIDENCE:\n{json.dumps(evidence.get('evidence', [])[:10], indent=1)}\n\n"
        f"RELATIONSHIPS:\n{json.dumps(relationships.get('relationships', [])[:20], indent=1)}\n\n"
        f"ENTITY SUMMARY:\n{json.dumps(relationships.get('entity_summary', [])[:20], indent=1)}\n\n"
        "Provide a thorough, evidence-grounded answer."
    )
    report = _venice_chat(
        messages=[{"role": "user", "content": synth_prompt}],
        model=os.getenv("VENICE_MODEL", "deepseek-v3.2"),
        temperature=0.2,
    )
    timings_ms["synthesis"] = _elapsed_ms(t0)

    return {
        "case_id": case_id,
        "question": question,
        "answer": report,
        "evidence_count": len(evidence.get("evidence", [])),
        "relationship_count": relationships.get("total_relationships", 0),
        "entity_summary": relationships.get("entity_summary", []),
        "existing_corpus": {
            "doc_count": corpus_check.get("doc_count", 0),
            "chunk_count": corpus_check.get("chunk_count", 0),
            "topic": corpus_check.get("stored_topic", ""),
        },
        "mode": "insight_chat",
        "has_corpus": True,
        "timings_ms": timings_ms,
        "total_ms": _elapsed_ms(t0_total),
    }


@tool
def analyze_image_venice(
    image_base64: str,
    prompt: str = "Extract all entities, names, dates, and risk signals",
) -> dict[str, Any]:
    """Analyze an image using Venice vision model.

    Args:
        image_base64: Base64 encoded image bytes
        prompt: Analysis instruction

    Returns:
        dict with extracted text and entities
    """
    client = _build_openai_client()
    vision_model = os.getenv("VENICE_VISION_MODEL", "venice-v3-vision")
    timeout_seconds = float(os.getenv("VENICE_TIMEOUT_SECONDS", "45"))

    response = client.chat.completions.create(
        model=vision_model,
        temperature=0,
        timeout=timeout_seconds,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"{prompt}\n\n"
                            "Extract ALL text visible in the image.\n"
                            "List every person name, organization, date, amount, location, "
                            "email, phone number you can identify.\n"
                            "Return detailed plain text findings."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}},
                ],
            }
        ],
    )
    return {
        "findings": response.choices[0].message.content or "No findings.",
        "model": vision_model,
    }


@tool
def build_case_brief(case_id: str, objective: str) -> dict[str, Any]:
    """Build a final analyst brief by combining all corpus evidence and relationships.

    Args:
        case_id: Investigation case ID
        objective: Brief objective / question

    Returns:
        dict with structured case brief
    """
    evidence = query_case.invoke({"case_id": case_id, "question": objective, "k": 15})
    relationships = find_entity_relationships.invoke({"case_id": case_id, "entity_value": "", "limit": 40})

    store = get_neo4j_store()
    case_stats = store.get_case_stats(case_id)

    brief_prompt = (
        "Create a professional analyst case brief with these sections:\n"
        "1. EXECUTIVE SUMMARY\n"
        "2. KEY FINDINGS (with evidence references)\n"
        "3. ENTITY NETWORK (who/what is connected and how)\n"
        "4. SUSPICIOUS PATTERNS\n"
        "5. CONFIDENCE ASSESSMENT\n"
        "6. GAPS & RECOMMENDED NEXT STEPS\n"
        "7. SOURCES & CITATIONS\n\n"
        f"Objective: {objective}\n\n"
        f"Case Stats: {json.dumps(case_stats)}\n\n"
        f"Evidence: {json.dumps(evidence.get('evidence', [])[:10], indent=1)}\n\n"
        f"Entity Relationships: {json.dumps(relationships.get('relationships', [])[:20], indent=1)}\n\n"
        f"Entity Summary: {json.dumps(relationships.get('entity_summary', [])[:20], indent=1)}\n\n"
        "Write a thorough, professional brief. Every claim must cite evidence."
    )

    brief_text = _venice_chat(
        messages=[{"role": "user", "content": brief_prompt}],
        model=os.getenv("VENICE_MODEL", "deepseek-v3.2"),
        temperature=0.2,
    )

    return {
        "case_id": case_id,
        "objective": objective,
        "brief": brief_text,
        "case_stats": case_stats,
        "evidence_used": len(evidence.get("evidence", [])),
        "relationships_found": relationships.get("total_relationships", 0),
    }
