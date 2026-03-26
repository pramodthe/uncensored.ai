"""Stock and financial tools for the agent."""

from __future__ import annotations

import re
from typing import Any
from langchain_core.tools import tool
from app.domain.generative_ui.stocks import fetch_stock_snapshot, build_stock_fallback, KNOWN_SYMBOLS


@tool
def display_stock_price(ticker: str) -> dict:
    """
    Display the current stock price, day change, and a brief price chart for a company.
    Use this when the user asks for the current price or performance of a stock.
    
    Args:
        ticker: The stock ticker symbol (e.g., 'AAPL', 'TSLA', 'MSFT') or the company name.
    """
    # If ticker is a name, try to map it
    symbol = ticker.upper()
    if ticker.lower() in KNOWN_SYMBOLS:
        symbol = KNOWN_SYMBOLS[ticker.lower()]
    elif not re.match(r'^[A-Z]{1,6}$', symbol):
        # It's likely a company name, we'll let the agent provide the ticker if it knows it,
        # otherwise we'll try to use it as is (Yahoo Finance often handles names).
        pass

    try:
        snapshot = fetch_stock_snapshot(symbol)
        if snapshot:
            return snapshot
    except Exception:
        pass
    
    return build_stock_fallback(symbol)


@tool
def display_financials(symbol: str = "", ticker: str = "", name: str = "") -> dict:
    """
    Display an interactive financial dashboard for a company, including advanced charts,
    financial statements (income, balance sheet), and technical analysis.
    Use this when the user wants a deep dive into a company's financials or an advanced chart.
    
    Args:
        symbol: The stock ticker symbol with exchange prefix if known (e.g., 'NASDAQ:AAPL', 'NYSE:TSLA').
        ticker: Fallback for symbol.
        name: The full name of the company.
    """
    actual_sym = symbol or ticker
    if not actual_sym:
        actual_sym = "NASDAQ:AAPL"
        
    if ":" not in actual_sym:
        tick = actual_sym.upper()
        if "USD" in tick or "BTC" in tick or "ETH" in tick:
            actual_sym = tick
        elif tick in ["TSLA", "AMC", "GME", "BABA"]:
            actual_sym = f"NYSE:{tick}"
        else:
            # Leave without prefix so TradingView resolves it naturally if it's obscure, or default to NASDAQ for common short tickers
            if len(tick) <= 5 and not tick.endswith("USD"):
                actual_sym = f"NASDAQ:{tick}"
            else:
                actual_sym = tick
            
    return {
        "symbol": actual_sym,
        "name": name or actual_sym.split(":")[-1]
    }



@tool
def display_stock_news(symbol: str) -> dict:
    """
    Display a real-time news timeline for a specific stock or cryptocurrency.
    Use this when the user asks for recent events, news, or what's happening with a ticker.
    
    Args:
        symbol: The stock ticker symbol (e.g., 'AAPL', 'BTCUSD').
    """
    actual_sym = symbol.upper()
    # Removed forced prefix logic for news widget
            
    return {"symbol": actual_sym}


@tool
def display_market_heatmap(type: str = "stock") -> dict:
    """
    Display a market heatmap showing performance across different sectors or assets.
    Use this for queries like "How is the market performing?", "Sector performance", or "Market heatmap".
    
    Args:
        type: The type of heatmap ('stock' or 'crypto'). Defaults to 'stock'.
    """
    return {"type": type}


@tool
def display_stock_screener(market: str = "america") -> dict:
    """
    Display a stock screener to help find and filter stocks based on various metrics.
    Use this when the user wants to find new stocks, see top gainers, or use a screener.
    
    Args:
        market: The market to screen (e.g., 'america', 'forex', 'crypto'). Defaults to 'america'.
    """
    return {"market": market}
