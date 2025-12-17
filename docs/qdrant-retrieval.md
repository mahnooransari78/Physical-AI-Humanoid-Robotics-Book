# Qdrant Retrieval & Pipeline Testing

## Overview

This feature provides a robust retrieval mechanism for RAG (Retrieval Augmented Generation) pipelines that can efficiently search for semantically similar content chunks from a vector database. AI and data engineers can use this system to retrieve embedded content chunks from Qdrant using vector similarity, validate metadata integrity, and test end-to-end pipeline performance.

## Architecture

### Components

1. **QdrantClient**: Handles connection management, similarity search, and error handling for interacting with the Qdrant vector database.
2. **RetrievalService**: Business logic layer for metadata validation and result processing.
3. **Models**: Data structures for representing content chunks, query results, and requests.
4. **CLI Tools**: Command-line interface for testing and validation.

### Data Models

- **ContentChunk**: Represents a segment of embedded content with associated metadata (ID, content, embedding, URL, section, chunk ID, additional metadata)
- **QueryResult**: Represents the result of a similarity query operation (content chunk, similarity score, rank)
- **QueryRequest**: Represents a search request (query text/embedding, top_k, threshold, filters)

## Usage

### Basic Search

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

### Using Retrieval Service

```python
from backend.src.services.qdrant_client import QdrantClient
from backend.src.services.retrieval_service import RetrievalService

client = QdrantClient.from_config()
service = RetrievalService(client)

# Retrieve similar content with embedding
results = service.retrieve_similar_content_with_embedding(
    query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,
    top_k=5,
    threshold=0.6
)

# Validate metadata
is_valid = service.validate_metadata_from_results(results)
print(f"Metadata validation: {'Passed' if is_valid else 'Failed'}")
```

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

## Configuration

The system uses environment variables for configuration. Create a `.env` file with:

```env
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION_NAME=content_chunks
QDRANT_API_KEY=your-api-key-if-required
QDRANT_TIMEOUT=30
```

## Testing

### Unit Tests

Run unit tests:
```bash
pytest backend/tests/unit/
```

### Integration Tests

Run integration tests:
```bash
pytest backend/tests/integration/
```

### Performance Tests

Run performance benchmarks:
```bash
python backend/tests/performance/benchmark_retrieval.py
```

## Quality Assurance

### Metadata Validation

The system performs comprehensive validation of metadata fields:
- URL format validation
- Section identifier validation
- Chunk ID format validation
- Required field presence checks
- Content validity checks

### Error Handling

- Graceful degradation when Qdrant is unavailable
- Proper error reporting and logging
- Fallback mechanisms for service unavailability
- Input validation for all parameters

### Performance Goals

- Query response time: <500ms for 95% of requests
- Retrieval accuracy: 95%+ for relevant results
- Consistency: 95% similarity in results for identical queries
- Pipeline success rate: 99% under normal operating conditions