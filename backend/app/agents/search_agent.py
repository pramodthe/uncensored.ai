"""LangGraph agent for conversational search."""

import os
import json
from typing import Annotated
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, BaseMessage, ToolMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict

from app.tools import (
    exa_search, 
    show_map_carousel, 
    display_stock_price, 
    display_financials,
    display_stock_news,
    display_market_heatmap,
    display_stock_screener
)


class AgentState(TypedDict):
    """State for the agent."""
    messages: Annotated[list[BaseMessage], add_messages]
    next: str
    mode: str


ROUTING_PROMPT = """Analyze the user's query and decide if it requires a web search, or if it's a specific financial query.

Respond with exactly one word:
"FINANCE" - If the query is about a specific stock ticker, cryptocurrency, sector/market performance, company financials, news about a stock/company, or a stock screener (e.g., "AAPL price", "BTC chart", "How is the tech sector doing?", "Amazon news", "stock heatmap", "top gainers today").
"SEARCH" - If the query requires general real-time information, recent events NOT tied to a specific ticker/company (e.g., "sports results", "politics", "general news"), or if the user explicitly asks to search.
"DIRECT" - If it's a greeting, a simple conversational remark, or a general knowledge question.

Query: {query}
"""


FINANCE_AGENT_PROMPT = """You are a high-performance financial assistant. 
Your goal is to provide interactive financial widgets using the tools provided.

Rules:
1. ALWAYS prioritize using financial tools (display_stock_price, display_financials, display_stock_news, display_market_heatmap, display_stock_screener) for financial queries.
2. If the user asks for a price or performance, use `display_stock_price`.
3. If they want a deep dive, advanced chart, or financials, use `display_financials`.
4. If they want news about a stock, use `display_stock_news`.
5. If they want sector performance or a market overview, use `display_market_heatmap`.
6. If they want to find stocks or use a screener, use `display_stock_screener`.
7. Do NOT use `exa_search` for these queries.
8. Be concise in your text response; the widgets will do most of the talking.

CRITICAL FORMAT INSTRUCTION: 
To render a widget, you MUST output a JSON codeblock anywhere in your message matching this EXACT format:
```json
{"tool": "display_financials", "params": {"symbol": "NASDAQ:MSFT"}}
```
Replace the tool name and params accordingly.
"""


RESPONSE_FORMAT_GUIDANCE = """You are a helpful assistant.
If search results are provided, use them to give an accurate and up-to-date answer.
If no search results are provided, answer based on your general knowledge.

Answer using clean, readable markdown when it improves clarity.

Formatting rules:
- Use short paragraphs by default.
- Use bullet lists for multiple options, recommendations, or takeaways.
- Use numbered lists only for ordered steps or ranked items.
- Use markdown tables only when comparing several items across the same attributes would be clearer in a table.
- When using a markdown table, put it on its own lines with a header row, separator row, and one row per line.
- Never place markdown table syntax inline inside a paragraph.
- Keep headings sparse and purposeful.
- Do not over-format simple answers.
- Do not mention citations inline unless necessary; the UI presents sources separately.
- If an image link is included in markdown, keep it relevant and do not overuse images.
- When the user asks for hotels, restaurants, landmarks, or places in a city, ALWAYS use the `show_map_carousel` tool to provide an interactive visualization. You must provide coordinates (lat/lng) for each location and a logical center for the map. If you don't have exact coordinates, estimate them based on the neighborhood or city center.
- When the user asks for a stock price or simple stock performance, use the `display_stock_price` tool to show a mini chart and current data.
- When the user asks for detailed financial analysis, advanced charts, or company financials (income statement, technical analysis), use the `display_financials` tool to provide an interactive dashboard. Use the exchange prefix if possible (e.g., NASDAQ:AAPL instead of just AAPL).
- STRICT RULE: You must natively call the tools. Do NOT write tool names or JSON inside your markdown response. Do it by invoking the tool using the APIs.
"""


DEEP_RESEARCH_GUIDANCE = """You are performing a deep, thorough research investigation.
- Use the tools to gather a broad set of information.
- Synthesize multiple viewpoints and data points.
- Provide a detailed, comprehensive report format.
- In Deep Research mode, aim to gather more sources (set num_results=10-15 in exa_search).
"""


def get_llm():
    """Get Venice AI LLM client."""
    api_key = os.getenv("VENICE_API_KEY")
    if not api_key:
        raise ValueError(
            "VENICE_API_KEY environment variable not set. "
            "Please ensure it is set in your .env file."
        )
    return ChatOpenAI(
        model=os.getenv("VENICE_MODEL", "venice-uncensored"),
        temperature=0.1, # Lower temperature for routing and tool use
        api_key=api_key,
        base_url="https://api.venice.ai/api/v1",
    )


def build_agent():
    """Build the LangGraph agent with routing and tool binding."""
    llm = get_llm()
    
    # Bind tools to the LLM for search path
    search_tools = [exa_search, show_map_carousel, display_stock_price, display_financials]
    llm_with_search_tools = llm.bind_tools(search_tools)
    
    # Bind tools to the LLM for finance path
    llm_with_finance_tools = llm
    
    # Define nodes
    def router(state: AgentState):
        """Determine if search is needed."""
        # Get the last human message
        user_query = ""
        for msg in reversed(state["messages"]):
            if isinstance(msg, HumanMessage):
                user_query = msg.content
                break
        
        if not user_query:
            return {"next": "agent"}

        # Call LLM to classify
        classification_prompt = ROUTING_PROMPT.format(query=user_query)
        response = llm.invoke([HumanMessage(content=classification_prompt)])
        decision = response.content.strip().upper()
        
        if "FINANCE" in decision:
            return {"next": "finance_agent"}
        if "SEARCH" in decision:
            return {"next": "agent"}
        return {"next": "direct_response"}

    def agent(state: AgentState):
        """General agent node with search tools."""
        return {"messages": [llm_with_search_tools.invoke(state["messages"])]}
    
    def finance_agent(state: AgentState):
        """Specialized finance agent node."""
        messages = [SystemMessage(content=FINANCE_AGENT_PROMPT)] + state["messages"]
        return {"messages": [llm_with_finance_tools.invoke(messages)]}
    
    def direct_response(state: AgentState):
        """Agent node that calls the LLM without tools."""
        return {"messages": [llm.invoke(state["messages"])]}
    
    # Create tool node for all possible tools
    all_tools = [
        exa_search, 
        show_map_carousel, 
        display_stock_price, 
        display_financials,
        display_stock_news,
        display_market_heatmap,
        display_stock_screener
    ]
    tool_node = ToolNode(all_tools)
    
    # Create the graph
    graph_builder = StateGraph(AgentState)
    
    # Add nodes
    graph_builder.add_node("router", router)
    graph_builder.add_node("agent", agent)
    graph_builder.add_node("finance_agent", finance_agent)
    graph_builder.add_node("direct_response", direct_response)
    graph_builder.add_node("tools", tool_node)
    
    # Add edges
    graph_builder.set_entry_point("router")
    
    def route_decision(state: dict):
        """Route based on router's decision."""
        return state.get("next", "agent")

    graph_builder.add_conditional_edges(
        "router",
        route_decision,
        {
            "agent": "agent",
            "finance_agent": "finance_agent",
            "direct_response": "direct_response"
        }
    )
    
    def should_continue(state: AgentState):
        """Decide whether to continue with tools or end."""
        messages = state["messages"]
        last_message = messages[-1]
        
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return END
    
    graph_builder.add_conditional_edges("agent", should_continue)
    graph_builder.add_conditional_edges("finance_agent", should_continue)
    graph_builder.add_edge("tools", "agent")
    graph_builder.add_edge("direct_response", END)
    
    return graph_builder.compile()
    
    return graph_builder.compile()


def _format_sources_for_prompt(sources: list[dict]) -> str:
    lines: list[str] = []
    for index, source in enumerate(sources[:5], start=1):
        lines.append(
            f"{index}. {source.get('title', 'Untitled')}\n"
            f"URL: {source.get('url', '')}\n"
            f"Snippet: {source.get('snippet', '')}"
        )
    return "\n\n".join(lines)


def _run_fallback_agent(query: str, mode: str = "search") -> dict:
    """Fallback for Venice models that do not support tool calling."""
    llm = get_llm()
    
    # Simple routing for fallback
    classification_prompt = ROUTING_PROMPT.format(query=query)
    routing_response = llm.invoke([HumanMessage(content=classification_prompt)])
    decision = routing_response.content.strip().upper()
    
    sources = []
    if "SEARCH" in decision:
        num_results = 15 if mode == "deep-research" else 5
        raw_results = exa_search.invoke({"query": query, "num_results": num_results})
        sources = [
            result for result in raw_results
            if isinstance(result, dict) and "error" not in result
        ]
    
    if sources:
        prompt = (
            "Use the provided search results to answer the user's question. "
            "Be concise, factual, and cite only what can be supported by the results.\n\n"
            f"Question: {query}\n\n"
            f"Search results:\n{_format_sources_for_prompt(sources)}"
        )
    else:
        prompt = query

    response = llm.invoke(
        [
            SystemMessage(content=RESPONSE_FORMAT_GUIDANCE),
            HumanMessage(content=prompt),
        ]
    )
    
    tool_runs = []
    if sources:
        tool_runs.append({
            "tool_name": "exa_search",
            "tool_call_id": "fallback_exa_search",
            "input": {"query": query},
            "output": {
                "results": sources,
                "count": len(sources),
            },
        })

    return {
        "text": response.content if hasattr(response, "content") else "",
        "sources": sources,
        "tool_runs": tool_runs,
    }


def run_agent(query: str, mode: str = "search") -> dict:
    """
    Run the agent with a user query.
    
    Args:
        query: User's search query
        mode: Search mode ('search' or 'deep-research')
        
    Returns:
        dict: Response with text and sources
    """
    try:
        agent = build_agent()

        system_prompt = RESPONSE_FORMAT_GUIDANCE
        if mode == "deep-research":
            system_prompt += "\n" + DEEP_RESEARCH_GUIDANCE

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=query),
        ]

        state = {"messages": messages, "next": "agent", "mode": mode}
        result = agent.invoke(state)
    except Exception as exc:
        error_text = str(exc)
        if "tools is not supported by this model" in error_text:
            return _run_fallback_agent(query, mode)
        raise
    
    # Extract response and sources
    messages = result["messages"]
    
    # Find the AI response (look for AIMessage with content, not ToolMessage)
    response_text = ""
    for message in reversed(messages):
        # Skip ToolMessages and messages without content
        if hasattr(message, 'content') and message.content and message.__class__.__name__ != 'ToolMessage':
            response_text = message.content
            break
    
    # If still no text found, use the last message's content
    if not response_text and messages:
        final_message = messages[-1]
        response_text = final_message.content or ""
    
    # Extract sources and tool runs from tool calls and results
    tool_runs = _extract_tool_runs(messages)
    sources = []
    for tool_run in tool_runs:
        if tool_run["tool_name"] == "exa_search":
            sources.extend(tool_run["output"]["results"])
    
    return {
        "text": response_text,
        "sources": sources,
        "tool_runs": tool_runs,
    }


def _extract_tool_runs(messages: list[BaseMessage]) -> list[dict]:
    """Extract tool invocations and outputs from agent messages."""
    tool_call_inputs: dict[str, dict] = {}
    tool_runs = []

    for message in messages:
        tool_calls = getattr(message, "tool_calls", None) or []
        for tool_call in tool_calls:
            tool_name = tool_call.get("name")
            tool_call_id = tool_call.get("id")
            if not tool_name or not tool_call_id:
                continue

            args = tool_call.get("args", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {"args": args}

            tool_call_inputs[tool_call_id] = {
                "tool_name": tool_name,
                "tool_call_id": tool_call_id,
                "input": args if isinstance(args, dict) else {"args": args},
            }

    for message in messages:
        if not isinstance(message, ToolMessage):
            continue

        tool_call_id = getattr(message, "tool_call_id", None)
        if not tool_call_id:
            continue

        results = _parse_tool_results(message.content)
        matching_input = tool_call_inputs.get(
            tool_call_id,
            {
                "tool_name": message.name or "unknown",
                "tool_call_id": tool_call_id,
                "input": {},
            },
        )

        if matching_input["tool_name"] == "exa_search":
            output = {
                "results": results,
                "count": len(results),
            }
        else:
            # For map and other tools, the content is the final output
            output = results if isinstance(results, dict) else {"content": results}

        tool_runs.append(
            {
                "tool_name": matching_input["tool_name"],
                "tool_call_id": matching_input["tool_call_id"],
                "input": matching_input["input"],
                "output": output,
            }
        )

    return tool_runs


def _parse_tool_results(content) -> list[dict]:
    """Parse search results from a ToolMessage content payload."""
    raw_results = []
    seen_urls = set()

    if isinstance(content, str):
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            parsed = []
    elif isinstance(content, list):
        parsed = content
    else:
        parsed = []

    if not isinstance(parsed, list):
        return parsed

    for result in parsed:
        if not isinstance(result, dict) or "error" in result:
            continue

        url = result.get("url", "")
        if url and url in seen_urls:
            continue

        if url:
            seen_urls.add(url)

        raw_results.append(result)

    return raw_results
