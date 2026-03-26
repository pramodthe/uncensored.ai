
import os
import sys
from unittest.mock import MagicMock
from dotenv import load_dotenv

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

# Load .env
load_dotenv(os.path.join(os.getcwd(), 'backend', '.env'))

from app.agents.search_agent import get_llm, build_agent
from app.tools import (
    display_stock_price, 
    display_financials, 
    display_stock_news, 
    display_market_heatmap, 
    display_stock_screener
)
from langchain_core.messages import HumanMessage

def test_router_classification():
    llm = get_llm()
    
    test_queries = [
        ("What is the price of Apple Inc.?", "FINANCE"),
        ("What are some recent events about Amazon?", "FINANCE"),
        ("Show me a stock chart for $GOOGL", "FINANCE"),
        ("How is the stock market performing today by sector?", "FINANCE"),
        ("What are Microsoft's latest financials?", "FINANCE"),
        ("Show me a screener to find new stocks", "FINANCE"),
        ("What is the weather in Paris?", "SEARCH"),
        ("Tell me a joke", "DIRECT")
    ]
    
    print("\n--- Router Classification Test ---")
    for query, expected in test_queries:
        # Mocking the classification call to avoid real API costs if desired, 
        # but here we'll do real calls to verify the prompt effectiveness.
        from app.agents.search_agent import ROUTING_PROMPT
        prompt = ROUTING_PROMPT.format(query=query)
        response = llm.invoke([HumanMessage(content=prompt)])
        decision = response.content.strip().upper()
        
        result = "PASS" if expected in decision else f"FAIL (Got {decision})"
        print(f"Query: {query[:40]:<40} | Expected: {expected:<7} | Result: {result}")

def test_tools_return_correct_payloads():
    print("\n--- Tool Payload Test ---")
    
    print(f"Price: {display_stock_price.invoke({'ticker': 'AAPL'})['ticker']}")
    print(f"News: {display_stock_news.invoke({'symbol': 'TSLA'})['symbol']}")
    print(f"Heatmap: {display_market_heatmap.invoke({'type': 'stock'})['type']}")
    print(f"Screener: {display_stock_screener.invoke({'market': 'america'})['market']}")

if __name__ == "__main__":
    try:
        test_router_classification()
        test_tools_return_correct_payloads()
    except Exception as e:
        print(f"Error during verification: {e}")
