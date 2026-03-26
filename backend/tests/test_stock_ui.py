from app.domain.generative_ui.stocks import build_stock_ui, extract_stock_symbol


def test_extract_stock_symbol_handles_stock_query():
    symbol = extract_stock_symbol("What is the stock price of Tesla")
    assert symbol == "TSLA"


def test_extract_stock_symbol_handles_ticker():
    symbol = extract_stock_symbol("AAPL")
    assert symbol == "AAPL"


def test_build_stock_ui_returns_none_for_non_stock_query():
    payload = build_stock_ui("compare sony and bose")
    assert payload is None


def test_build_stock_ui_falls_back_when_fetch_fails(monkeypatch):
    monkeypatch.setattr(
        "app.domain.generative_ui.stocks.fetch_stock_snapshot",
        lambda symbol: None,
    )

    payload = build_stock_ui("What is the stock price of Tesla")
    assert payload is not None
    assert payload["ticker"] == "TSLA"
    assert payload["status"] == "Stock data unavailable"
    assert payload["tradingViewSymbol"] == "NASDAQ:TSLA"
    assert payload["chartData"] == []


def test_build_stock_ui_includes_enriched_market_fields(monkeypatch):
    monkeypatch.setattr(
        "app.domain.generative_ui.stocks.fetch_stock_snapshot",
        lambda symbol: {
            "ticker": symbol,
            "name": "Apple Inc.",
            "price": 201.25,
            "dayChange": 2.5,
            "dayChangePercent": 1.26,
            "currency": "USD",
            "marketTime": 1711384200,
            "marketState": "REGULAR",
            "open": 198.75,
            "high": 202.1,
            "low": 197.8,
            "volume": "51.2M",
            "marketCap": "3.1T",
            "exchange": "NasdaqGS",
            "tradingViewSymbol": f"NASDAQ:{symbol}",
            "chartData": [{"time": "9:30", "price": 199.4}],
        },
    )

    payload = build_stock_ui("What is the stock price of AAPL")
    assert payload is not None
    assert payload["open"] == 198.75
    assert payload["marketCap"] == "3.1T"
    assert payload["chartData"] == [{"time": "9:30", "price": 199.4}]
