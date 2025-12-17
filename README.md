# Qdrant Retrieval & Pipeline Testing

This project provides a robust retrieval mechanism for RAG (Retrieval Augmented Generation) pipelines that can efficiently search for semantically similar content chunks from a vector database. AI and data engineers can use this system to retrieve embedded content chunks from Qdrant using vector similarity, validate metadata integrity, and test end-to-end pipeline performance.

## Features

- Vector similarity search using Qdrant
- Metadata validation (URL, section, chunk ID)
- End-to-end pipeline testing
- Performance benchmarking
- Result consistency validation
- Comprehensive CLI tools for testing

## Prerequisites

- Python 3.11+
- Qdrant vector database instance (local or remote)

## Installation

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Create a `.env` file with your Qdrant configuration:

```env
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION_NAME=content_chunks
QDRANT_API_KEY=your-api-key-if-required
QDRANT_TIMEOUT=30
```

## Usage

### CLI Usage

#### Search
```bash
python -m backend.src.cli.retrieval_cli search --query-embedding 0.1 0.2 0.3 0.4 0.5 --top-k 10 --threshold 0.5
```

#### Test Pipeline
```bash
python -m backend.src.cli.retrieval_cli test-pipeline
```

#### Validate Metadata
```bash
python -m backend.src.cli.retrieval_cli validate-metadata --query-embedding 0.1 0.2 0.3 --top-k 5
```

#### Pipeline Validation
```bash
python -m backend.src.cli.retrieval_cli pipeline-validation --query-embedding 0.1 0.2 0.3 --min-results 1
```

#### Check Connection
```bash
python -m backend.src.cli.retrieval_cli connect
```

#### Get Collection Info
```bash
python -m backend.src.cli.retrieval_cli info
```

### Python API Usage

```python
from backend.src.services.qdrant_client import QdrantClient
from backend.src.models.query_request import QueryRequest

# Initialize client from configuration
client = QdrantClient.from_config()

# Create a query
query = QueryRequest(
    query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,  # Your embedding vector
    top_k=10,  # Number of results to return
    threshold=0.5  # Minimum similarity threshold
)

# Perform search
results = client.search(query)

# Process results
for result in results:
    print(f"Similarity: {result.similarity_score}")
    print(f"Content: {result.content_chunk.content[:100]}...")
    print(f"Source: {result.content_chunk.url}")
```

## Testing

### Run Unit Tests
```bash
pytest backend/tests/unit/
```

### Run Integration Tests
```bash
pytest backend/tests/integration/
```

### Run Performance Benchmarks
```bash
python -m backend.tests.performance.benchmark_retrieval
```

## Architecture

### Components

1. **QdrantClient**: Handles connection management, similarity search, and error handling for interacting with the Qdrant vector database.
2. **RetrievalService**: Business logic layer for metadata validation and result processing.
3. **Models**: Data structures for representing content chunks, query results, and requests.
4. **CLI Tools**: Command-line interface for testing and validation.

## Performance Goals

- Query response time: <500ms for 95% of requests
- Retrieval accuracy: 95%+ for relevant results
- Consistency: 95% similarity in results for identical queries
- Pipeline success rate: 99% under normal operating conditions

## Security

- Input validation for all parameters
- Field name validation to prevent injection attacks
- Value sanitization in filters
- Proper error handling and logging

## Documentation

Full documentation is available in the `docs/` directory.