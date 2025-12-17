"""
Test for retrieval consistency across multiple identical queries in backend/tests/integration/test_consistency.py
"""
import pytest
from unittest.mock import Mock, patch
from backend.src.models.query_request import QueryRequest
from backend.src.services.qdrant_client import QdrantClient


class TestRetrievalConsistency:
    """Tests for retrieval consistency across multiple identical queries."""

    def test_consistent_results_across_identical_queries(self):
        """Test that identical queries return consistent results."""
        with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
            mock_client_instance = Mock()
            mock_qdrant_class.return_value = mock_client_instance

            # Mock the same results for each search call
            mock_result = Mock()
            mock_result.payload = {
                "id": "consistent_id",
                "content": "Consistent test content across queries",
                "url": "https://example.com/consistent",
                "section": "consistent_section",
                "chunk_id": "consistent_chunk_001",
                "metadata": {"source": "consistency_test"}
            }
            mock_result.score = 0.82
            mock_client_instance.search.return_value = [mock_result]
            mock_client_instance.validate_connection.return_value = True

            client = QdrantClient(host="test", port=6333, collection_name="consistency_test")

            query = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,
                top_k=5,
                threshold=0.5
            )

            # Execute the same query multiple times
            results1 = client.search(query)
            results2 = client.search(query)
            results3 = client.search(query)

            # Verify consistency of results
            assert len(results1) == len(results2) == len(results3)
            assert len(results1) > 0  # Ensure we got results

            # Compare the content of the results
            for r1, r2, r3 in zip(results1, results2, results3):
                assert r1.similarity_score == r2.similarity_score == r3.similarity_score
                assert r1.content_chunk.id == r2.content_chunk.id == r3.content_chunk.id
                assert r1.content_chunk.content == r2.content_chunk.content == r3.content_chunk.content
                assert r1.content_chunk.url == r2.content_chunk.url == r3.content_chunk.url

    def test_consistent_ranking_across_queries(self):
        """Test that ranking remains consistent across multiple queries."""
        with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
            mock_client_instance = Mock()
            mock_qdrant_class.return_value = mock_client_instance

            # Mock multiple results with different scores
            result1 = Mock()
            result1.payload = {
                "id": "high_rank_id",
                "content": "High rank content",
                "url": "https://example.com/high",
                "section": "high_section",
                "chunk_id": "high_chunk_001",
                "metadata": {"rank": "high"}
            }
            result1.score = 0.9

            result2 = Mock()
            result2.payload = {
                "id": "medium_rank_id",
                "content": "Medium rank content",
                "url": "https://example.com/medium",
                "section": "medium_section",
                "chunk_id": "medium_chunk_001",
                "metadata": {"rank": "medium"}
            }
            result2.score = 0.7

            result3 = Mock()
            result3.payload = {
                "id": "low_rank_id",
                "content": "Low rank content",
                "url": "https://example.com/low",
                "section": "low_section",
                "chunk_id": "low_chunk_001",
                "metadata": {"rank": "low"}
            }
            result3.score = 0.6

            # Always return results in the same order (by score)
            mock_client_instance.search.return_value = [result1, result2, result3]
            mock_client_instance.validate_connection.return_value = True

            client = QdrantClient(host="test", port=6333, collection_name="consistency_test")

            query = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,
                top_k=10,
                threshold=0.5
            )

            # Execute the same query multiple times
            results1 = client.search(query)
            results2 = client.search(query)
            results3 = client.search(query)

            # Verify that the ranking/order is consistent
            assert len(results1) == len(results2) == len(results3) == 3

            # Check that the order is maintained across queries
            for i in range(len(results1)):
                assert results1[i].content_chunk.id == results2[i].content_chunk.id == results3[i].content_chunk.id
                assert results1[i].similarity_score == results2[i].similarity_score == results3[i].similarity_score
                # Scores should be in descending order
                if i > 0:
                    assert results1[i].similarity_score <= results1[i-1].similarity_score

    def test_consistent_filtering_across_queries(self):
        """Test that filtering behavior is consistent across multiple queries."""
        with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
            mock_client_instance = Mock()
            mock_qdrant_class.return_value = mock_client_instance

            # Mock results where some are above threshold and some are below
            high_score_result = Mock()
            high_score_result.payload = {
                "id": "above_threshold_id",
                "content": "Above threshold content",
                "url": "https://example.com/above",
                "section": "above_section",
                "chunk_id": "above_chunk_001",
                "metadata": {"score": "high"}
            }
            high_score_result.score = 0.8  # Above 0.6 threshold

            low_score_result = Mock()
            low_score_result.payload = {
                "id": "below_threshold_id",
                "content": "Below threshold content",
                "url": "https://example.com/below",
                "section": "below_section",
                "chunk_id": "below_chunk_001",
                "metadata": {"score": "low"}
            }
            low_score_result.score = 0.4  # Below 0.6 threshold

            # Always return both results from the mock, but filtering should only return the high score one
            mock_client_instance.search.return_value = [high_score_result, low_score_result]
            mock_client_instance.validate_connection.return_value = True

            client = QdrantClient(host="test", port=6333, collection_name="consistency_test")

            # Use a threshold that should filter out the low score result
            query = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,
                top_k=5,
                threshold=0.6  # This should filter out the 0.4 score result
            )

            # Execute the same query multiple times
            results1 = client.search(query)
            results2 = client.search(query)
            results3 = client.search(query)

            # Verify that filtering is consistent - only the high score result should be returned
            assert len(results1) == len(results2) == len(results3) == 1
            assert results1[0].content_chunk.id == "above_threshold_id"
            assert results1[0].similarity_score == 0.8
            assert results2[0].content_chunk.id == "above_threshold_id"
            assert results3[0].content_chunk.id == "above_threshold_id"

    def test_consistent_behavior_with_different_thresholds(self):
        """Test consistency when using different thresholds."""
        with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
            mock_client_instance = Mock()
            mock_qdrant_class.return_value = mock_client_instance

            # Mock multiple results with different scores
            result1 = Mock()
            result1.payload = {"id": "id1", "content": "content1", "url": "url1", "section": "section1", "chunk_id": "chunk1", "metadata": {}}
            result1.score = 0.9

            result2 = Mock()
            result2.payload = {"id": "id2", "content": "content2", "url": "url2", "section": "section2", "chunk_id": "chunk2", "metadata": {}}
            result2.score = 0.7

            result3 = Mock()
            result3.payload = {"id": "id3", "content": "content3", "url": "url3", "section": "section3", "chunk_id": "chunk3", "metadata": {}}
            result3.score = 0.5

            mock_client_instance.search.return_value = [result1, result2, result3]
            mock_client_instance.validate_connection.return_value = True

            client = QdrantClient(host="test", port=6333, collection_name="consistency_test")

            # Test with different thresholds across multiple calls
            query_high_threshold = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,
                top_k=5,
                threshold=0.8  # Should only return result1
            )

            query_medium_threshold = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,
                top_k=5,
                threshold=0.6  # Should return result1 and result2
            )

            query_low_threshold = QueryRequest(
                query_embedding=[0.1, 0.2, 0.3, 0.4, 0.5] * 10,
                top_k=5,
                threshold=0.4  # Should return all results
            )

            # Execute each query multiple times and verify consistency
            high_results_1 = client.search(query_high_threshold)
            high_results_2 = client.search(query_high_threshold)
            assert len(high_results_1) == len(high_results_2) == 1
            assert high_results_1[0].content_chunk.id == high_results_2[0].content_chunk.id == "id1"

            medium_results_1 = client.search(query_medium_threshold)
            medium_results_2 = client.search(query_medium_threshold)
            assert len(medium_results_1) == len(medium_results_2) == 2
            assert {r.content_chunk.id for r in medium_results_1} == {r.content_chunk.id for r in medium_results_2}
            assert {"id1", "id2"} == {r.content_chunk.id for r in medium_results_1}

            low_results_1 = client.search(query_low_threshold)
            low_results_2 = client.search(query_low_threshold)
            assert len(low_results_1) == len(low_results_2) == 3
            assert {r.content_chunk.id for r in low_results_1} == {r.content_chunk.id for r in low_results_2}
            assert {"id1", "id2", "id3"} == {r.content_chunk.id for r in low_results_1}