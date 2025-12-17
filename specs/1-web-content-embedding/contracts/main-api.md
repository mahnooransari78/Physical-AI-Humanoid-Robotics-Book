# API Contracts: Web Content Embedding System

## Internal Function Contracts

### get_all_urls(base_url: str) -> List[str]
**Purpose**: Extract all URLs from the provided base URL
- **Input**: Base URL string to crawl
- **Output**: List of URL strings found on the page
- **Error Handling**: Returns empty list if URL is inaccessible
- **Side Effects**: Makes HTTP request to the provided URL

### extract_text_from_url(url: str) -> str
**Purpose**: Extract clean text content from a given URL
- **Input**: URL string to extract content from
- **Output**: Plain text content extracted from the page
- **Error Handling**: Raises exception if URL is invalid or content cannot be extracted
- **Side Effects**: Makes HTTP request to the provided URL

### chunk_text(text: str, max_tokens: int = 5000) -> List[str]
**Purpose**: Split large text into smaller chunks that fit within token limits
- **Input**: Text string and maximum token count per chunk
- **Output**: List of text chunks, each under the token limit
- **Error Handling**: Returns original text as single chunk if already under limit
- **Side Effects**: None

### embed(texts: List[str]) -> List[List[float]]
**Purpose**: Generate embeddings for a list of text chunks using Cohere
- **Input**: List of text strings to embed
- **Output**: List of embedding vectors (each vector is a list of floats)
- **Error Handling**: Raises exception if Cohere API call fails
- **Side Effects**: Makes API call to Cohere service

### create_collection() -> bool
**Purpose**: Create the 'rag_embedding' collection in Qdrant if it doesn't exist
- **Input**: None
- **Output**: Boolean indicating success of collection creation
- **Error Handling**: Raises exception if collection creation fails
- **Side Effects**: Creates new collection in Qdrant database

### store_chunk_to_qdrant(chunk: str, embedding: List[float], url: str) -> bool
**Purpose**: Store a text chunk with its embedding to Qdrant vector database
- **Input**: Text chunk, its embedding vector, and source URL
- **Output**: Boolean indicating success of storage operation
- **Error Handling**: Raises exception if storage operation fails
- **Side Effects**: Adds new record to Qdrant collection

### main() -> None
**Purpose**: Main execution function that orchestrates the entire process
- **Input**: None (reads configuration from environment)
- **Output**: None (performs the complete workflow)
- **Error Handling**: Logs errors and continues where possible
- **Side Effects**: Processes content from start to finish, storing results in Qdrant