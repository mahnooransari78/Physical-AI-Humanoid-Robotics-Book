"""
Unit test for metadata validation in backend/tests/unit/test_retrieval_service.py
"""
import pytest
from unittest.mock import Mock, patch
from backend.src.models.content_chunk import ContentChunk
from backend.src.models.query_result import QueryResult
from backend.src.services.retrieval_service import RetrievalService
from backend.src.services.qdrant_client import QdrantClient


class TestRetrievalService:
    """Unit tests for RetrievalService class."""

    def test_initialization(self):
        """Test RetrievalService initialization."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        assert service.qdrant_client == mock_client

    def test_validate_metadata_valid_chunk(self):
        """Test validate_metadata returns True for a valid content chunk."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create a valid content chunk
        content_chunk = ContentChunk(
            id="test_id",
            content="Test content",
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com",
            section="test_section",
            chunk_id="test_chunk_id",
            metadata={"key": "value"}
        )

        result = service.validate_metadata([content_chunk])

        assert result is True

    def test_validate_metadata_invalid_url(self):
        """Test validate_metadata returns False for invalid URL."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create a content chunk with invalid URL using model_construct to bypass validation
        content_chunk = ContentChunk.model_construct(
            id="test_id",
            content="Test content",
            embedding=[0.1, 0.2, 0.3],
            url="invalid_url",  # Invalid URL format
            section="test_section",
            chunk_id="test_chunk_id",
            metadata={"key": "value"}
        )

        result = service.validate_metadata([content_chunk])

        assert result is False

    def test_validate_metadata_missing_fields(self):
        """Test validate_metadata returns False for missing required fields."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create a content chunk with empty content (invalid) using model_construct to bypass validation
        content_chunk = ContentChunk.model_construct(
            id="test_id",
            content="",  # Empty content is invalid
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com",
            section="test_section",
            chunk_id="test_chunk_id",
            metadata={"key": "value"}
        )

        result = service.validate_metadata([content_chunk])

        assert result is False

    def test_validate_metadata_multiple_chunks_all_valid(self):
        """Test validate_metadata returns True when all chunks are valid."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create valid content chunks
        chunk1 = ContentChunk(
            id="test_id1",
            content="Test content 1",
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com/1",
            section="test_section1",
            chunk_id="test_chunk_id1",
            metadata={"key": "value1"}
        )

        chunk2 = ContentChunk(
            id="test_id2",
            content="Test content 2",
            embedding=[0.4, 0.5, 0.6],
            url="https://example.com/2",
            section="test_section2",
            chunk_id="test_chunk_id2",
            metadata={"key": "value2"}
        )

        result = service.validate_metadata([chunk1, chunk2])

        assert result is True

    def test_validate_metadata_multiple_chunks_one_invalid(self):
        """Test validate_metadata returns False when at least one chunk is invalid."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create one valid and one invalid content chunk
        valid_chunk = ContentChunk(
            id="test_id1",
            content="Test content 1",
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com/1",
            section="test_section1",
            chunk_id="test_chunk_id1",
            metadata={"key": "value1"}
        )

        invalid_chunk = ContentChunk.model_construct(  # Invalid due to empty content
            id="test_id2",
            content="",  # Empty content is invalid
            embedding=[0.4, 0.5, 0.6],
            url="https://example.com/2",
            section="test_section2",
            chunk_id="test_chunk_id2",
            metadata={"key": "value2"}
        )

        result = service.validate_metadata([valid_chunk, invalid_chunk])

        assert result is False

    def test_validate_metadata_empty_list(self):
        """Test validate_metadata returns True for empty list."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        result = service.validate_metadata([])

        assert result is True

    def test_validate_metadata_with_query_results(self):
        """Test validate_metadata works with QueryResult objects."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create a valid content chunk
        content_chunk = ContentChunk(
            id="test_id",
            content="Test content",
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com",
            section="test_section",
            chunk_id="test_chunk_id",
            metadata={"key": "value"}
        )

        # Create a QueryResult with the valid content chunk
        query_result = QueryResult(
            content_chunk=content_chunk,
            similarity_score=0.8,
            rank=1
        )

        result = service.validate_metadata_from_results([query_result])

        assert result is True

    def test_validate_metadata_from_results_invalid(self):
        """Test validate_metadata_from_results returns False for invalid results."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create an invalid content chunk (empty content) using model_construct to bypass validation
        content_chunk = ContentChunk.model_construct(
            id="test_id",
            content="",  # Invalid: empty content
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com",
            section="test_section",
            chunk_id="test_chunk_id",
            metadata={"key": "value"}
        )

        # Create a QueryResult with the invalid content chunk
        query_result = QueryResult(
            content_chunk=content_chunk,
            similarity_score=0.8,
            rank=1
        )

        result = service.validate_metadata_from_results([query_result])

        assert result is False

    def test_retrieve_similar_content(self):
        """Test retrieve_similar_content method raises NotImplementedError."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # This method should raise NotImplementedError as implemented
        with pytest.raises(NotImplementedError):
            service.retrieve_similar_content("test query", top_k=5)