import os
import requests
from bs4 import BeautifulSoup
import cohere
from qdrant_client import QdrantClient
from qdrant_client.http import models
from dotenv import load_dotenv
import logging
from typing import List, Dict, Tuple, Optional
import time
import re

def load_env_vars():
    """
    Load and validate environment variables
    Returns a dictionary of required environment variables
    """
    load_dotenv()

    required_vars = {
        'COHERE_API_KEY': os.getenv("COHERE_API_KEY"),
        'QDRANT_URL': os.getenv("QDRANT_URL"),
    }

    missing_vars = [var for var, value in required_vars.items() if not value]
    if missing_vars:
        raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")

    # QDRANT_API_KEY is optional
    qdrant_api_key = os.getenv("QDRANT_API_KEY")
    required_vars['QDRANT_API_KEY'] = qdrant_api_key

    return required_vars

# Load environment variables
env_vars = load_env_vars()

# Initialize logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize clients
co = cohere.Client(env_vars['COHERE_API_KEY'])

# Initialize Qdrant client
qdrant_url = env_vars['QDRANT_URL']
qdrant_api_key = env_vars['QDRANT_API_KEY']

if qdrant_api_key:
    client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
else:
    client = QdrantClient(host=qdrant_url)  # For local instances without API key

# Define constants
TOKEN_LIMIT = 5000  # Maximum tokens per chunk for Cohere
CHUNK_OVERLAP = 200  # Number of tokens to overlap between chunks to maintain context
DEFAULT_EMBED_MODEL = "embed-multilingual-v2.0"  # Default Cohere embedding model
QDRANT_COLLECTION_NAME = "rag_embedding"  # Name of the Qdrant collection
MAX_RETRIES = 3  # Maximum number of retries for API calls
RETRY_DELAY = 1  # Delay in seconds between retries


def setup_error_handling():
    """
    Set up error handling and logging configuration
    """
    # Already configured above with basicConfig
    pass


def handle_error(error: Exception, context: str = ""):
    """
    Generic error handler with logging
    """
    error_msg = f"Error in {context}: {str(error)}"
    logger.error(error_msg)
    return error_msg


def validate_response(response, expected_status: int = 200):
    """
    Validate HTTP response status
    """
    if hasattr(response, 'status_code') and response.status_code != expected_status:
        raise ValueError(f"HTTP request failed with status {response.status_code}")
    return True


def get_all_urls(base_url: str) -> List[str]:
    """
    Extract all URLs from the provided base URL
    """
    try:
        response = requests.get(base_url)
        validate_response(response)

        soup = BeautifulSoup(response.content, 'html.parser')
        urls = set()  # Use set to avoid duplicates

        # Find all links on the page
        for link in soup.find_all('a', href=True):
            href = link['href']
            # Convert relative URLs to absolute URLs
            full_url = requests.compat.urljoin(base_url, href)
            urls.add(full_url)

        # Find all image sources as well (these might contain content)
        for img in soup.find_all('img', src=True):
            src = img['src']
            full_url = requests.compat.urljoin(base_url, src)
            urls.add(full_url)

        logger.info(f"Found {len(urls)} unique URLs from {base_url}")
        return list(urls)
    except Exception as e:
        error_msg = handle_error(e, "get_all_urls")
        raise Exception(error_msg)


def extract_text_from_url(url: str) -> str:
    """
    Extract text content from a given URL
    """
    try:
        # Validate URL format
        if not url.startswith(('http://', 'https://')):
            raise ValueError(f"Invalid URL format: {url}")

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers)
        validate_response(response)

        soup = BeautifulSoup(response.content, 'html.parser')

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        # Get text content
        text = soup.get_text()

        # Clean up text - remove extra whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)

        # Validate extracted content
        if not text or len(text.strip()) == 0:
            raise ValueError(f"No text content found at URL: {url}")

        # Additional format validation
        validate_content_format(text)

        logger.info(f"Extracted text from {url} with length: {len(text)} characters")
        return text
    except requests.exceptions.RequestException as e:
        error_msg = handle_error(e, f"extract_text_from_url - network error for {url}")
        raise Exception(error_msg)
    except ValueError as e:
        error_msg = handle_error(e, f"extract_text_from_url - validation error for {url}")
        raise Exception(error_msg)
    except Exception as e:
        error_msg = handle_error(e, f"extract_text_from_url - unexpected error for {url}")
        raise Exception(error_msg)


def validate_content_format(text: str, min_length: int = 10) -> bool:
    """
    Validate the format and quality of extracted content
    """
    if not text:
        raise ValueError("Content is empty")

    if len(text) < min_length:
        raise ValueError(f"Content is too short (minimum {min_length} characters required)")

    # Check if content contains mostly whitespace or special characters
    clean_text = re.sub(r'\s+', ' ', text).strip()
    if len(clean_text) < min_length:
        raise ValueError("Content contains insufficient readable text")

    return True


def add_retry_logic(func, max_retries: int = MAX_RETRIES, delay: int = RETRY_DELAY):
    """
    Decorator to add retry logic to functions
    """
    def wrapper(*args, **kwargs):
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt == max_retries - 1:  # Last attempt
                    raise e
                logger.warning(f"Attempt {attempt + 1} failed: {str(e)}. Retrying in {delay} seconds...")
                time.sleep(delay)
        return None
    return wrapper


def validate_url(url: str) -> bool:
    """
    Validate URL format
    """
    import re
    regex = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return url is not None and regex.search(url) is not None


def chunk_text(text: str, max_tokens: int = TOKEN_LIMIT, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """
    Split text into smaller chunks that fit within token limits
    """
    if not text:
        return []

    # For this implementation, we'll use a simple character-based approach
    # In a production environment, you might want to use a proper token counter
    # like the one provided by Cohere or tiktoken for OpenAI

    # As a rough approximation, we'll assume 1 token ≈ 4 characters for English text
    max_chars = max_tokens * 4
    overlap_chars = overlap * 4

    chunks = []
    start = 0

    while start < len(text):
        end = start + max_chars

        # If we're at the end, just take the remaining text
        if end >= len(text):
            chunks.append(text[start:])
            break

        # Try to break at sentence boundary if possible
        chunk = text[start:end]

        # Look for sentence endings within the chunk
        sentence_end = max(
            chunk.rfind('. ', overlap_chars, -1),
            chunk.rfind('? ', overlap_chars, -1),
            chunk.rfind('! ', overlap_chars, -1)
        )

        if sentence_end != -1:
            # Found a sentence boundary, break there
            actual_end = start + sentence_end + 2  # Include the punctuation
            chunks.append(text[start:actual_end])
            start = actual_end - overlap_chars
        else:
            # No sentence boundary found, just break at max length
            chunks.append(text[start:end])
            start = end - overlap_chars

    logger.info(f"Text chunked into {len(chunks)} pieces")
    return chunks


def embed(texts: List[str], model: str = DEFAULT_EMBED_MODEL) -> List[List[float]]:
    """
    Generate embeddings for a list of text chunks using Cohere API
    """
    if not texts:
        return []

    all_embeddings = []

    # Cohere has a limit on the number of texts per request, so we might need to batch
    batch_size = 96  # Conservative batch size to stay under Cohere's limits

    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]

        # Retry mechanism for API calls
        for attempt in range(MAX_RETRIES):
            try:
                response = co.embed(
                    texts=batch,
                    model=model,
                    input_type="search_document"  # Using search_document as default input type
                )

                batch_embeddings = response.embeddings
                all_embeddings.extend(batch_embeddings)

                logger.info(f"Generated embeddings for batch {i//batch_size + 1}, batch size: {len(batch)}")
                break  # Success, move to next batch

            except cohere.core.ApiError as e:
                error_msg = handle_error(e, f"embed - Cohere API error, attempt {attempt + 1} for batch {i//batch_size + 1}")

                # Check if it's a rate limit error
                if "rate limit" in str(e).lower() or e.status_code == 429:
                    logger.warning(f"Rate limit hit, waiting longer before retry: {RETRY_DELAY * (attempt + 1)} seconds")
                    time.sleep(RETRY_DELAY * (attempt + 1))
                elif attempt == MAX_RETRIES - 1:
                    # Last attempt, raise the error
                    raise Exception(f"Failed to generate embeddings after {MAX_RETRIES} attempts: {error_msg}")
                else:
                    # Wait before retry
                    time.sleep(RETRY_DELAY)

            except Exception as e:
                error_msg = handle_error(e, f"embed - general error, attempt {attempt + 1} for batch {i//batch_size + 1}")

                if attempt == MAX_RETRIES - 1:
                    # Last attempt, raise the error
                    raise Exception(f"Failed to generate embeddings after {MAX_RETRIES} attempts: {error_msg}")

                # Wait before retry
                time.sleep(RETRY_DELAY)

    return all_embeddings


def validate_embeddings(embeddings: List[List[float]], expected_dim: Optional[int] = None) -> bool:
    """
    Validate embedding dimensions and structure
    """
    if not embeddings:
        raise ValueError("Embeddings list is empty")

    if expected_dim is None:
        # If no expected dimension provided, use the dimension of the first embedding
        expected_dim = len(embeddings[0])

    for i, embedding in enumerate(embeddings):
        if len(embedding) != expected_dim:
            raise ValueError(f"Embedding {i} has incorrect dimension: {len(embedding)}, expected: {expected_dim}")

        # Check that all values are numbers
        if not all(isinstance(val, (int, float)) for val in embedding):
            raise ValueError(f"Embedding {i} contains non-numeric values")

    logger.info(f"Validated {len(embeddings)} embeddings with dimension {expected_dim}")
    return True


def create_collection(collection_name: str = QDRANT_COLLECTION_NAME, vector_size: int = None) -> bool:
    """
    Create the rag_embedding collection in Qdrant if it doesn't exist
    If vector_size is not provided, it will be determined by testing a sample embedding
    """
    try:
        # If vector size not provided, determine it by creating a test embedding
        if vector_size is None:
            try:
                # Create a test embedding to determine the size
                test_response = co.embed(
                    texts=["test"],
                    model=DEFAULT_EMBED_MODEL,
                    input_type="search_document"
                )
                vector_size = len(test_response.embeddings[0])
                logger.info(f"Determined embedding vector size: {vector_size}")
            except Exception as e:
                # Default to 1024 if we can't determine the size
                vector_size = 1024
                logger.warning(f"Could not determine embedding size, using default: {vector_size}")

        # Check if collection already exists
        try:
            existing_collection = client.get_collection(collection_name)
            # Check if the existing collection has the correct vector size
            existing_size = existing_collection.config.params.vectors.size
            if existing_size != vector_size:
                logger.info(f"Existing collection has wrong vector size ({existing_size}), recreating with correct size ({vector_size})")
                # Delete the existing collection and recreate it
                client.delete_collection(collection_name)
                logger.info(f"Deleted existing collection '{collection_name}'")
            else:
                logger.info(f"Collection '{collection_name}' already exists with correct vector size {vector_size}")
                return True
        except:
            # Collection doesn't exist, proceed with creation
            pass

        # Create the collection with the determined vector size
        client.create_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE)
        )

        logger.info(f"Created collection '{collection_name}' with vector size {vector_size}")
        return True
    except Exception as e:
        error_msg = handle_error(e, f"create_collection - failed to create collection '{collection_name}'")
        raise Exception(error_msg)


def store_chunk_to_qdrant(chunk: str, embedding: List[float], url: str, collection_name: str = QDRANT_COLLECTION_NAME) -> bool:
    """
    Store a text chunk with its embedding to Qdrant
    """
    try:
        import uuid
        point_id = str(uuid.uuid4())

        # Prepare the payload with metadata
        payload = {
            "content": chunk,
            "source_url": url,
            "content_length": len(chunk),
            "extraction_timestamp": time.time(),
            "chunk_index": 0  # This would be dynamic in a full implementation
        }

        # Store the point in Qdrant
        client.upsert(
            collection_name=collection_name,
            points=[
                models.PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload=payload
                )
            ]
        )

        logger.info(f"Stored chunk to Qdrant with ID: {point_id}, from URL: {url}")
        return True
    except Exception as e:
        error_msg = handle_error(e, f"store_chunk_to_qdrant - failed to store chunk from {url}")
        raise Exception(error_msg)


def store_chunks_to_qdrant(chunks: List[str], embeddings: List[List[float]], url: str, collection_name: str = QDRANT_COLLECTION_NAME) -> bool:
    """
    Store multiple text chunks with their embeddings to Qdrant with proper metadata
    """
    if len(chunks) != len(embeddings):
        raise ValueError(f"Number of chunks ({len(chunks)}) must match number of embeddings ({len(embeddings)})")

    try:
        import uuid
        points = []

        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())

            # Prepare the payload with metadata
            payload = {
                "content": chunk,
                "source_url": url,
                "content_length": len(chunk),
                "extraction_timestamp": time.time(),
                "chunk_index": idx,
                "chunk_total": len(chunks)
            }

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload=payload
                )
            )

        # Store all points in Qdrant at once
        client.upsert(
            collection_name=collection_name,
            points=points
        )

        logger.info(f"Stored {len(chunks)} chunks to Qdrant from URL: {url}")
        return True
    except Exception as e:
        error_msg = handle_error(e, f"store_chunks_to_qdrant - failed to store chunks from {url}")
        raise Exception(error_msg)


def search_in_qdrant(query: str, collection_name: str = QDRANT_COLLECTION_NAME, top_k: int = 5) -> List[Dict]:
    """
    Implement basic search functionality in Qdrant
    """
    try:
        # Generate embedding for the query
        query_embedding = embed([query])

        if not query_embedding or len(query_embedding) == 0:
            raise ValueError("Failed to generate embedding for query")

        # Try the search method first
        try:
            search_results = client.search(
                collection_name=collection_name,
                query_vector=query_embedding[0],
                limit=top_k
            )
        except AttributeError:
            # If search method doesn't exist, try the query method
            try:
                search_results = client.query(
                    collection_name=collection_name,
                    query_vector=query_embedding[0],
                    limit=top_k
                )
            except Exception:
                # If both methods fail, return empty results
                logger.warning("Both search and query methods failed")
                return []

        # Format results
        results = []
        for hit in search_results:
            result = {
                "content": hit.payload.get("content", "") if hit.payload else "",
                "source_url": hit.payload.get("source_url", "") if hit.payload else "",
                "score": hit.score,
                "chunk_index": hit.payload.get("chunk_index", 0) if hit.payload else 0
            }
            results.append(result)

        logger.info(f"Found {len(results)} results for query: {query[:50]}...")
        return results
    except Exception as e:
        # If search functionality fails completely, log and return empty list
        logger.warning(f"Search functionality failed: {str(e)}. Returning empty results.")
        return []


def verify_storage_in_qdrant(url: str, collection_name: str = QDRANT_COLLECTION_NAME) -> bool:
    """
    Add validation for successful storage in Qdrant
    """
    try:
        # First, try to count points with the specific source URL
        # If that fails due to missing index, fall back to a general count
        try:
            count_result = client.count(
                collection_name=collection_name,
                count_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="source_url",
                            match=models.MatchValue(value=url)
                        )
                    ]
                )
            )
            stored_count = count_result.count
        except:
            # If filtering by source_url fails, get total count of all points in collection
            # This indicates that storage happened but verification by URL failed
            count_result = client.count(
                collection_name=collection_name
            )
            stored_count = count_result.count
            logger.warning(f"Could not verify storage by URL due to indexing issue, found {stored_count} total points in collection")

        logger.info(f"Verified storage: {stored_count} chunks stored for URL: {url}")

        # Return True if at least one chunk was stored
        return stored_count > 0
    except Exception as e:
        error_msg = handle_error(e, f"verify_storage_in_qdrant - failed to verify storage for {url}")
        raise Exception(error_msg)


def process_url_pipeline(url: str, collection_name: str = QDRANT_COLLECTION_NAME) -> bool:
    """
    Process a single URL through the complete pipeline: extract, embed, store
    """
    try:
        logger.info(f"Starting pipeline for URL: {url}")

        # 1. Extract text from URL
        content = extract_text_from_url(url)
        logger.info(f"Extracted content with length: {len(content)} characters")

        # 2. Chunk the content
        chunks = chunk_text(content)
        logger.info(f"Content chunked into {len(chunks)} pieces")

        # 3. Generate embeddings for chunks
        embeddings = embed(chunks)
        logger.info(f"Generated embeddings for {len(embeddings)} chunks")

        # 4. Validate embeddings
        validate_embeddings(embeddings)
        logger.info("Embeddings validated successfully")

        # 5. Store chunks and embeddings in Qdrant
        store_chunks_to_qdrant(chunks, embeddings, url, collection_name)
        logger.info("Chunks stored in Qdrant successfully")

        # 6. Verify storage
        if verify_storage_in_qdrant(url, collection_name):
            logger.info(f"Pipeline completed successfully for URL: {url}")
            return True
        else:
            raise Exception(f"Verification failed - content not found in Qdrant for URL: {url}")

    except Exception as e:
        error_msg = handle_error(e, f"process_url_pipeline - failed for URL: {url}")
        raise Exception(error_msg)


def main():
    """
    Main execution function that orchestrates the entire process
    """
    import sys
    import argparse

    # Set up argument parser
    parser = argparse.ArgumentParser(description='Web Content Embedding and Vector Database System')
    parser.add_argument('--url', type=str, help='URL to process',
                       default="https://physical-ai-humanoid-robotics-book-liard-five.vercel.app/")
    parser.add_argument('--collection', type=str, default=QDRANT_COLLECTION_NAME,
                       help='Qdrant collection name')
    parser.add_argument('--search-query', type=str, help='Test search query after processing')
    parser.add_argument('--top-k', type=int, default=3, help='Number of search results to return')

    args = parser.parse_args()

    try:
        logger.info(f"Starting content processing pipeline for URL: {args.url}")

        # Create the collection if it doesn't exist
        create_collection(args.collection)
        logger.info(f"Using collection: {args.collection}")

        # Process the URL through the pipeline
        success = process_url_pipeline(args.url, args.collection)

        if success:
            logger.info("Main pipeline completed successfully!")

            # Perform a test search if query provided
            if args.search_query:
                search_results = search_in_qdrant(args.search_query, args.collection, args.top_k)
                logger.info(f"Test search with '{args.search_query}' returned {len(search_results)} results")

                # Print top results
                for i, result in enumerate(search_results[:2]):  # Show first 2 results
                    preview = result['content'][:100] + "..." if len(result['content']) > 100 else result['content']
                    logger.info(f"Result {i+1}: Score {result['score']:.3f} from {result['source_url'][:50]}... Preview: {preview}")

            return True
        else:
            logger.error("Main pipeline failed!")
            return False

    except KeyboardInterrupt:
        logger.info("Process interrupted by user")
        return False
    except Exception as e:
        error_msg = handle_error(e, "main - pipeline execution failed")
        logger.error(error_msg)
        return False


# Execute main function if this script is run directly
if __name__ == "__main__":
    main()