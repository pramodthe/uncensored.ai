# Venice AI Agent with LangChain

A basic AI agent implementation using [LangChain](https://docs.langchain.com/) and [Venice.ai](https://docs.venice.ai/overview/guides/langchain) for privacy-preserving AI inference.

## Features

- Basic chat interactions with Venice AI
- Function-calling agent with custom tools
- RAG (Retrieval-Augmented Generation) pipeline
- Streaming responses
- Privacy-first AI with zero data retention

## Setup

### 1. Activate the virtual environment

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
uv pip install -r requirements.txt
```

### 3. Configure API key

Copy the example environment file and add your Venice API key:

```bash
cp .env.example .env
```

Edit `.env` and add your Venice API key:
```
VENICE_API_KEY=your-actual-api-key
```

Get your API key from [Venice.ai](https://venice.ai/)

### 4. Load environment variables

```bash
export $(cat .env | xargs)
```

## Usage

### Simple Chat Example

Basic chat interactions and streaming:

```bash
python simple_chat.py
```

### Agent with Tools

AI agent that can use tools (pricing lookup, calculations):

```bash
python basic_agent.py
```

### RAG Pipeline

Retrieval-Augmented Generation with document search:

```bash
python rag_example.py
```

## Project Structure

- `simple_chat.py` - Basic chat and streaming examples
- `basic_agent.py` - Function-calling agent with custom tools
- `rag_example.py` - RAG pipeline with vector search
- `requirements.txt` - Python dependencies
- `.env.example` - Environment variable template

## Venice AI Models

The examples use these Venice models:

- `venice-uncensored` - Fast, cheap, general-purpose model
- `zai-org-glm-4.7` - Best private flagship model with function calling
- `text-embedding-bge-m3` - Private embeddings for RAG

[View all Venice models](https://docs.venice.ai/)

## Resources

- [Venice AI Documentation](https://docs.venice.ai/)
- [Venice LangChain Guide](https://docs.venice.ai/overview/guides/langchain)
- [LangChain Documentation](https://docs.langchain.com/)

## Notes

Content adapted from Venice.ai documentation for compliance with licensing restrictions.
