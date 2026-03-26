"""Chat orchestration service."""

from __future__ import annotations

from typing import Any, Dict, Optional

from app.agents import run_agent
from app.core.config import Settings
from app.domain.followups.generation import generate_follow_ups, generate_refinements
from app.domain.generative_ui.comparison import build_product_comparison_ui
from app.domain.generative_ui.stocks import build_stock_ui
from app.domain.generative_ui.weather import build_weather_ui
from app.domain.generative_ui.map import build_map_ui
from app.domain.offers.targeting import resolve_offer_target
from app.domain.products.extraction import build_product_cards
from app.domain.search.normalization import normalize_products, normalize_sources, normalize_tool_runs
from app.integrations.zeroclick.client import broadcast_search_signal
from app.services.sponsored_offers_service import build_sponsored_offers_meta, select_sponsored_offers


def build_chat_payload(user_message: str, request_context: Dict[str, Optional[str]], settings: Settings, mode: str = "search") -> dict[str, Any]:
    result = run_agent(user_message, mode=mode)
    text = result.get('text', '')
    sources = normalize_sources(result.get('sources', []))
    tool_runs = normalize_tool_runs(result.get('tool_runs', []))
    
    # Extract hallucinated tool JSON blocks from text
    import re, json
    
    # Match patterns like:
    # {"tool": "display_financials", "params": {"...": "..."}}
    json_blocks = re.findall(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', text)
    if not json_blocks:
        # Also try grabbing bare JSON that has tool and params or type
        json_blocks = re.findall(r'(\{[\s\n]*"tool"[\s]*:[\s]*"[^"]+"[\s\S]*?\})', text)
    
    # Also handle the display_financials: { ... } format
    # Import the actual tool functions to execute them
    from app.tools.stock_tools import (
        display_stock_price, 
        display_financials, 
        display_stock_news, 
        display_market_heatmap, 
        display_stock_screener
    )
    
    tools_map = {
        "display_stock_price": display_stock_price,
        "display_financials": display_financials,
        "display_stock_news": display_stock_news,
        "display_market_heatmap": display_market_heatmap,
        "display_stock_screener": display_stock_screener
    }

    def execute_tool_safe(name, params):
        if name in tools_map:
            try:
                return tools_map[name].invoke(params)
            except Exception:
                pass
        return params

    # Also handle the display_financials: { ... } format
    named_blocks = re.findall(r'(display_[a-z_]+)\s*:\s*(\{[\s\S]*?\})', text)
    for t_name, t_body in named_blocks:
        try:
            params = json.loads(t_body)
            output = execute_tool_safe(t_name, params)
            tool_runs.append({
                "tool_name": t_name,
                "tool_call_id": f"tc_{len(tool_runs)}",
                "input": params,
                "output": output
            })
            text = text.replace(f"{t_name}: {t_body}", "")
        except:
            pass

    for block in json_blocks:
        try:
            data = json.loads(block)
            if "tool" in data:
                tool_name = data["tool"]
                params = data.get("params", data.get("input", {}))
                
                if not any(tr["tool_name"] == tool_name for tr in tool_runs):
                    output = execute_tool_safe(tool_name, params)
                    tool_runs.append({
                        "tool_name": tool_name,
                        "tool_call_id": f"tc_{len(tool_runs)}",
                        "input": params,
                        "output": output
                    })
                # Strip it from text
                text = text.replace(f"```json\n{block}\n```", "")
                text = text.replace(f"```\n{block}\n```", "")
                text = text.replace(block, "")
        except Exception:
            pass
            
    # Clean up empty code blocks and trim
    text = re.sub(r'```(?:json)?\s*```', '', text)
    text = text.strip()

    products = normalize_products(build_product_cards(sources))
    comparison_ui = build_product_comparison_ui(user_message, text, sources)
    weather_ui = build_weather_ui(user_message)
    stock_ui = build_stock_ui(user_message)
    map_ui = build_map_ui(user_message, sources)
    offer_target = resolve_offer_target(user_message, text, sources, tool_runs)
    offer_selection = select_sponsored_offers(offer_target, request_context, settings)
    if offer_selection.target and offer_selection.target.signals:
        broadcast_search_signal(offer_selection.target.signals, request_context, settings)

    return {
        'text': text,
        'sources': sources,
        'tool_runs': tool_runs,
        'products': products,
        'comparisonUi': comparison_ui,
        'weatherUi': weather_ui,
        'stockUi': stock_ui,
        'mapUi': map_ui,
        'sponsoredOffers': offer_selection.offers,
        'sponsoredOffersMeta': build_sponsored_offers_meta(offer_selection),
        'followUpSuggestions': generate_follow_ups(user_message),
        'refinements': generate_refinements(user_message, sources),
    }
