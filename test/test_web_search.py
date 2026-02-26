#!/usr/bin/env python3
"""
Test Venice.ai Web Search Capability
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("VENICE_API_KEY"),
    base_url="https://api.venice.ai/api/v1"
)

def test_without_web_search():
    """Test without web search - should not have current info"""
    print("\n=== Test WITHOUT Web Search ===")
    print("Question: What is today's date and what major news happened today?")
    
    response = client.chat.completions.create(
        model="llama-3.3-70b",
        messages=[
            {"role": "user", "content": "What is today's date and what major news happened today?"}
        ],
        max_tokens=200
    )
    
    print(f"\nResponse:\n{response.choices[0].message.content}\n")
    print("-" * 80)


def test_with_web_search():
    """Test with web search - should have current info"""
    print("\n=== Test WITH Web Search ===")
    print("Question: What is today's date and what major news happened today?")
    
    response = client.chat.completions.create(
        model="llama-3.3-70b:enable_web_search=on&enable_web_citations=true",
        messages=[
            {"role": "user", "content": "What is today's date and what major news happened today?"}
        ],
        max_tokens=300
    )
    
    print(f"\nResponse:\n{response.choices[0].message.content}\n")
    print("-" * 80)


def test_specific_current_event():
    """Test with a very specific current event question"""
    print("\n=== Test Specific Current Event ===")
    print("Question: What is the current price of Bitcoin right now?")
    
    response = client.chat.completions.create(
        model="llama-3.3-70b:enable_web_search=on&enable_web_citations=true",
        messages=[
            {"role": "user", "content": "What is the current price of Bitcoin right now?"}
        ],
        max_tokens=200
    )
    
    print(f"\nResponse:\n{response.choices[0].message.content}\n")
    print("-" * 80)


def test_recent_news():
    """Test with recent news query"""
    print("\n=== Test Recent News ===")
    print("Question: What are the top 3 news headlines today?")
    
    response = client.chat.completions.create(
        model="llama-3.3-70b:enable_web_search=on&enable_web_citations=true",
        messages=[
            {"role": "user", "content": "What are the top 3 news headlines today?"}
        ],
        max_tokens=300
    )
    
    print(f"\nResponse:\n{response.choices[0].message.content}\n")
    print("-" * 80)


if __name__ == "__main__":
    print("=" * 80)
    print("VENICE.AI WEB SEARCH TEST")
    print("=" * 80)
    
    # Test without web search first
    test_without_web_search()
    
    # Test with web search
    test_with_web_search()
    
    # Test specific queries
    test_specific_current_event()
    test_recent_news()
    
    print("\n" + "=" * 80)
    print("TESTS COMPLETED")
    print("=" * 80)
