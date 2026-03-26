"""Stock-specific generative UI helpers."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx
import re


STOCK_PATTERNS = [
    re.compile(
        r"\b(?:what(?:'s| is)?\s+(?:the\s+)?(?:stock\s+price|share\s+price|price|quote)|price\s+of)\s+(?:of\s+)?(?P<symbol>[A-Z]{1,6}|[A-Za-z][A-Za-z .&-]{1,40})$",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:stock|share|price)\s+(?:for|of)\s+(?P<symbol>[A-Z]{1,6}|[A-Za-z][A-Za-z .&-]{1,40})$",
        re.IGNORECASE,
    ),
]

KNOWN_SYMBOLS = {
    "apple": "AAPL",
    "microsoft": "MSFT",
    "tesla": "TSLA",
    "nvidia": "NVDA",
    "amazon": "AMZN",
    "meta": "META",
    "alphabet": "GOOGL",
    "google": "GOOGL",
    "netflix": "NFLX",
    "amd": "AMD",
    "intel": "INTC",
}


def extract_stock_symbol(query: str) -> str | None:
    normalized_query = re.sub(r"\s+", " ", query).strip(" ?.")
    if not normalized_query:
        return None

    upper_query = normalized_query.upper()
    if upper_query in KNOWN_SYMBOLS.values():
        return upper_query

    for pattern in STOCK_PATTERNS:
        match = pattern.search(normalized_query)
        if not match:
            continue
        symbol = match.group("symbol").strip(" .,:;!?")
        if not symbol:
            continue
        if len(symbol) <= 6 and symbol.replace(".", "").isalpha() and symbol.upper() == symbol:
            return symbol.upper()
        lookup = KNOWN_SYMBOLS.get(symbol.lower())
        if lookup:
            return lookup
        return symbol[:40].title()

    # Only return random uppercase tokens if there's a stock-related keyword elsewhere
    financial_keywords = ["stock", "price", "share", "quote", "ticker"]
    if any(kw in query.lower() for kw in financial_keywords):
        tokens = re.findall(r"\b[A-Z]{1,6}\b", normalized_query)
        if tokens:
            return tokens[0]

    return None


def _format_compact_number(value: float | int | None) -> str:
    if value is None:
        return "N/A"

    absolute = abs(float(value))
    suffixes = (
        (1_000_000_000_000, "T"),
        (1_000_000_000, "B"),
        (1_000_000, "M"),
        (1_000, "K"),
    )
    for threshold, suffix in suffixes:
        if absolute >= threshold:
            formatted = absolute / threshold
            return f"{formatted:.1f}{suffix}"
    return str(int(absolute) if absolute.is_integer() else round(absolute, 2))


def _build_intraday_chart_points(timestamps: list[int], closes: list[Any]) -> list[dict[str, Any]]:
    points: list[dict[str, Any]] = []
    for timestamp, close in zip(timestamps, closes):
        if close is None:
            continue
        label = datetime.fromtimestamp(int(timestamp)).strftime("%I:%M").lstrip("0")
        points.append({"time": label, "price": round(float(close), 2)})
    return points


def fetch_stock_snapshot(symbol: str) -> dict[str, Any] | None:
    timeout = httpx.Timeout(5.0, connect=5.0)
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        quote_response = client.get(
            "https://query1.finance.yahoo.com/v7/finance/quote",
            params={"symbols": symbol},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        quote_response.raise_for_status()
        payload = quote_response.json()
        result = (payload.get("quoteResponse") or {}).get("result") or []
        if not result:
            return None

        quote = result[0]
        price = quote.get("regularMarketPrice")
        day_change = quote.get("regularMarketChange")
        day_change_percent = quote.get("regularMarketChangePercent")
        market_time = quote.get("regularMarketTime")

        if price is None:
            return None

        chart_response = client.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{quote.get('symbol') or symbol}",
            params={"interval": "30m", "range": "1d", "includePrePost": "false"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        chart_response.raise_for_status()
        chart_payload = chart_response.json()
        chart_result = ((chart_payload.get("chart") or {}).get("result") or [{}])[0]
        timestamps = chart_result.get("timestamp") or []
        indicators = (chart_result.get("indicators") or {}).get("quote") or [{}]
        closes = indicators[0].get("close") or []
        chart_data = _build_intraday_chart_points(timestamps, closes)

        exchange = quote.get("fullExchangeName") or quote.get("exchange") or ""
        exchange_code = (quote.get("exchange") or "").upper()
        
        # Yahoo Finance often returns 'CCC' for crypto
        raw_symbol = quote.get('symbol') or symbol
        
        if exchange_code in ["CCC", "CRYPTO"] or "-USD" in raw_symbol:
            raw_symbol = raw_symbol.replace("-", "")
            # Do NOT force "CRYPTO:" prefix because some altcoins like VVVUSD are not indexed under CRYPTO
            # Letting TradingView guess the exchange natively is much more robust for crypto tokens
            tv_symbol = raw_symbol
        else:
            if not exchange_code:
                exchange_code = "NASDAQ" if exchange.lower().startswith("nasdaq") else "NYSE"
            tv_symbol = f"{exchange_code}:{raw_symbol}"

        return {
            "ticker": quote.get("symbol") or symbol,
            "name": quote.get("longName") or quote.get("shortName") or symbol,
            "price": float(price),
            "dayChange": float(day_change or 0.0),
            "dayChangePercent": float(day_change_percent or 0.0),
            "currency": quote.get("currency") or "USD",
            "marketTime": int(market_time or 0),
            "marketState": quote.get("marketState") or "Unknown",
            "open": float(quote.get("regularMarketOpen") or price),
            "high": float(quote.get("regularMarketDayHigh") or price),
            "low": float(quote.get("regularMarketDayLow") or price),
            "volume": _format_compact_number(quote.get("regularMarketVolume")),
            "marketCap": _format_compact_number(quote.get("marketCap")),
            "exchange": exchange,
            "tradingViewSymbol": tv_symbol,
            "chartData": chart_data,
        }


def build_stock_fallback(symbol: str) -> dict[str, Any]:
    # Guess if it's crypto or standard
    symbol_upper = symbol.upper()
    if symbol_upper in ["BTCUSD", "ETHUSD", "DOGEUSD"] or "USD" in symbol_upper:
        tv_symbol = symbol_upper
    else:
        tv_symbol = f"NASDAQ:{symbol_upper}"
        
    return {
        "ticker": symbol_upper,
        "name": symbol_upper,
        "price": 0.0,
        "dayChange": 0.0,
        "dayChangePercent": 0.0,
        "currency": "USD",
        "marketTime": 0,
        "marketState": "Unavailable",
        "status": "Stock data unavailable",
        "open": 0.0,
        "high": 0.0,
        "low": 0.0,
        "volume": "N/A",
        "marketCap": "N/A",
        "exchange": "Unknown",
        "tradingViewSymbol": tv_symbol,
        "chartData": [],
    }


def build_stock_ui(query: str) -> dict[str, Any] | None:
    symbol = extract_stock_symbol(query)
    if not symbol:
        return None

    try:
        snapshot = fetch_stock_snapshot(symbol)
        return snapshot or build_stock_fallback(symbol)
    except Exception:
        return build_stock_fallback(symbol)
