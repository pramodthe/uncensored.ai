"""
Basic AI Agent using LangChain with Venice.ai
Based on Venice.ai documentation: https://docs.venice.ai/overview/guides/langchain
"""

import os
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


# Define custom tools for the agent
@tool
def get_venice_model_price(model_id: str) -> str:
    """Get the pricing for a Venice AI model."""
    prices = {
        "venice-uncensored": "Input: $0.20/1M, Output: $0.90/1M",
        "zai-org-glm-4.7": "Input: $0.55/1M, Output: $2.65/1M",
        "qwen3-4b": "Input: $0.05/1M, Output: $0.15/1M",
    }
    return prices.get(model_id, f"Model {model_id} not found in price list.")


@tool
def calculate(expression: str) -> str:
    """Safely evaluate a mathematical expression."""
    try:
        # Only allow basic math operations
        allowed_chars = set("0123456789+-*/(). ")
        if not all(c in allowed_chars for c in expression):
            return "Error: Only basic math operations allowed"
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"Error calculating: {str(e)}"


def create_venice_agent():
    """Create and configure a Venice AI agent with LangChain."""
    
    # Get API key from environment
    api_key = os.getenv("VENICE_API_KEY")
    if not api_key:
        raise ValueError("VENICE_API_KEY environment variable not set")
    
    # Initialize Venice LLM with function calling support
    llm = ChatOpenAI(
        model="zai-org-glm-4.7",
        api_key=api_key,
        base_url="https://api.venice.ai/api/v1",
        temperature=0.7,
    )
    
    # Bind tools to the model
    tools = [get_venice_model_price, calculate]
    llm_with_tools = llm.bind_tools(tools)
    
    return llm_with_tools, tools


def run_agent_query(llm_with_tools, tools, query):
    """Run a query through the agent."""
    print(f"\n{'='*60}")
    print(f"Query: {query}")
    print(f"{'='*60}")
    
    # Invoke the model
    response = llm_with_tools.invoke(query)
    
    # Check if model wants to use tools
    if response.tool_calls:
        print(f"\nAgent is using tools: {[tc['name'] for tc in response.tool_calls]}")
        
        # Execute tool calls
        tool_results = []
        for tool_call in response.tool_calls:
            tool_name = tool_call['name']
            tool_args = tool_call['args']
            
            # Find and execute the tool
            for tool in tools:
                if tool.name == tool_name:
                    result = tool.invoke(tool_args)
                    tool_results.append(f"{tool_name}({tool_args}) = {result}")
                    print(f"  - {tool_name}({tool_args}) = {result}")
        
        # Get final response with tool results
        messages = [
            {"role": "user", "content": query},
            {"role": "assistant", "content": f"I used these tools: {', '.join(tool_results)}"},
        ]
        
        final_response = llm_with_tools.invoke(messages)
        print(f"\nFinal Answer: {final_response.content}")
    else:
        print(f"\nAnswer: {response.content}")


def main():
    """Run the agent with example queries."""
    
    print("Initializing Venice AI Agent...")
    llm_with_tools, tools = create_venice_agent()
    
    # Example queries
    queries = [
        "What's the cheapest Venice text model?",
        "Calculate 25 * 4 + 100",
        "What is the price difference in input cost between venice-uncensored and qwen3-4b models? Calculate it.",
    ]
    
    for query in queries:
        run_agent_query(llm_with_tools, tools, query)


if __name__ == "__main__":
    main()
