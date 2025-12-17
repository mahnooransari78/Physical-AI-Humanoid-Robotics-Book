"""
Additional unit tests for retrieval service in backend/tests/unit/test_retrieval_service_additional.py
"""
import pytest
from unittest.mock import Mock, patch
from backend.src.models.content_chunk import ContentChunk
from backend.src.models.query_result import QueryResult
from backend.src.models.query_request import QueryRequest
from backend.src.services.retrieval_service import RetrievalService, cached_query
from backend.src.services.qdrant_client import QdrantClient


class TestRetrievalServiceAdditional:
    """Additional unit tests for RetrievalService class."""

    def test_validate_result_consistency_no_results(self):
        """Test validate_result_consistency with no results."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Mock search to return empty results
        mock_client.search.return_value = []

        result = service.validate_result_consistency([0.1, 0.2, 0.3], num_executions=2)

        # Should still return a valid consistency result structure
        assert "consistency_score" in result
        assert "is_consistent" in result
        assert "executions" in result

    def test_validate_result_consistency_with_errors(self):
        """Test validate_result_consistency when some executions fail."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Mock search to raise an exception for some calls
        def mock_search_side_effect(query):
            if len(mock_client.search.call_args_list) % 2 == 0:  # Every other call
                raise Exception("Search failed")
            else:
                # Return valid results for successful calls
                chunk = ContentChunk(
                    id="test_id",
                    content="Test content",
                    embedding=[0.1, 0.2, 0.3],
                    url="https://example.com",
                    section="test_section",
                    chunk_id="test_chunk_id",
                    metadata={"key": "value"}
                )
                result = QueryResult(
                    content_chunk=chunk,
                    similarity_score=0.8,
                    rank=1
                )
                return [result]

        mock_client.search.side_effect = mock_search_side_effect

        result = service.validate_result_consistency([0.1, 0.2, 0.3], num_executions=3)

        # Should have errors recorded
        assert len(result["errors"]) > 0
        assert "failed" in result["errors"][0].lower()

    def test_get_metadata_summary_empty_results(self):
        """Test get_metadata_summary with empty results."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        result = service.get_metadata_summary([])

        assert result["total_results"] == 0
        assert result["unique_sources"] == 0
        assert result["metadata_fields"] == []

    def test_get_metadata_summary_with_results(self):
        """Test get_metadata_summary with valid results."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create test results
        chunk1 = ContentChunk(
            id="id1",
            content="Content 1",
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com/1",
            section="section1",
            chunk_id="chunk1",
            metadata={"type": "doc", "lang": "en"}
        )

        chunk2 = ContentChunk(
            id="id2",
            content="Content 2",
            embedding=[0.4, 0.5, 0.6],
            url="https://example.com/2",
            section="section2",
            chunk_id="chunk2",
            metadata={"type": "doc", "format": "pdf"}  # Different metadata
        )

        result1 = QueryResult(content_chunk=chunk1, similarity_score=0.8, rank=1)
        result2 = QueryResult(content_chunk=chunk2, similarity_score=0.7, rank=2)

        summary = service.get_metadata_summary([result1, result2])

        assert summary["total_results"] == 2
        assert summary["unique_sources"] == 2  # Two different URLs
        assert summary["unique_sections"] == 2  # Two different sections
        # Should have both 'type', 'lang', and 'format' metadata fields
        assert "type" in summary["metadata_fields"]
        assert "lang" in summary["metadata_fields"]
        assert "format" in summary["metadata_fields"]
        assert len(summary["sources"]) == 2

    def test_track_performance_metrics(self):
        """Test track_performance_metrics functionality."""
        import time
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        start_time = time.time() - 0.1  # Simulate 100ms operation
        metrics = service.track_performance_metrics("test_operation", start_time, result_count=5)

        assert metrics["operation"] == "test_operation"
        assert metrics["result_count"] == 5
        assert 0.0 < metrics["duration_seconds"] < 0.2  # Should be around 0.1 seconds
        assert metrics["performance_rating"] in ["excellent", "good", "fair", "poor"]

    def test_rate_performance(self):
        """Test the private _rate_performance method through its usage."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        import time
        # Test excellent performance (very fast)
        start_time = time.time() - 0.05  # 50ms
        metrics = service.track_performance_metrics("fast_op", start_time, 0)
        assert metrics["performance_rating"] == "excellent"

        # Test poor performance (slow)
        start_time = time.time() - 0.8  # 800ms
        metrics = service.track_performance_metrics("slow_op", start_time, 0)
        assert metrics["performance_rating"] == "poor"

    def test_validate_url_accessibility(self):
        """Test validate_url_accessibility method."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        urls = [
            "https://example.com",
            "http://test.org",
            "invalid-url",
            "https://another-domain.net"
        ]

        results = service.validate_url_accessibility(urls)

        # Should return a result for each URL
        assert len(results) == 4
        # Valid URLs should be True, invalid ones False
        assert results["https://example.com"] == True
        assert results["http://test.org"] == True
        assert results["https://another-domain.net"] == True
        # The invalid URL format should be False
        assert results["invalid-url"] == False

    def test_retrieve_similar_content_not_implemented(self):
        """Test that retrieve_similar_content raises NotImplementedError."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        with pytest.raises(NotImplementedError):
            service.retrieve_similar_content("test query")

    def test_validate_end_to_end_pipeline_connection_failure(self):
        """Test validate_end_to_end_pipeline when connection fails."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Mock failed connection
        mock_client.validate_connection.return_value = False

        result = service.validate_end_to_end_pipeline([0.1, 0.2, 0.3])

        # Should report connection failure
        assert result["connection_successful"] == False
        assert result["search_successful"] == False
        assert result["overall_success"] == False
        assert len(result["errors"]) > 0

    def test_cache_decorator_functionality(self):
        """Test the caching decorator functionality."""
        mock_client = Mock(spec=QdrantClient)
        service = RetrievalService(mock_client)

        # Create a test chunk and result
        chunk = ContentChunk(
            id="cached_id",
            content="Cached content",
            embedding=[0.1, 0.2, 0.3],
            url="https://example.com/cached",
            section="cached_section",
            chunk_id="cached_chunk_id",
            metadata={"source": "cache_test"}
        )
        query_result = QueryResult(
            content_chunk=chunk,
            similarity_score=0.85,
            rank=1
        )

        # Mock the client search to return the same result each time
        mock_client.search.return_value = [query_result]

        # Call the method twice with the same parameters
        result1 = service.retrieve_similar_content_with_embedding([0.1, 0.2, 0.3], top_k=5, threshold=0.5)
        result2 = service.retrieve_similar_content_with_embedding([0.1, 0.2, 0.3], top_k=5, threshold=0.5)

        # The underlying search should have only been called once due to caching
        assert mock_client.search.call_count == 1

        # Results should be identical
        assert len(result1) == len(result2) == 1
        assert result1[0].content_chunk.id == result2[0].content_chunk.id