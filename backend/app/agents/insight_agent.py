import os
import json
import networkx as nx
from typing import Annotated, Dict, List, Literal, Optional, TypedDict, Union
from typing_extensions import TypedDict

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from app.tools.exa_search import exa_search
from pypdf import PdfReader
import io

class Node(TypedDict):
    id: str
    label: str
    type: str
    properties: Dict[str, str]

class Edge(TypedDict):
    source: str
    target: str
    relation: str
    properties: Dict[str, str]

class InsightState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    document_text: str
    search_context: str
    nodes: List[Node]
    edges: List[Edge]
    query: str
    response: str

def get_llm():
    api_key = os.getenv("VENICE_API_KEY")
    return ChatOpenAI(
        model=os.getenv("VENICE_MODEL", "llama-3.3-70b"),
        temperature=0.1,
        api_key=api_key,
        base_url="https://api.venice.ai/api/v1",
    )

KG_EXTRACTION_PROMPT = """Extract a Knowledge Graph from the following text. 
Focus on key entities (People, Organizations, Concepts, Technologies, Events) and their relationships.

Return ONLY a JSON object with "nodes" and "edges" lists.
Node format: {"id": "unique_id", "label": "Display Name", "type": "Entity Type"}
Edge format: {"source": "node_id_1", "target": "node_id_2", "relation": "Type of Relationship"}

TEXT:
{text}
"""

def extract_text_from_pdf(content: bytes) -> str:
    reader = PdfReader(io.BytesIO(content))
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return text

def kg_construction_node(state: InsightState) -> Dict:
    llm = get_llm()
    combined_text = f"DOCUMENT CONTENT:\n{state['document_text']}\n\nSEARCH CONTEXT:\n{state['search_context']}"
    
    # We might need to chunk the text if it's too long
    prompt = KG_EXTRACTION_PROMPT.format(text=combined_text[:10000]) # Simple truncation for now
    
    response = llm.invoke([HumanMessage(content=prompt)])
    try:
        # Clean response to handle potential markdown code blocks
        content = response.content.replace("```json", "").replace("```", "").strip()
        data = json.loads(content)
        return {"nodes": data.get("nodes", []), "edges": data.get("edges", [])}
    except Exception as e:
        print(f"Error parsing KG: {e}")
        return {"nodes": [], "edges": []}

def search_enrichment_node(state: InsightState) -> Dict:
    # Use document summary or key terms for search
    query = state['document_text'][:200] # Simple heuristic
    results = exa_search.invoke({"query": query, "num_results": 5})
    
    context = ""
    if isinstance(results, list):
        for r in results:
            if isinstance(r, dict):
                context += f"Source: {r.get('url')}\nContent: {r.get('snippet')}\n\n"
    
    return {"search_context": context}

def graph_rag_chat_node(state: InsightState) -> Dict:
    llm = get_llm()
    
    # Simple GraphRAG: Include the entire graph as context (for small graphs)
    # Or find relevant nodes based on query
    graph_context = "KNOWLEDGE GRAPH:\n"
    for node in state['nodes']:
        graph_context += f"- Node: {node['label']} ({node['type']})\n"
    for edge in state['edges']:
        graph_context += f"- Relation: {edge['source']} -> {edge['relation']} -> {edge['target']}\n"
        
    prompt = f"""You are a GraphRAG assistant. Use the Knowledge Graph and document context to answer the user query.
    
    GRAPH CONTEXT:
    {graph_context}
    
    DOCUMENT CONTEXT:
    {state['document_text'][:2000]}
    
    USER QUERY: {state['query']}
    """
    
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"response": response.content, "messages": [response]}

def build_insight_graph():
    builder = StateGraph(InsightState)
    
    builder.add_node("enrich", search_enrichment_node)
    builder.add_node("construct", kg_construction_node)
    builder.add_node("chat", graph_rag_chat_node)
    
    builder.set_entry_point("enrich")
    builder.add_edge("enrich", "construct")
    builder.add_edge("construct", "chat") # For initial analysis
    builder.add_edge("chat", END)
    
    return builder.compile()

# Global instances for simplicity in this demo
_graph = None

def get_insight_app():
    global _graph
    if _graph is None:
        _graph = build_insight_graph()
    return _graph

def run_insight_pipeline(text: str, query: str = "Summarize the key insights from this document.") -> Dict:
    app = get_insight_app()
    initial_state = {
        "messages": [],
        "document_text": text,
        "search_context": "",
        "nodes": [],
        "edges": [],
        "query": query,
        "response": ""
    }
    return app.invoke(initial_state)
