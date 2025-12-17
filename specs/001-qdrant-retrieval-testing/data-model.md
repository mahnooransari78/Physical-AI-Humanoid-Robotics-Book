# Data Model: Qdrant Retrieval & Pipeline Testing

## ContentChunk
Represents a segment of embedded content with associated metadata.

**Fields**:
- `id` (string): Unique identifier for the chunk
- `content` (string): The actual text content of the chunk
- `embedding` (list[float]): Vector representation of the content
- `url` (string): Source URL where the content originated
- `section` (string): Section or chapter identifier from source
- `chunk_id` (string): Sequential identifier for the chunk within the document
- `metadata` (dict): Additional metadata fields

**Validation**:
- All fields are required
- URL must be a valid URL format
- Embedding must be a list of floats with consistent dimensions
- Content must not be empty

## QueryResult
Represents the result of a similarity query operation.

**Fields**:
- `content_chunk` (ContentChunk): The matched content chunk
- `similarity_score` (float): Similarity score between 0.0 and 1.0
- `rank` (int): Position in the ranked results list

**Validation**:
- Similarity score must be between 0.0 and 1.0
- Rank must be a positive integer
- Content chunk must be valid

## QueryRequest
Represents a search request for vector similarity.

**Fields**:
- `query_text` (string): Original text query (optional if embedding provided)
- `query_embedding` (list[float]): Vector representation of the query
- `top_k` (int): Number of results to return (default: 10)
- `threshold` (float): Minimum similarity threshold (default: 0.5)
- `filters` (dict): Metadata filters to apply to results

**Validation**:
- Either query_text or query_embedding must be provided
- top_k must be positive
- threshold must be between 0.0 and 1.0

## QdrantConfig
Configuration parameters for connecting to Qdrant service.

**Fields**:
- `host` (string): Qdrant server host
- `port` (int): Qdrant server port
- `collection_name` (string): Name of the vector collection
- `api_key` (string): Authentication key (optional)
- `timeout` (int): Request timeout in seconds

**Validation**:
- Host must be provided
- Port must be valid (1-65535)
- Collection name must not be empty