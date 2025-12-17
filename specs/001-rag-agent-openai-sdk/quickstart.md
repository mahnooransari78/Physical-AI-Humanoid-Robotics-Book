# Quickstart Guide: RAG Agent with OpenAI Agents SDK

## Prerequisites

- Python 3.11+
- OpenAI API key
- Qdrant vector database instance (local or remote)
- pip package manager

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd <repository-name>
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set environment variables**:
   ```bash
   export OPENAI_API_KEY="your-openai-api-key"
   export QDRANT_HOST="localhost"  # or your Qdrant instance URL
   export QDRANT_PORT=6333
   export QDRANT_COLLECTION_NAME="content_chunks"
   ```

## Configuration

Create a `.env` file with the following content:
```env
OPENAI_API_KEY=your-openai-api-key
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION_NAME=content_chunks
QDRANT_API_KEY=your-qdrant-api-key-if-required
QDRANT_TIMEOUT=30
```

## Running the Service

1. **Start the FastAPI service**:
   ```bash
   uvicorn backend.src.api.v1.rag:app --host 0.0.0.0 --port 8000 --reload
   ```

2. **Verify the service is running**:
   ```bash
   curl -X GET http://localhost:8000/health
   ```

## Making Your First Query

1. **Create a session**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/rag/session \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer your-api-key" \
     -d '{}'
   ```

2. **Submit a query**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/rag/query \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer your-api-key" \
     -d '{
       "query_text": "What are the key components of a humanoid robot?",
       "retrieval_params": {
         "top_k": 5,
         "threshold": 0.5
       },
       "agent_params": {
         "model": "gpt-4",
         "temperature": 0.7
       }
     }'
   ```

## Testing

Run the test suite to verify functionality:
```bash
# Unit tests
pytest backend/tests/unit/

# Integration tests
pytest backend/tests/integration/

# Contract tests
pytest backend/tests/contract/
```

## Development

1. **Code formatting** (using black):
   ```bash
   black backend/src/
   ```

2. **Linting** (using flake8):
   ```bash
   flake8 backend/src/
   ```

3. **Type checking** (if using mypy):
   ```bash
   mypy backend/src/
   ```

## API Documentation

Once the service is running, API documentation is available at:
- http://localhost:8000/docs (Swagger UI)
- http://localhost:8000/redoc (ReDoc)

## Troubleshooting

**Common Issues**:

1. **Connection errors to Qdrant**: Verify Qdrant is running and accessible at the configured host/port
2. **OpenAI API errors**: Check that your API key is valid and has sufficient quota
3. **Rate limiting**: Check your OpenAI and Qdrant usage quotas
4. **Memory issues**: Large context windows or many retrieved chunks may require more memory

**Environment Variables**:
- `DEBUG=1`: Enable debug logging
- `LOG_LEVEL=DEBUG`: Set logging level
- `MAX_CONTEXT_LENGTH`: Maximum tokens for context (default: 4096)