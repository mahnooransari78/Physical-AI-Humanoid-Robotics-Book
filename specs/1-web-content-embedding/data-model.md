# Data Model: Web Content Embedding System

## Entities

### Book Content
**Description**: Represents the extracted text from book URLs
- **content_id**: Unique identifier for the content chunk
- **source_url**: Original URL from which content was extracted
- **content_text**: The actual text content extracted from the URL
- **extraction_timestamp**: When the content was extracted
- **content_length**: Length of the content in characters
- **token_count**: Number of tokens in the content chunk

### Embeddings
**Description**: Numerical vector representations of book content that capture semantic meaning
- **embedding_id**: Unique identifier for the embedding
- **content_id**: Reference to the source content
- **vector_data**: The actual embedding vector (list of floats)
- **model_used**: The model used to generate the embedding (e.g., "cohere/embed-multilingual-v2.0")
- **embedding_timestamp**: When the embedding was generated

### Vector Database Entry
**Description**: Storage unit in Qdrant containing content, embeddings, and associated metadata
- **qdrant_id**: Unique identifier in Qdrant database
- **content_id**: Reference to the original content
- **payload**: Dictionary containing metadata (source_url, content_length, extraction_timestamp)
- **vector**: The embedding vector data
- **collection_name**: Name of the Qdrant collection ("rag_embedding")

## Relationships
- One Book Content entity can have multiple Embeddings (when content is chunked)
- One Embedding maps to one Vector Database Entry
- Vector Database Entry references the original Book Content

## Validation Rules
- Content text must not exceed Cohere's token limit (5000 tokens)
- Embedding vectors must match the expected dimensions for the chosen model
- Source URL must be a valid URL format
- Extraction timestamp must be in ISO format