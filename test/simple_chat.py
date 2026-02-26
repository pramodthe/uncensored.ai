"""
Simple chat example with Venice.ai using LangChain
"""

import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


def main():
    """Simple chat interaction with Venice AI."""
    
    # Get API key
    api_key = os.getenv("VENICE_API_KEY")
    if not api_key:
        raise ValueError("VENICE_API_KEY environment variable not set")
    
    # Initialize Venice LLM
    llm = ChatOpenAI(
        model="venice-uncensored",
        api_key=api_key,
        base_url="https://api.venice.ai/api/v1",
        temperature=0.7,
    )
    
    # Simple prompt
    print("Simple Chat Example")
    print("=" * 60)
    
    response = llm.invoke("Explain privacy-preserving AI in 2 sentences.")
    print(f"Response: {response.content}\n")
    
    # Chain with prompt template
    print("Chain Example")
    print("=" * 60)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a {role}. Answer concisely."),
        ("user", "{question}"),
    ])
    
    chain = prompt | llm | StrOutputParser()
    
    response = chain.invoke({
        "role": "privacy expert",
        "question": "Why does zero data retention matter?"
    })
    print(f"Response: {response}\n")
    
    # Streaming example
    print("Streaming Example")
    print("=" * 60)
    print("Response: ", end="", flush=True)
    
    for chunk in llm.stream("Write a haiku about decentralization."):
        print(chunk.content, end="", flush=True)
    print("\n")


if __name__ == "__main__":
    main()
