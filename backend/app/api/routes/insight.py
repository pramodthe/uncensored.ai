from fastapi import APIRouter, UploadFile, File, HTTPException, Body
from typing import Any, Dict, List, Optional
from app.agents.insight_agent import run_insight_pipeline, extract_text_from_pdf
import uuid

router = APIRouter(prefix='/api/insight', tags=['insight'])

# In-memory store for demo purposes
# In a real app, this would be a database or vector store + graph store
INSIGHT_STORE: Dict[str, Any] = {}

@router.post('/upload')
async def upload_document(file: UploadFile = File(...)):
    """Upload a document and build the Knowledge Graph."""
    if not file.filename.endswith(('.pdf', '.txt')):
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported")
    
    content = await file.read()
    if file.filename.endswith('.pdf'):
        text = extract_text_from_pdf(content)
    else:
        text = content.decode('utf-8')
    
    # Run the pipeline
    session_id = str(uuid.uuid4())
    result = run_insight_pipeline(text)
    
    # Store results
    INSIGHT_STORE[session_id] = {
        "text": text,
        "nodes": result.get("nodes", []),
        "edges": result.get("edges", []),
        "response": result.get("response", ""),
        "messages": result.get("messages", [])
    }
    
    return {
        "sessionId": session_id,
        "summary": result.get("response", ""),
        "nodeCount": len(result.get("nodes", [])),
        "edgeCount": len(result.get("edges", []))
    }

@router.get('/graph/{session_id}')
async def get_graph(session_id: str):
    """Get the Knowledge Graph for a session."""
    if session_id not in INSIGHT_STORE:
        raise HTTPException(status_code=404, detail="Session not found")
    
    data = INSIGHT_STORE[session_id]
    return {
        "nodes": data["nodes"],
        "edges": data["edges"]
    }

@router.post('/chat/{session_id}')
async def chat_with_insight(session_id: str, payload: Dict[str, str] = Body(...)):
    """Chat with the Knowledge Graph and document context."""
    if session_id not in INSIGHT_STORE:
        raise HTTPException(status_code=404, detail="Session not found")
    
    query = payload.get("query", "")
    if not query:
        raise HTTPException(status_code=400, detail="Query is required")
    
    data = INSIGHT_STORE[session_id]
    
    # Re-run part of the pipeline or a dedicated chat node
    from app.agents.insight_agent import get_insight_app
    app = get_insight_app()
    
    state = {
        "messages": data["messages"],
        "document_text": data["text"],
        "nodes": data["nodes"],
        "edges": data["edges"],
        "query": query,
        "search_context": "", # Could be updated
        "response": ""
    }
    
    result = app.invoke(state)
    
    # Update messages in store
    INSIGHT_STORE[session_id]["messages"] = result["messages"]
    
    return {
        "response": result["response"],
        "sources": [] # GraphRAG sources could be added here
    }
