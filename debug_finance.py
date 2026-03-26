
import os
import sys
import json
from dotenv import load_dotenv

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))
load_dotenv(os.path.join(os.getcwd(), 'backend', '.env'))

from app.agents.search_agent import run_agent

def debug_query(query):
    print(f"\n--- Debugging Query: {query} ---")
    try:
        result = run_agent(query)
        print("Response received successfully!")
        print(f"Text: {result.get('text')[:100]}...")
        print(f"Tool Runs: {[t['tool_name'] for t in result.get('tool_runs', [])]}")
    except Exception as e:
        import traceback
        print(f"FAILED with exception: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    debug_query("What is the price of VVVUSD?")
