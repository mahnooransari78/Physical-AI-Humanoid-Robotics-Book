from typing import List, Optional
from qdrant_client import QdrantClient as QdrantBaseClient
from qdrant_client.http.models import (
    PointStruct,
    VectorParams,
    Distance,
    Filter,
    FieldCondition,
    MatchValue,
    PayloadSchemaType,
    CreateCollection,
    SearchParams
)
from ..models.content_chunk import ContentChunk
from ..models.query_result import QueryResult
from ..models.query_request import QueryRequest
from ..lib.similarity_utils import cosine_similarity
from ..config import load_config
import logging


class QdrantClient:
    """
    Qdrant client implementation for vector similarity search in Qdrant collection.

    This class handles connection management, similarity search, and error handling
    for interacting with the Qdrant vector database.
    """

    def __init__(self, host: str = "localhost", port: int = 6333, collection_name: str = "content_chunks",
                 api_key: Optional[str] = None, timeout: int = 30, skip_connection_validation: bool = False):
        """
        Initialize the Qdrant client.

        Args:
            host: Qdrant server host
            port: Qdrant server port
            collection_name: Name of the vector collection
            api_key: Authentication key (optional)
            timeout: Request timeout in seconds
            skip_connection_validation: Skip connection validation for testing purposes
        """
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.api_key = api_key
        self.timeout = timeout
        self.skip_connection_validation = skip_connection_validation

        # Initialize the base Qdrant client
        self._client = QdrantBaseClient(
            host=host,
            port=port,
            api_key=api_key,
            timeout=timeout
        )

        # Setup logging
        self.logger = logging.getLogger(__name__)

    @classmethod
    def from_config(cls, skip_connection_validation: bool = False) -> 'QdrantClient':
        """
        Create a QdrantClient instance from environment configuration.

        Args:
            skip_connection_validation: Skip connection validation for testing purposes

        Returns:
            QdrantClient instance initialized with configuration from environment
        """
        config = load_config()
        return cls(
            host=config.host,
            port=config.port,
            collection_name=config.collection_name,
            api_key=config.api_key,
            timeout=config.timeout,
            skip_connection_validation=skip_connection_validation
        )

    def search(self, query: QueryRequest) -> List[QueryResult]:
        """
        Perform vector similarity search in Qdrant collection.

        Args:
            query: QueryRequest object containing search parameters

        Returns:
            List of QueryResult objects ordered by similarity score

        Raises:
            ConnectionError: If Qdrant is unreachable
            ValueError: For invalid query parameters
        """
        try:
            # Log the search request for monitoring
            self.logger.info(f"Starting search request with top_k={query.top_k}, threshold={query.threshold}")

            # Validate preconditions (skip for testing)
            if not self.skip_connection_validation:
                if not self.validate_connection():
                    raise ConnectionError("Qdrant connection is not established")

            # Check if collection exists (skip for testing)
            if not self.skip_connection_validation:
                if not self._collection_exists():
                    raise ValueError(f"Collection '{self.collection_name}' does not exist")

            # Prepare the search vector
            search_vector = query.query_embedding
            if search_vector is None:
                # If no embedding is provided, we'd need to generate it from the text
                # For now, we'll require the embedding to be provided
                raise ValueError("Query embedding must be provided for similarity search")

            # Prepare filters if any
            search_filter = self._build_filter(query.filters) if query.filters else None

            # Log filter information for monitoring
            if search_filter:
                self.logger.debug(f"Applying filters to search: {len(search_filter.must)} conditions")

            # Perform the search
            search_results = self._client.search(
                collection_name=self.collection_name,
                query_vector=search_vector,
                limit=query.top_k,
                score_threshold=query.threshold,
                query_filter=search_filter,
                with_payload=True,
                with_vectors=False
            )

            # Convert results to QueryResult objects
            query_results = []
            for idx, result in enumerate(search_results):
                # Extract content chunk from payload
                payload = result.payload
                content_chunk = ContentChunk(
                    id=payload.get("id", ""),
                    content=payload.get("content", ""),
                    embedding=payload.get("embedding", []),
                    url=payload.get("url", ""),
                    section=payload.get("section", ""),
                    chunk_id=payload.get("chunk_id", ""),
                    metadata=payload.get("metadata", {})
                )

                query_result = QueryResult(
                    content_chunk=content_chunk,
                    similarity_score=float(result.score),
                    rank=idx + 1
                )

                query_results.append(query_result)

            # Filter results based on threshold
            filtered_results = [
                result for result in query_results
                if result.similarity_score >= query.threshold
            ]

            # Log the number of results before and after filtering
            self.logger.info(f"Retrieved {len(search_results)} results before filtering, {len(filtered_results)} after threshold filtering")

            # Validate metadata integrity for results
            self._validate_results_metadata(filtered_results)

            return filtered_results

        except ConnectionError:
            # Re-raise connection errors as they are already properly formatted
            self.logger.error("Connection error during Qdrant search")
            raise
        except ValueError:
            # Re-raise value errors as they are already properly formatted
            self.logger.error("Value error during Qdrant search")
            raise
        except Exception as e:
            # Handle other exceptions with appropriate error handling
            error_msg = str(e)
            self.logger.error(f"Error during Qdrant search: {error_msg}")

            # Check if it's a connection-related error
            if "connection" in error_msg.lower() or "timeout" in error_msg.lower() or "refused" in error_msg.lower():
                raise ConnectionError(f"Qdrant service unavailable: {error_msg}")

            # For other errors, raise a more generic retrieval error
            from ..exceptions import SimilaritySearchError
            raise SimilaritySearchError(f"Search failed: {error_msg}") from e

    def _validate_results_metadata(self, query_results: List[QueryResult]) -> None:
        """
        Validate metadata integrity for search results.

        Args:
            query_results: List of QueryResult objects to validate

        Raises:
            MetadataValidationError: If metadata validation fails
        """
        from ..exceptions import MetadataValidationError

        if not query_results:
            return

        # Check if all results have valid metadata
        for result in query_results:
            chunk = result.content_chunk

            # Validate URL format
            if not chunk.url or not self._is_valid_url(chunk.url):
                self.logger.warning(f"Invalid URL in result: {chunk.url}")
                # Note: We log the issue but don't raise an exception to avoid breaking the search
                # In a production system, you might want to make this configurable

            # Validate required fields
            if not chunk.id or not chunk.id.strip():
                self.logger.warning(f"Missing ID in result: {chunk.id}")

            if not chunk.content or not chunk.content.strip():
                self.logger.warning(f"Missing content in result: {chunk.id}")

            if not chunk.section or not chunk.section.strip():
                self.logger.warning(f"Missing section in result: {chunk.id}")

            if not chunk.chunk_id or not chunk.chunk_id.strip():
                self.logger.warning(f"Missing chunk_id in result: {chunk.id}")

    def _is_valid_url(self, url: str) -> bool:
        """
        Validate URL format using regex.

        Args:
            url: URL string to validate

        Returns:
            True if URL is valid, False otherwise
        """
        if not url or not isinstance(url, str):
            return False

        import re
        # Basic URL regex pattern
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
            r'localhost|'  # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)

        return url_pattern.match(url) is not None

    def search_with_fallback(self, query: QueryRequest, fallback_threshold: float = 0.1) -> List[QueryResult]:
        """
        Perform vector similarity search with fallback mechanism when Qdrant is unavailable.

        Args:
            query: QueryRequest object containing search parameters
            fallback_threshold: Minimum threshold to try with if initial search fails

        Returns:
            List of QueryResult objects or empty list if all fallbacks fail
        """
        try:
            # Try the primary search
            return self.search(query)
        except ConnectionError:
            self.logger.warning("Primary Qdrant search failed due to connection error, attempting fallback")

            # In a real implementation, you might have a fallback mechanism
            # For example, searching in a local cache or alternative storage
            # For now, we'll just return an empty list as a simple fallback
            self.logger.info("Returning empty results as fallback due to Qdrant unavailability")
            return []
        except Exception as e:
            self.logger.warning(f"Primary Qdrant search failed: {str(e)}, attempting fallback with lower threshold")

            # Try with a lower threshold as a fallback
            try:
                fallback_query = QueryRequest(
                    query_embedding=query.query_embedding,
                    top_k=query.top_k,
                    threshold=fallback_threshold,
                    filters=query.filters
                )
                return self.search(fallback_query)
            except Exception:
                self.logger.error("Fallback search also failed")
                return []

    def validate_connection(self) -> bool:
        """
        Verify connectivity to Qdrant service.

        Returns:
            True if connection is healthy, False otherwise
        """
        # If connection validation is skipped (for testing), return True immediately
        if self.skip_connection_validation:
            return True

        try:
            # Try to get the collections list to verify connection
            collections = self._client.get_collections()
            self.logger.info(f"Successfully connected to Qdrant, found {len(collections.collections)} collections")
            return True
        except Exception as e:
            self.logger.warning(f"Qdrant connection validation failed: {str(e)}")
            return False

    def get_collection_info(self) -> dict:
        """
        Get information about the current collection.

        Returns:
            Dictionary with collection information
        """
        try:
            if not self._collection_exists():
                return {"exists": False, "points_count": 0}

            collection_info = self._client.get_collection(self.collection_name)
            return {
                "exists": True,
                "points_count": collection_info.points_count,
                "config": {
                    "vector_size": collection_info.config.params.vector_size,
                    "distance": collection_info.config.params.distance.value
                }
            }
        except Exception as e:
            self.logger.error(f"Error getting collection info: {str(e)}")
            return {"exists": False, "error": str(e)}

    def _collection_exists(self) -> bool:
        """
        Check if the collection exists.

        Returns:
            True if collection exists, False otherwise
        """
        # If connection validation is skipped (for testing), assume collection exists
        if self.skip_connection_validation:
            return True

        try:
            collections = self._client.get_collections()
            collection_names = [col.name for col in collections.collections]
            return self.collection_name in collection_names
        except Exception:
            return False

    def _build_filter(self, filters: dict) -> Optional[Filter]:
        """
        Build a Qdrant filter from a dictionary of filters with security validation.

        Args:
            filters: Dictionary of field-value pairs to filter on

        Returns:
            Qdrant Filter object or None if no filters provided
        """
        if not filters:
            return None

        conditions = []
        for field, value in filters.items():
            # Validate field name to prevent injection attacks
            if not self._is_valid_field_name(field):
                self.logger.warning(f"Invalid field name in filter: {field}")
                continue

            # Sanitize value to prevent injection
            sanitized_value = self._sanitize_filter_value(value)

            condition = FieldCondition(
                key=field,
                match=MatchValue(value=sanitized_value)
            )
            conditions.append(condition)

        if not conditions:
            return None

        return Filter(must=conditions)

    def _is_valid_field_name(self, field_name: str) -> bool:
        """
        Validate that the field name is safe to use in queries.

        Args:
            field_name: Field name to validate

        Returns:
            True if field name is valid, False otherwise
        """
        if not field_name or not isinstance(field_name, str):
            return False

        # Only allow alphanumeric characters, underscores, and dots
        import re
        pattern = r'^[a-zA-Z0-9_.]+$'
        return bool(re.match(pattern, field_name))

    def _sanitize_filter_value(self, value):
        """
        Sanitize filter values to prevent injection attacks.

        Args:
            value: Value to sanitize

        Returns:
            Sanitized value
        """
        # For now, we'll just ensure the value is of a safe type
        # In a production system, you might want more sophisticated sanitization
        if isinstance(value, (str, int, float, bool)):
            return value
        elif value is None:
            return value
        else:
            # Convert to string as a fallback, but this might not be ideal for all use cases
            return str(value)

    def create_collection(self, vector_size: int = 1536, distance: Distance = Distance.COSINE) -> bool:
        """
        Create a collection in Qdrant if it doesn't exist.

        Args:
            vector_size: Size of the vectors to be stored
            distance: Distance metric to use for similarity search

        Returns:
            True if collection was created or already existed
        """
        try:
            if self._collection_exists():
                self.logger.info(f"Collection '{self.collection_name}' already exists")
                return True

            # Create the collection
            self._client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=vector_size, distance=distance)
            )

            self.logger.info(f"Created collection '{self.collection_name}'")
            return True
        except Exception as e:
            self.logger.error(f"Error creating collection: {str(e)}")
            return False

    def upsert_points(self, content_chunks: List[ContentChunk]) -> bool:
        """
        Upsert content chunks as points in the Qdrant collection.

        Args:
            content_chunks: List of ContentChunk objects to store

        Returns:
            True if upsert was successful
        """
        try:
            points = []
            for chunk in content_chunks:
                point = PointStruct(
                    id=chunk.id,
                    vector=chunk.embedding,
                    payload={
                        "id": chunk.id,
                        "content": chunk.content,
                        "url": chunk.url,
                        "section": chunk.section,
                        "chunk_id": chunk.chunk_id,
                        "metadata": chunk.metadata
                    }
                )
                points.append(point)

            self._client.upsert(
                collection_name=self.collection_name,
                points=points
            )

            self.logger.info(f"Upserted {len(content_chunks)} points to collection '{self.collection_name}'")
            return True
        except Exception as e:
            self.logger.error(f"Error upserting points: {str(e)}")
            return False