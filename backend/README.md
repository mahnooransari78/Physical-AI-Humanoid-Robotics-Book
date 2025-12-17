# Web Content Embedding and Vector Database System

This application extracts content from web pages, generates embeddings using Cohere, and stores them in a Qdrant vector database for semantic search.

## Prerequisites

- Python 3.11+
- Cohere API key
- Qdrant database instance (local or cloud)

## Setup

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   ```bash
   cp .env .env.local
   # Edit .env.local and add your API keys
   ```

## Usage

Run the application with default settings:
```bash
python main.py
```

Run with specific URL:
```bash
python main.py --url "https://example.com/book"
```

Run with search query after processing:
```bash
python main.py --url "https://example.com/book" --search-query "artificial intelligence" --top-k 5
```

## Configuration

- `--url`: URL to process (default: provided deployment URL)
- `--collection`: Qdrant collection name (default: rag_embedding)
- `--search-query`: Test search query after processing
- `--top-k`: Number of search results to return (default: 3)

## Features

- Content extraction from web pages
- Text chunking to handle large documents
- Embedding generation using Cohere
- Storage in Qdrant vector database
- Semantic search functionality
- Error handling and retry logic
- Logging and progress tracking