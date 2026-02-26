"""
Deep Investigation Agent - FastAPI Server.

Search-first architecture: web search -> corpus building -> Neo4j analysis.
Venice AI for search, embeddings, LLM. Neo4j for knowledge graph.
"""

import asyncio
import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import build_agent_graph
from neo4j_store import Neo4jStore
from tools import deep_insight, deep_research, insight_chat, web_search_venice

load_dotenv()


def create_app() -> FastAPI:
    """Create FastAPI app with all investigation endpoints."""
    app = FastAPI(
        title="Deep Investigation Agent",
        description="Search-first deep research with Venice AI + Neo4j knowledge graph",
        version="2.0.0",
    )

    origins = [o.strip() for o in os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,*").split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    api_timeout_seconds = float(os.getenv("API_REQUEST_TIMEOUT_SECONDS", "300"))

    async def _run_blocking(label: str, fn, *args, **kwargs):
        """Run sync IO/CPU work safely off the event loop with a bounded timeout."""
        try:
            return await asyncio.wait_for(
                run_in_threadpool(fn, *args, **kwargs),
                timeout=api_timeout_seconds,
            )
        except asyncio.TimeoutError as exc:
            trace_id = uuid.uuid4().hex[:10]
            print(f"[{label}][TIMEOUT][{trace_id}] timeout={api_timeout_seconds}s")
            raise HTTPException(
                status_code=504,
                detail=f"{label} timed out after {int(api_timeout_seconds)}s (trace={trace_id})",
            ) from exc

    # ---- Request models ----

    class SearchRequest(BaseModel):
        query: str

    class ResearchRequest(BaseModel):
        case_id: str
        topic: str
        depth: int = 3  # 1=quick, 3=thorough, 5=exhaustive

    class InsightRequest(BaseModel):
        case_id: str
        topic: str
        question: str = ""
        depth: int = 3

    class InsightChatRequest(BaseModel):
        case_id: str
        question: str

    # ---- AG-UI / CopilotKit endpoint ----
    try:
        from ag_ui.core.types import RunAgentInput
        from ag_ui.encoder import EventEncoder
        from ag_ui_langgraph import LangGraphAgent, add_langgraph_fastapi_endpoint
        from fastapi.responses import StreamingResponse

        graph = build_agent_graph()
        langgraph_agent = LangGraphAgent(
            name="research_assistant",
            graph=graph,
            description="Deep investigation assistant with search/research/insight mode routing",
        )
        add_langgraph_fastapi_endpoint(
            app=app,
            agent=langgraph_agent,
            path="/copilotkit",
        )

        async def _stream_agent(input_data: RunAgentInput, request: Request):
            accept_header = request.headers.get("accept")
            encoder = EventEncoder(accept=accept_header)

            async def event_generator():
                async for event in langgraph_agent.run(input_data):
                    yield encoder.encode(event)

            return StreamingResponse(
                event_generator(),
                media_type=encoder.get_content_type(),
            )

        @app.get("/copilotkit/info")
        async def copilotkit_info():
            # Compatibility endpoint for CopilotKit runtimes that discover agents via /info.
            return {
                "name": "deep-investigation-runtime",
                "version": "2.0.0",
                "agents": [
                    {
                        "id": langgraph_agent.name,
                        "name": langgraph_agent.name,
                        "description": langgraph_agent.description,
                    }
                ],
            }

        @app.post("/copilotkit/agent/{agent_id}/run")
        async def copilotkit_agent_run(agent_id: str, input_data: RunAgentInput, request: Request):
            if agent_id != langgraph_agent.name:
                raise HTTPException(status_code=404, detail="Agent not found")
            return await _stream_agent(input_data, request)

        @app.post("/copilotkit/agent/{agent_id}/connect")
        async def copilotkit_agent_connect(agent_id: str, input_data: RunAgentInput, request: Request):
            if agent_id != langgraph_agent.name:
                raise HTTPException(status_code=404, detail="Agent not found")
            return await _stream_agent(input_data, request)

        print("[AGUI] LangGraph endpoint enabled at /copilotkit")
    except Exception as exc:
        # Keep core REST APIs available even if AG-UI agent boot fails in tests/dev.
        print(f"[AGUI][WARN] AG-UI endpoint not initialized: {exc}")

    # ---- Endpoints ----

    @app.on_event("startup")
    async def init_schema():
        """Initialize Neo4j schema once at startup to avoid hot-path overhead."""
        try:
            store = await _run_blocking("SCHEMA", Neo4jStore)
            try:
                await _run_blocking("SCHEMA", store.ensure_schema)
                print("[SCHEMA] Neo4j schema ensured")
            finally:
                await _run_blocking("SCHEMA", store.close)
        except Exception as exc:
            print(f"[SCHEMA][WARN] Failed to ensure schema on startup: {exc}")

    @app.get("/health")
    async def health_check():
        return {"status": "ok", "version": "2.0.0"}

    @app.post("/search")
    async def search_web(payload: SearchRequest):
        """Run a real web search using Venice AI."""
        try:
            return await _run_blocking("SEARCH", web_search_venice.invoke, {"query": payload.query})
        except HTTPException:
            raise
        except Exception as exc:
            trace_id = uuid.uuid4().hex[:10]
            print(f"[SEARCH][ERROR][{trace_id}] {exc}")
            raise HTTPException(status_code=500, detail=f"Web search failed (trace={trace_id})") from exc

    @app.post("/research")
    async def run_deep_research(payload: ResearchRequest):
        """Run web-only deep research pipeline."""
        try:
            return await _run_blocking(
                "RESEARCH",
                deep_research.invoke,
                {"case_id": payload.case_id, "topic": payload.topic, "depth": payload.depth},
            )
        except HTTPException:
            raise
        except Exception as exc:
            trace_id = uuid.uuid4().hex[:10]
            print(f"[RESEARCH][ERROR][{trace_id}] {exc}")
            raise HTTPException(status_code=500, detail=f"Research failed (trace={trace_id})") from exc

    @app.post("/insight")
    async def run_deep_insight(payload: InsightRequest):
        """Run Neo4j graph-RAG deep insight pipeline."""
        try:
            return await _run_blocking(
                "INSIGHT",
                deep_insight.invoke,
                {
                    "case_id": payload.case_id,
                    "topic": payload.topic,
                    "question": payload.question,
                    "depth": payload.depth,
                },
            )
        except HTTPException:
            raise
        except Exception as exc:
            trace_id = uuid.uuid4().hex[:10]
            print(f"[INSIGHT][ERROR][{trace_id}] {exc}")
            raise HTTPException(status_code=500, detail=f"Insight failed (trace={trace_id})") from exc

    @app.get("/insight/{case_id}/graph")
    async def insight_graph(case_id: str, limit: int = 350):
        """Get graph data for Deep Insight visualization."""
        store = await _run_blocking("INSIGHT_GRAPH", Neo4jStore)
        try:
            return await _run_blocking("INSIGHT_GRAPH", store.get_graph_data, case_id, limit)
        finally:
            await _run_blocking("INSIGHT_GRAPH", store.close)

    @app.post("/insight/chat")
    async def run_insight_chat(payload: InsightChatRequest):
        """Fast follow-up query against existing corpus (no corpus building)."""
        try:
            return await _run_blocking(
                "INSIGHT_CHAT",
                insight_chat.invoke,
                {"case_id": payload.case_id, "question": payload.question},
            )
        except HTTPException:
            raise
        except Exception as exc:
            trace_id = uuid.uuid4().hex[:10]
            print(f"[INSIGHT_CHAT][ERROR][{trace_id}] {exc}")
            raise HTTPException(status_code=500, detail=f"Insight chat failed (trace={trace_id})") from exc

    return app


def main():
    """Run the FastAPI server."""
    app = create_app()

    import uvicorn

    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", "8123"))

    print(f"[SERVER] Starting Deep Investigation server on {host}:{port}")
    print("[SERVER] Endpoints: /search, /research, /insight, /insight/chat, /insight/{case_id}/graph, /copilotkit")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
