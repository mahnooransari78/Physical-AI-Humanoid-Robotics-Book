# Quickstart: Qdrant Retrieval & Pipeline Testing

## Prerequisites

- Python 3.11+
- Qdrant vector database instance (local or remote)
- pip package manager

## Setup

### 1. Clone the Repository
```bash
git clone <repository-url>
cd <repository-name>
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
# Or install specific packages:
pip install qdrant-client python-dotenv pytest numpy
```

### 4. Configure Environment
Create a `.env` file with your Qdrant configuration:
```env
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION_NAME=content_chunks
QDRANT_API_KEY=your-api-key-if-required
```

### 5. Run Tests
```bash
# Run unit tests
pytest tests/unit/

# Run integration tests
pytest tests/integration/

# Run performance benchmarks
pytest tests/performance/
```

## Basic Usage

### 1. Initialize the Qdrant Client
```python
from backend.src.services.qdrant_client import QdrantClient

client = QdrantClient.from_config()
```

### 2. Perform a Similarity Search
```python
from backend.src.models.query_request import QueryRequest

query = QueryRequest(
    query_text="What is the main concept discussed?",
    top_k=5,
    threshold=0.7
)

results = client.search(query)
for result in results:
    print(f"Similarity: {result.similarity_score}")
    print(f"Content: {result.content_chunk.content[:100]}...")
    print(f"Source: {result.content_chunk.url}")
```

### 3. Validate Metadata
```python
from backend.src.services.retrieval_service import RetrievalService

service = RetrievalService(client)
is_valid = service.validate_metadata(results)
```

## Development Commands

### Run the CLI Tool
```bash
python -m backend.src.cli.retrieval_cli --query "your search query" --top-k 10
```

### Run End-to-End Test
```bash
python -m backend.src.cli.retrieval_cli --test-pipeline
```

## Troubleshooting

### Common Issues
1. **Connection refused**: Verify Qdrant server is running and accessible
2. **Collection not found**: Ensure the collection exists before querying
3. **Authentication error**: Check API key configuration

### Verify Setup
```bash
# Check if Qdrant is accessible
curl http://localhost:6333/healthz
```