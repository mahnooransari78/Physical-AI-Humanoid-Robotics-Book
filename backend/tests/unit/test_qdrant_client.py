"""
Unit test for QdrantClient in backend/tests/unit/test_qdrant_client.py
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from backend.src.models.query_request import QueryRequest
from backend.src.models.query_result import QueryResult
from backend.src.models.content_chunk import ContentChunk
from backend.src.services.qdrant_client import QdrantClient


class TestQdrantClient:
    """Unit tests for QdrantClient class."""

    def test_initialization(self):
        """Test QdrantClient initialization."""
        client = QdrantClient(
            host="localhost",
            port=6333,
            collection_name="test_collection",
            timeout=30
        )

        assert client.host == "localhost"
        assert client.port == 6333
        assert client.collection_name == "test_collection"
        assert client.timeout == 30

    def test_from_config(self):
        """Test QdrantClient.from_config method."""
        with patch('backend.src.services.qdrant_client.load_config') as mock_load_config:
            # Mock the config object
            mock_config = Mock()
            mock_config.host = "test_host"
            mock_config.port = 1234
            mock_config.collection_name = "test_collection"
            mock_config.api_key = "test_key"
            mock_config.timeout = 45
            mock_load_config.return_value = mock_config

            client = QdrantClient.from_config()

            assert client.host == "test_host"
            assert client.port == 1234
            assert client.collection_name == "test_collection"
            assert client.api_key == "test_key"
            assert client.timeout == 45

    def test_validate_connection_success(self):
        """Test validate_connection returns True when connection is healthy."""
        with patch('backend.src.services.qdrant_client.QdrantBaseClient') as mock_base_client:
            mock_instance = Mock()
            # Mock the collections response properly
            mock_collections_response = Mock()
            mock_collections_response.collections = []
            mock_instance.get_collections.return_value = mock_collections_response
            mock_base_client.return_value = mock_instance

            client = QdrantClient(skip_connection_validation=False)  # Test actual connection validation
            result = client.validate_connection()

            assert result is True
            mock_instance.get_collections.assert_called_once()

    def test_validate_connection_failure(self):
        """Test validate_connection returns False when connection fails."""
        with patch('backend.src.services.qdrant_client.QdrantBaseClient') as mock_base_client:
            mock_instance = Mock()
            mock_instance.get_collections.side_effect = Exception("Connection failed")
            mock_base_client.return_value = mock_instance

            client = QdrantClient(skip_connection_validation=False)  # Test actual connection validation
            result = client.validate_connection()

            assert result is False

    def test_search_with_valid_query(self):
        """Test search method with valid query parameters."""
        with patch('backend.src.services.qdrant_client.QdrantBaseClient') as mock_base_client:
            # Setup mock client
            mock_instance = Mock()
            mock_base_client.return_value = mock_instance

            # Mock the search results
            mock_search_result = Mock()
            mock_search_result.payload = {
                "id": "test_id",
                "content": "test content",
                "embedding": [0.1, 0.2, 0.3],  # Add embedding to match ContentChunk validation
                "url": "http://example.com",
                "section": "test_section",
                "chunk_id": "test_chunk_id",
                "metadata": {"key": "value"}
            }
            mock_search_result.score = 0.8
            mock_instance.search.return_value = [mock_search_result]

            # Create a QdrantClient instance
            client = QdrantClient(collection_name="test_collection", skip_connection_validation=True)

            # Create a query request
            query = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3],
                top_k=5,
                threshold=0.5
            )

            # Perform the search
            results = client.search(query)

            # Verify the results
            assert len(results) == 1
            assert isinstance(results[0], QueryResult)
            assert results[0].similarity_score == 0.8
            assert results[0].content_chunk.id == "test_id"
            assert results[0].content_chunk.content == "test content"
            assert results[0].content_chunk.url == "http://example.com"

            # Verify the search was called with correct parameters
            mock_instance.search.assert_called_once_with(
                collection_name="test_collection",
                query_vector=[0.1, 0.2, 0.3],
                limit=5,
                score_threshold=0.5,
                query_filter=None,
                with_payload=True,
                with_vectors=False
            )

    def test_search_missing_embedding(self):
        """Test search method raises error when embedding is not provided."""
        client = QdrantClient(skip_connection_validation=True)

        # Create a query request without embedding
        query = QueryRequest(
            query_text="test query",
            top_k=5,
            threshold=0.5
        )

        with pytest.raises(ValueError, match="Query embedding must be provided for similarity search"):
            client.search(query)

    def test_search_connection_error(self):
        """Test search method raises ConnectionError when Qdrant is unreachable."""
        with patch.object(QdrantClient, 'validate_connection', return_value=False):
            client = QdrantClient()

            query = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3],
                top_k=5,
                threshold=0.5
            )

            with pytest.raises(ConnectionError, match="Qdrant connection is not established"):
                client.search(query)

    def test_collection_exists(self):
        """Test _collection_exists method."""
        with patch('backend.src.services.qdrant_client.QdrantBaseClient') as mock_base_client:
            mock_instance = Mock()
            # Mock the collections response properly
            mock_collections_response = Mock()
            mock_collection = Mock()
            mock_collection.name = "test_collection"
            mock_collections_response.collections = [mock_collection]
            mock_instance.get_collections.return_value = mock_collections_response
            mock_base_client.return_value = mock_instance

            client = QdrantClient(collection_name="test_collection", skip_connection_validation=False)  # Test actual logic
            result = client._collection_exists()

            assert result is True

    def test_collection_not_exists(self):
        """Test _collection_exists returns False when collection doesn't exist."""
        with patch('backend.src.services.qdrant_client.QdrantBaseClient') as mock_base_client:
            mock_instance = Mock()
            # Mock the collections response properly
            mock_collections_response = Mock()
            mock_collection = Mock()
            mock_collection.name = "other_collection"  # Different from test_collection
            mock_collections_response.collections = [mock_collection]
            mock_instance.get_collections.return_value = mock_collections_response
            mock_base_client.return_value = mock_instance

            client = QdrantClient(collection_name="test_collection", skip_connection_validation=False)  # Test actual logic
            result = client._collection_exists()

            assert result is False