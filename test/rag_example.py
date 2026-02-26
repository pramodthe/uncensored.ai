"""
RAG (Retrieval-Augmented Generation) example with Venice.ai
"""

import os
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser


def main():
    """Build and run a RAG pipeline with Venice AI."""
    
    # Get API key
    api_key = os.getenv("VENICE_API_KEY")
    if not api_key:
        raise ValueError("VENICE_API_KEY environment variable not set")
    
    print("Initializing Venice AI RAG Pipeline...")
    print("=" * 60)
    
    # Initialize Venice models
    llm = ChatOpenAI(
        model="zai-org-glm-4.7",
        api_key=api_key,
        base_url="https://api.venice.ai/api/v1",
    )
    
    embeddings = OpenAIEmbeddings(
        model="text-embedding-bge-m3",
        api_key=api_key,
        base_url="https://api.venice.ai/api/v1",
        check_embedding_ctx_length=False,  # Required for Venice
    )
    
    # Sample documents about Venice AI
    documents = [
        "Venice AI provides private, uncensored AI inference with zero data retention.",
        "The Venice API is OpenAI-compatible, supporting chat completions, images, audio, video, and embeddings.",
        "Venice supports function calling, structured outputs, web search, and reasoning models.",
        "Privacy levels include Private (zero retention) and Anonymized (third-party processed).",
        "Venice offers models like venice-uncensored, zai-org-glm-4.7, and qwen3-4b for various use cases.",
    ]
    
    print("Creating vector store from documents...")
    vectorstore = FAISS.from_texts(documents, embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 2})
    
    # RAG prompt template
    rag_prompt = ChatPromptTemplate.from_messages([
        ("system", "Answer the question based only on the following context:\n\n{context}"),
        ("user", "{question}"),
    ])
    
    # Helper function to format retrieved documents
    def format_docs(docs):
        return "\n\n".join(doc.page_content for doc in docs)
    
    # Build RAG chain
    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | rag_prompt
        | llm
        | StrOutputParser()
    )
    
    # Example queries
    queries = [
        "What privacy levels does Venice offer?",
        "What types of API endpoints does Venice support?",
        "Tell me about Venice's data retention policy.",
    ]
    
    for query in queries:
        print(f"\nQuestion: {query}")
        print("-" * 60)
        answer = rag_chain.invoke(query)
        print(f"Answer: {answer}\n")


if __name__ == "__main__":
    main()
