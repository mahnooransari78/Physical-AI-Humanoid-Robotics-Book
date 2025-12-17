"""
Performance benchmark for retrieval pipeline in backend/tests/performance/benchmark_retrieval.py
"""
import time
import pytest
from unittest.mock import Mock, patch
from backend.src.models.query_request import QueryRequest
from backend.src.services.qdrant_client import QdrantClient
from backend.src.services.retrieval_service import RetrievalService


class BenchmarkRetrieval:
    """Performance benchmarks for the retrieval pipeline."""

    def setup_method(self):
        """Setup for benchmark tests."""
        # Create a sample embedding for testing
        self.sample_embedding = [0.1, 0.2, 0.3, 0.4, 0.5] * 100  # 500-dimensional vector
        self.query = QueryRequest(
            query_embedding=self.sample_embedding,
            top_k=10,
            threshold=0.5
        )

    def test_search_performance_single_query(self):
        """Benchmark single query performance."""
        with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
            mock_client_instance = Mock()
            mock_qdrant_class.return_value = mock_client_instance

            # Mock a result
            mock_result = Mock()
            mock_result.payload = {
                "id": "perf_test_id",
                "content": "Performance test content",
                "url": "https://example.com/perf",
                "section": "perf_section",
                "chunk_id": "perf_chunk_001",
                "metadata": {"source": "benchmark"}
            }
            mock_result.score = 0.8
            mock_client_instance.search.return_value = [mock_result]
            mock_client_instance.validate_connection.return_value = True

            client = QdrantClient(host="test", port=6333, collection_name="perf_test")

            # Measure search performance
            start_time = time.time()
            results = client.search(self.query)
            end_time = time.time()

            search_time = end_time - start_time

            print(f"Single query search time: {search_time:.4f} seconds")
            print(f"Results returned: {len(results)}")

            # Performance requirement: single query should complete in under 500ms
            assert search_time < 0.5, f"Search took {search_time:.4f}s, which exceeds 500ms threshold"

    def test_search_performance_multiple_queries(self):
        """Benchmark performance with multiple sequential queries."""
        with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
            mock_client_instance = Mock()
            mock_qdrant_class.return_value = mock_client_instance

            # Mock results
            mock_result = Mock()
            mock_result.payload = {
                "id": "multi_perf_test_id",
                "content": "Multiple query performance test content",
                "url": "https://example.com/multi-perf",
                "section": "multi_perf_section",
                "chunk_id": "multi_perf_chunk_001",
                "metadata": {"source": "benchmark_multi"}
            }
            mock_result.score = 0.75
            mock_client_instance.search.return_value = [mock_result]
            mock_client_instance.validate_connection.return_value = True

            client = QdrantClient(host="test", port=6333, collection_name="perf_test")

            num_queries = 10
            start_time = time.time()

            for i in range(num_queries):
                results = client.search(self.query)

            end_time = time.time()

            total_time = end_time - start_time
            avg_time_per_query = total_time / num_queries

            print(f"Total time for {num_queries} queries: {total_time:.4f} seconds")
            print(f"Average time per query: {avg_time_per_query:.4f} seconds")

            # Performance requirement: average query should complete in under 500ms
            assert avg_time_per_query < 0.5, f"Average query time {avg_time_per_query:.4f}s exceeds 500ms threshold"

    def test_retrieval_service_performance(self):
        """Benchmark retrieval service performance."""
        with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
            mock_client_instance = Mock()
            mock_qdrant_class.return_value = mock_client_instance

            # Create a proper result structure
            from backend.src.models.content_chunk import ContentChunk
            from backend.src.models.query_result import QueryResult

            content_chunk = ContentChunk(
                id="service_perf_id",
                content="Service performance test content",
                embedding=[0.1, 0.2, 0.3],
                url="https://example.com/service-perf",
                section="service_perf_section",
                chunk_id="service_perf_chunk_001",
                metadata={"source": "benchmark_service"}
            )

            query_result = QueryResult(
                content_chunk=content_chunk,
                similarity_score=0.8,
                rank=1
            )

            mock_client_instance.search.return_value = [query_result]
            mock_client_instance.validate_connection.return_value = True

            client = QdrantClient(host="test", port=6333, collection_name="perf_test")
            service = RetrievalService(client)

            # Measure service performance
            start_time = time.time()
            results = service.retrieve_similar_content_with_embedding(
                query_embedding=self.sample_embedding,
                top_k=5,
                threshold=0.5
            )
            end_time = time.time()

            service_time = end_time - start_time

            print(f"Service retrieval time: {service_time:.4f} seconds")
            print(f"Results with service: {len(results)}")

            # Performance requirement: service query should complete in under 600ms (allowing for service overhead)
            assert service_time < 0.6, f"Service retrieval took {service_time:.4f}s, which exceeds 600ms threshold"

    def test_metadata_validation_performance(self):
        """Benchmark metadata validation performance with various result sizes."""
        from backend.src.models.content_chunk import ContentChunk
        from backend.src.models.query_result import QueryResult

        # Create varying sizes of result sets to test performance scaling
        result_sizes = [1, 10, 50, 100]

        for size in result_sizes:
            # Create a list of results
            results = []
            for i in range(size):
                content_chunk = ContentChunk(
                    id=f"validation_test_id_{i}",
                    content=f"Content for validation test {i}",
                    embedding=[0.1, 0.2, 0.3],
                    url=f"https://example.com/test{i}",
                    section=f"section_{i}",
                    chunk_id=f"chunk_{i:03d}",
                    metadata={"source": f"benchmark_{i}"}
                )

                query_result = QueryResult(
                    content_chunk=content_chunk,
                    similarity_score=0.7 + (i * 0.001),  # Slightly different scores
                    rank=i + 1
                )
                results.append(query_result)

            # Create a dummy client for the service
            with patch('qdrant_client.QdrantClient') as mock_qdrant_class:
                mock_client_instance = Mock()
                mock_qdrant_class.return_value = mock_client_instance
                client = QdrantClient(host="test", port=6333, collection_name="perf_test")
                service = RetrievalService(client)

                # Measure validation performance
                start_time = time.time()
                is_valid = service.validate_metadata_from_results(results)
                end_time = time.time()

                validation_time = end_time - start_time

                print(f"Metadata validation for {size} results: {validation_time:.4f} seconds")
                print(f"Validation result: {is_valid}")

                # Performance requirement: validation should be efficient even for large result sets
                # Using a loose threshold since we're using mock data
                max_expected_time = 0.1 + (size * 0.001)  # Allow some time to scale with size
                assert validation_time < max_expected_time, f"Validation for {size} results took too long: {validation_time:.4f}s"


def run_benchmarks():
    """Run all performance benchmarks and report results."""
    benchmark = BenchmarkRetrieval()
    benchmark.setup_method()

    print("Running retrieval pipeline performance benchmarks...")
    print("=" * 60)

    # Run each benchmark
    benchmark.test_search_performance_single_query()
    print("✓ Single query performance test passed")

    benchmark.test_search_performance_multiple_queries()
    print("✓ Multiple queries performance test passed")

    benchmark.test_retrieval_service_performance()
    print("✓ Retrieval service performance test passed")

    benchmark.test_metadata_validation_performance()
    print("✓ Metadata validation performance test passed")

    print("=" * 60)
    print("All performance benchmarks completed successfully!")


if __name__ == "__main__":
    run_benchmarks()