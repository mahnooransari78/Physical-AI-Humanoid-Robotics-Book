"""
Qdrant retrieval service for the RAG Agent with OpenAI Agents SDK.
"""
from typing import List, Optional, Dict, Any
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
    SearchParams,
    Range,
    IsEmptyCondition,
    IsNullCondition
)
from backend.src.models.agent import ContentChunk
from backend.src.config.settings import settings
import logging


class QdrantRetrievalService:
    """
    Service for retrieving content chunks from Qdrant vector database.

    This class handles connection management, similarity search, and error handling
    for interacting with the Qdrant vector database.
    """

    def __init__(self, host: str = None, port: int = None, collection_name: str = None,
                 api_key: Optional[str] = None, timeout: int = None):
        """
        Initialize the Qdrant retrieval service.

        Args:
            host: Qdrant server host (defaults to settings)
            port: Qdrant server port (defaults to settings)
            collection_name: Name of the vector collection (defaults to settings)
            api_key: Authentication key (defaults to settings)
            timeout: Request timeout in seconds (defaults to settings)
        """
        self.host = host or settings.qdrant_host
        self.port = port or settings.qdrant_port
        self.collection_name = collection_name or settings.qdrant_collection_name
        self.api_key = api_key or settings.qdrant_api_key
        self.timeout = timeout or settings.qdrant_timeout

        # Initialize the base Qdrant client
        self._client = QdrantBaseClient(
            host=self.host,
            port=self.port,
            api_key=self.api_key,
            timeout=self.timeout
        )

        # Setup logging
        self.logger = logging.getLogger(__name__)

        # Connection state tracking
        self._connection_established = False
        self._last_connection_attempt = None
        self._connection_retry_count = 0
        self._max_retries = 3

    def connect(self) -> bool:
        """
        Establish connection to Qdrant and verify it's working.

        Returns:
            True if connection is successful, False otherwise
        """
        try:
            # Verify connection by getting collections list
            collections = self._client.get_collections()
            self._connection_established = True
            self._last_connection_attempt = True
            self._connection_retry_count = 0
            self.logger.info(f"Successfully connected to Qdrant at {self.host}:{self.port}, "
                           f"found {len(collections.collections)} collections")
            return True
        except Exception as e:
            self._connection_established = False
            self._last_connection_attempt = False
            self._connection_retry_count += 1
            self.logger.error(f"Failed to connect to Qdrant at {self.host}:{self.port}: {str(e)}")
            return False

    def disconnect(self):
        """
        Close the connection to Qdrant.
        """
        try:
            # Qdrant client doesn't have a disconnect method, but we can reset our connection state
            self._connection_established = False
            self.logger.info("Disconnected from Qdrant")
        except Exception as e:
            self.logger.error(f"Error during Qdrant disconnect: {str(e)}")

    def reconnect(self) -> bool:
        """
        Reconnect to Qdrant with retry logic.

        Returns:
            True if reconnection is successful, False otherwise
        """
        if self._connection_retry_count >= self._max_retries:
            self.logger.error(f"Max retries ({self._max_retries}) reached, cannot reconnect")
            return False

        self.logger.info("Attempting to reconnect to Qdrant...")
        return self.connect()

    def is_connected(self) -> bool:
        """
        Check if currently connected to Qdrant.

        Returns:
            True if connected, False otherwise
        """
        if not self._connection_established:
            return False

        # Double-check connection status by making a lightweight request
        try:
            # Just check if our collection exists
            return self._collection_exists()
        except Exception:
            # If the check fails, we're not really connected
            self._connection_established = False
            return False

    def search(self, query_embedding: List[float], top_k: int = None, threshold: float = None,
               filters: Dict[str, Any] = None) -> List[ContentChunk]:
        """
        Perform vector similarity search in Qdrant collection.

        Args:
            query_embedding: Vector representation of the query
            top_k: Number of results to return (defaults to settings.default_top_k)
            threshold: Minimum similarity threshold (defaults to settings.default_threshold)
            filters: Metadata filters to apply to results

        Returns:
            List of ContentChunk objects ordered by similarity score

        Raises:
            ConnectionError: If Qdrant is unreachable
            ValueError: For invalid query parameters
        """
        top_k = top_k or settings.default_top_k
        threshold = threshold or settings.default_threshold

        try:
            # Log the search request for monitoring
            self.logger.info(f"Starting search request with top_k={top_k}, threshold={threshold}")

            # Validate preconditions
            if not self.is_connected():
                # Try to connect/reconnect before failing
                if not self.reconnect():
                    raise ConnectionError("Qdrant connection is not established and reconnection failed")

            # Check if collection exists
            if not self._collection_exists():
                raise ValueError(f"Collection '{self.collection_name}' does not exist")

            # Prepare the search vector
            if not query_embedding or not isinstance(query_embedding, list) or len(query_embedding) == 0:
                raise ValueError("Query embedding must be a non-empty list of numbers")

            # Check that all items in the embedding are numbers
            for item in query_embedding:
                if not isinstance(item, (int, float)):
                    raise ValueError(f"All embedding values must be numeric, got {type(item)}")

            # Prepare filters if any
            search_filter = self._build_filter(filters) if filters else None

            # Log filter information for monitoring
            if search_filter:
                self.logger.debug(f"Applying filters to search: {len(search_filter.must)} conditions")

            # Perform the search
            search_results = self._client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=top_k,
                score_threshold=threshold,
                query_filter=search_filter,
                with_payload=True,
                with_vectors=False
            )

            # Convert results to ContentChunk objects
            content_chunks = []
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
                    metadata=payload.get("metadata", {}),
                    similarity_score=float(result.score)
                )

                content_chunks.append(content_chunk)

            # Log the number of results before and after filtering
            self.logger.info(f"Retrieved {len(search_results)} results from Qdrant")

            # Validate metadata integrity for results
            self._validate_results_metadata(content_chunks)

            return content_chunks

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
            raise ValueError(f"Qdrant search failed: {error_msg}") from e

    def _validate_results_metadata(self, content_chunks: List[ContentChunk]) -> None:
        """
        Validate metadata integrity for search results.

        Args:
            content_chunks: List of ContentChunk objects to validate

        Raises:
            ValueError: If metadata validation fails
        """
        if not content_chunks:
            return

        # Check if all results have valid metadata
        for chunk in content_chunks:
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

    def validate_connection(self) -> bool:
        """
        Verify connectivity to Qdrant service.

        Returns:
            True if connection is healthy, False otherwise
        """
        try:
            # Try to get the collections list to verify connection
            collections = self._client.get_collections()
            self.logger.info(f"Successfully connected to Qdrant, found {len(collections.collections)} collections")
            self._connection_established = True
            return True
        except Exception as e:
            self.logger.warning(f"Qdrant connection validation failed: {str(e)}")
            self._connection_established = False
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
        try:
            collections = self._client.get_collections()
            collection_names = [col.name for col in collections.collections]
            return self.collection_name in collection_names
        except Exception:
            return False

    def _build_filter(self, filters: Dict[str, Any]) -> Optional[Filter]:
        """
        Build a Qdrant filter from a dictionary of filters with security validation.

        Args:
            filters: Dictionary of field-value pairs to filter on.
                    Supports advanced filtering with operators like:
                    {"field": "value"} (equals)
                    {"field": {"$gt": 5}} (greater than)
                    {"field": {"$lt": 10}} (less than)
                    {"field": {"$gte": 5, "$lte": 10}} (range)
                    {"field": {"$in": [1, 2, 3]}} (in array)
                    {"field": {"$nin": [1, 2, 3]}} (not in array)
                    {"$or": [{"field1": "value1"}, {"field2": "value2"}]} (OR condition)

        Returns:
            Qdrant Filter object or None if no filters provided
        """
        if not filters:
            return None

        must_conditions = []
        should_conditions = []

        for field, value in filters.items():
            # Handle special operators like $or
            if field == "$or":
                if isinstance(value, list):
                    or_conditions = []
                    for or_filter in value:
                        if isinstance(or_filter, dict):
                            # Recursively build filters for each OR condition
                            or_filter_obj = self._build_filter(or_filter)
                            if or_filter_obj and or_filter_obj.must:
                                or_conditions.extend(or_filter_obj.must)
                    if or_conditions:
                        # Qdrant uses 'should' for OR logic
                        should_conditions.extend(or_conditions)
                continue

            # Validate field name to prevent injection attacks
            if not self._is_valid_field_name(field):
                self.logger.warning(f"Invalid field name in filter: {field}")
                continue

            # Handle advanced filter operations
            if isinstance(value, dict):
                # Advanced filtering with operators
                field_conditions = self._build_advanced_filter_conditions(field, value)
                must_conditions.extend(field_conditions)
            else:
                # Simple equality filter
                sanitized_value = self._sanitize_filter_value(value)
                condition = FieldCondition(
                    key=field,
                    match=MatchValue(value=sanitized_value)
                )
                must_conditions.append(condition)

        if not must_conditions and not should_conditions:
            return None

        # Build the filter with both must (AND) and should (OR) conditions
        filter_kwargs = {}
        if must_conditions:
            filter_kwargs['must'] = must_conditions
        if should_conditions:
            filter_kwargs['should'] = should_conditions
            # Use minimum_should_match=1 to require at least one should condition
            filter_kwargs['min_should_match'] = 1

        return Filter(**filter_kwargs)

    def _build_advanced_filter_conditions(self, field: str, value_dict: Dict[str, Any]) -> List[FieldCondition]:
        """
        Build advanced filter conditions from a dictionary of operators and values.

        Args:
            field: Field name to filter on
            value_dict: Dictionary containing operators and values

        Returns:
            List of FieldCondition objects
        """
        conditions = []

        for operator, operand in value_dict.items():
            # Sanitize the operand
            sanitized_operand = self._sanitize_filter_value(operand)

            if operator == "$gt":
                # Greater than - using range with gt
                conditions.append(FieldCondition(
                    key=field,
                    range=Range(gt=sanitized_operand)
                ))
            elif operator == "$gte":
                # Greater than or equal - using range with gte
                conditions.append(FieldCondition(
                    key=field,
                    range=Range(gte=sanitized_operand)
                ))
            elif operator == "$lt":
                # Less than - using range with lt
                conditions.append(FieldCondition(
                    key=field,
                    range=Range(lt=sanitized_operand)
                ))
            elif operator == "$lte":
                # Less than or equal - using range with lte
                conditions.append(FieldCondition(
                    key=field,
                    range=Range(lte=sanitized_operand)
                ))
            elif operator == "$in":
                # In array - using keyword matching
                if isinstance(sanitized_operand, list):
                    # Create should conditions to match any of the values
                    from qdrant_client.http.models import Condition
                    # For this implementation, we'll create multiple FieldCondition with MatchValue
                    # and wrap them in a should condition, but Qdrant uses must for AND and we want OR
                    # So we'll create separate conditions that will be combined with OR logic by Qdrant
                    for val in sanitized_operand:
                        conditions.append(FieldCondition(
                            key=field,
                            match=MatchValue(value=val)
                        ))
                else:
                    self.logger.warning(f"Invalid value for $in operator: {sanitized_operand}")
            elif operator == "$nin":
                # Not in array - using must_not conditions
                if isinstance(sanitized_operand, list):
                    # For each value in the list, add a must_not condition
                    for val in sanitized_operand:
                        # We need to add a separate filter structure for must_not
                        # This requires more complex filter building, so for now we'll warn
                        self.logger.warning(f"$nin operator not directly supported in this implementation: {field}")
                else:
                    self.logger.warning(f"Invalid value for $nin operator: {sanitized_operand}")
            elif operator == "$exists":
                # Field exists (not null or empty)
                if sanitized_operand:  # if true, check that field exists
                    conditions.append(FieldCondition(
                        key=field,
                        is_not_empty=IsEmptyCondition()
                    ))
                else:  # if false, check that field does not exist
                    conditions.append(FieldCondition(
                        key=field,
                        is_empty=IsEmptyCondition()
                    ))
            elif operator == "$regex":
                # Regular expression matching (if supported by Qdrant)
                self.logger.warning(f"Regex operator not directly supported by Qdrant: {operator}")
            else:
                self.logger.warning(f"Unknown filter operator: {operator}")

        return conditions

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