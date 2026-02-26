"""
Deep Investigation Assistant Agent.

Coordinates web research, corpus building, entity analysis,
and evidence synthesis using Venice AI + Neo4j.
"""

import os

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI

from tools import dispatch_mode_request

load_dotenv()


MAIN_SYSTEM_PROMPT = (
    "You are the chat orchestrator for a Perplexity-style research app.\n\n"
    "For every user turn:\n"
    "1) Extract mode from user text prefix `MODE:<search|research|insight>`.\n"
    "2) Extract case id from user text prefix `CASE_ID:<value>`.\n"
    "3) Extract thread id from user text prefix `THREAD_ID:<value>` if present.\n"
    "4) Extract the actual user query after `QUERY:`.\n"
    "5) Call dispatch_mode_request exactly once.\n"
    "6) Return only the `answer` field from the tool result.\n\n"
    "Never fabricate data and never skip the tool call."
)


def build_agent_graph():
    """Build a compiled LangGraph for AG-UI/CopilotKit chat."""
    api_key = os.environ.get("VENICE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing VENICE_API_KEY environment variable")

    base_url = os.environ.get("VENICE_BASE_URL", "https://api.venice.ai/api/v1")
    model_name = os.environ.get(
        "VENICE_AGENT_MODEL", os.environ.get("VENICE_MODEL", "deepseek-v3.2")
    )

    llm = ChatOpenAI(
        model=model_name,
        temperature=0.2,
        api_key=api_key,
        base_url=base_url,
    )

    main_tools = [dispatch_mode_request]
    agent_graph = create_deep_agent(
        model=llm,
        system_prompt=MAIN_SYSTEM_PROMPT,
        tools=main_tools,
        checkpointer=MemorySaver(),
    )

    print(f"[AGENT] Deep Investigation Agent v2 with model={model_name}")
    print(f"[AGENT] Tools: {[t.name for t in main_tools]}")

    return agent_graph.with_config({"recursion_limit": 50})


def build_agent():
    """Backward-compatible alias used by older imports."""
    return build_agent_graph()
