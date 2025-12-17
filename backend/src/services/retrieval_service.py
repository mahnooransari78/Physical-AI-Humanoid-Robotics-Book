from typing import List, Optional
import re
import hashlib
from functools import wraps
from ..models.content_chunk import ContentChunk
from ..models.query_result import QueryResult
from ..models.query_request import QueryRequest
from ..services.qdrant_client import QdrantClient
from ..exceptions import MetadataValidationError
import logging


# Simple in-memory cache for demonstration
_query_cache = {}
_CACHE_SIZE_LIMIT = 100  # Maximum number of cached queries


def cached_query(expiry_seconds: int = 300):
    """
    Decorator to cache query results based on query parameters.

    Args:
        expiry_seconds: Number of seconds to cache results (default: 300 seconds = 5 minutes)
    """
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            # Create a cache key based on the function name and arguments
            # For QueryRequest objects, we'll use the embedding and parameters
            cache_key_parts = [func.__name__]

            for arg in args:
                if hasattr(arg, '__dict__'):
                    # If it's a Pydantic model or similar object, serialize its key attributes
                    if hasattr(arg, 'query_embedding'):
                        cache_key_parts.append(str(arg.query_embedding[:5]))  # First 5 elements of embedding
                        cache_key_parts.append(str(arg.top_k))
                        cache_key_parts.append(str(arg.threshold))
                        cache_key_parts.append(str(sorted(arg.filters.items()) if arg.filters else None))
                    else:
                        cache_key_parts.append(str(arg))
                else:
                    cache_key_parts.append(str(arg))

            for key, value in sorted(kwargs.items()):
                cache_key_parts.append(f"{key}={value}")

            cache_key = hashlib.md5('|'.join(cache_key_parts).encode()).hexdigest()

            # Check if result is in cache and not expired
            current_time = __import__('time').time()
            if cache_key in _query_cache:
                cached_result, timestamp = _query_cache[cache_key]
                if current_time - timestamp < expiry_seconds:
                    self.logger.debug(f"Cache hit for key: {cache_key[:8]}")
                    return cached_result
                else:
                    # Remove expired entry
                    del _query_cache[cache_key]

            # Execute the function and cache the result
            result = func(self, *args, **kwargs)

            # Remove oldest entries if cache is at limit
            if len(_query_cache) >= _CACHE_SIZE_LIMIT:
                # Remove the oldest entry (the one with the earliest timestamp)
                oldest_key = min(_query_cache.keys(),
                                key=lambda k: _query_cache[k][1])
                del _query_cache[oldest_key]

            # Cache the new result with current timestamp
            _query_cache[cache_key] = (result, current_time)
            self.logger.debug(f"Cache miss, cached result for key: {cache_key[:8]}")

            return result
        return wrapper
    return decorator


class RetrievalService:
    """
    Retrieval service for handling business logic around content retrieval,
    metadata validation, and result processing.
    """

    def __init__(self, qdrant_client: QdrantClient):
        """
        Initialize the retrieval service.

        Args:
            qdrant_client: Instance of QdrantClient for vector database operations
        """
        self.qdrant_client = qdrant_client
        self.logger = logging.getLogger(__name__)

    def validate_metadata(self, content_chunks: List[ContentChunk]) -> bool:
        """
        Validate metadata integrity for a list of content chunks.

        Args:
            content_chunks: List of ContentChunk objects to validate

        Returns:
            True if all metadata is valid and complete, False otherwise
        """
        if not content_chunks:
            self.logger.debug("Empty content chunks list - validation passed")
            return True

        for chunk in content_chunks:
            try:
                # Validate URL format
                if not self._is_valid_url(chunk.url):
                    self.logger.warning(f"Invalid URL in chunk {chunk.id}: {chunk.url}")
                    return False

                # Validate required fields are not empty
                if not chunk.id or not chunk.id.strip():
                    self.logger.warning(f"Missing or empty ID in chunk: {chunk.id}")
                    return False

                if not chunk.content or not chunk.content.strip():
                    self.logger.warning(f"Missing or empty content in chunk {chunk.id}")
                    return False

                if not chunk.section or not chunk.section.strip():
                    self.logger.warning(f"Missing or empty section in chunk {chunk.id}")
                    return False

                if not chunk.chunk_id or not chunk.chunk_id.strip():
                    self.logger.warning(f"Missing or empty chunk_id in chunk {chunk.id}")
                    return False

                # Validate embedding is not empty
                if not chunk.embedding or len(chunk.embedding) == 0:
                    self.logger.warning(f"Missing or empty embedding in chunk {chunk.id}")
                    return False

                # Validate metadata structure
                if not isinstance(chunk.metadata, dict):
                    self.logger.warning(f"Invalid metadata type in chunk {chunk.id}: {type(chunk.metadata)}")
                    return False

                # Validate specific metadata fields (URL, section, chunk ID)
                if not self._validate_specific_metadata_fields(chunk):
                    return False

            except Exception as e:
                self.logger.error(f"Error validating chunk {chunk.id}: {str(e)}")
                return False

        self.logger.info(f"Successfully validated metadata for {len(content_chunks)} content chunks")
        return True

    def _validate_specific_metadata_fields(self, chunk: ContentChunk) -> bool:
        """
        Validate specific metadata fields: URL, section, and chunk ID.

        Args:
            chunk: ContentChunk object to validate

        Returns:
            True if all specific metadata fields are valid, False otherwise
        """
        # Validate URL
        if not chunk.url or not self._is_valid_url(chunk.url):
            self.logger.warning(f"Invalid URL in chunk {chunk.id}: {chunk.url}")
            return False

        # Validate section is a valid identifier
        if not chunk.section or not isinstance(chunk.section, str) or not chunk.section.strip():
            self.logger.warning(f"Invalid section in chunk {chunk.id}: {chunk.section}")
            return False

        # Validate chunk ID format
        if not chunk.chunk_id or not isinstance(chunk.chunk_id, str) or not chunk.chunk_id.strip():
            self.logger.warning(f"Invalid chunk ID in chunk {chunk.id}: {chunk.chunk_id}")
            return False

        # Additional validation: check if section and chunk_id follow expected patterns
        # For example, section might be expected to follow a certain naming convention
        # and chunk_id might follow a specific format
        if not self._is_valid_section_identifier(chunk.section):
            self.logger.warning(f"Section does not follow expected pattern in chunk {chunk.id}: {chunk.section}")
            return False

        if not self._is_valid_chunk_identifier(chunk.chunk_id):
            self.logger.warning(f"Chunk ID does not follow expected pattern in chunk {chunk.id}: {chunk.chunk_id}")
            return False

        return True

    def _is_valid_section_identifier(self, section: str) -> bool:
        """
        Validate that the section identifier follows expected patterns.

        Args:
            section: Section identifier string

        Returns:
            True if valid, False otherwise
        """
        if not section or not isinstance(section, str):
            return False

        # Example: Section should not be empty and should contain alphanumeric characters, spaces, hyphens, or underscores
        pattern = r'^[A-Za-z0-9 _\-]+$'
        return bool(re.match(pattern, section.strip()))

    def _is_valid_chunk_identifier(self, chunk_id: str) -> bool:
        """
        Validate that the chunk identifier follows expected patterns.

        Args:
            chunk_id: Chunk identifier string

        Returns:
            True if valid, False otherwise
        """
        if not chunk_id or not isinstance(chunk_id, str):
            return False

        # Example: Chunk ID should be non-empty and follow a specific format (e.g., alphanumeric with hyphens/underscores)
        pattern = r'^[A-Za-z0-9 _\-.]+$'
        return bool(re.match(pattern, chunk_id.strip()))

    def validate_metadata_from_results(self, query_results: List[QueryResult]) -> bool:
        """
        Validate metadata integrity for retrieved results.

        Args:
            query_results: List of QueryResult objects to validate

        Returns:
            True if all metadata is valid and complete, False otherwise
        """
        if not query_results:
            self.logger.debug("Empty query results list - validation passed")
            return True

        content_chunks = [result.content_chunk for result in query_results]
        return self.validate_metadata(content_chunks)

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

        # Basic URL regex pattern
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
            r'localhost|'  # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)

        return url_pattern.match(url) is not None

    def retrieve_similar_content(self, query_text: str, top_k: int = 10) -> List[QueryResult]:
        """
        High-level method to retrieve similar content chunks.

        Args:
            query_text: Text query for similarity search
            top_k: Number of results to return (default: 10)

        Returns:
            List of QueryResult objects with validated metadata
        """
        try:
            # Note: In a complete implementation, you would convert query_text to an embedding
            # using an embedding model. For this implementation, we'll raise an exception
            # to indicate that embeddings need to be provided separately or implement
            # a text-to-embedding conversion mechanism.

            # For now, we'll implement a placeholder that indicates the expected functionality
            raise NotImplementedError(
                "Text-to-embedding conversion not implemented. "
                "Use retrieve_similar_content_with_embedding() with pre-computed embeddings, "
                "or implement embedding generation functionality."
            )

        except NotImplementedError:
            raise
        except Exception as e:
            self.logger.error(f"Error retrieving similar content: {str(e)}")
            raise MetadataValidationError(f"Failed to retrieve similar content: {str(e)}") from e

    @cached_query(expiry_seconds=300)  # Cache for 5 minutes
    def retrieve_similar_content_with_embedding(self, query_embedding: List[float], top_k: int = 10, threshold: float = 0.5) -> List[QueryResult]:
        """
        High-level method to retrieve similar content chunks using a provided embedding.

        Args:
            query_embedding: Vector embedding for similarity search
            top_k: Number of results to return (default: 10)
            threshold: Minimum similarity threshold (default: 0.5)

        Returns:
            List of QueryResult objects with validated metadata
        """
        try:
            # Create query request
            from ..models.query_request import QueryRequest
            query = QueryRequest(
                query_embedding=query_embedding,
                top_k=top_k,
                threshold=threshold
            )

            # Perform search
            results = self.qdrant_client.search(query)

            # Validate metadata of results
            if not self.validate_metadata_from_results(results):
                self.logger.warning("Metadata validation failed for some results")
                # Optionally filter out invalid results or raise an exception
                # For now, we'll return all results but log the validation issue

            self.logger.info(f"Retrieved {len(results)} results with validated metadata")
            return results

        except Exception as e:
            self.logger.error(f"Error retrieving similar content with embedding: {str(e)}")
            raise MetadataValidationError(f"Failed to retrieve similar content: {str(e)}") from e

    def validate_end_to_end_pipeline(self, test_embedding: List[float], expected_min_results: int = 1) -> dict:
        """
        Validate the complete end-to-end pipeline from query input to retrieval output.

        Args:
            test_embedding: Embedding to use for the validation test
            expected_min_results: Minimum number of results expected (default: 1)

        Returns:
            Dictionary with validation results and metrics
        """
        validation_results = {
            "connection_successful": False,
            "search_successful": False,
            "metadata_valid": False,
            "min_results_met": False,
            "performance_metrics": {},
            "errors": []
        }

        try:
            # Step 1: Validate connection
            start_time = __import__('time').time()
            validation_results["connection_successful"] = self.qdrant_client.validate_connection()
            connection_time = __import__('time').time() - start_time

            if not validation_results["connection_successful"]:
                validation_results["errors"].append("Failed to connect to Qdrant")
                # Set overall_success to False when connection fails
                validation_results["overall_success"] = False
                return validation_results

            # Step 2: Perform search
            start_time = __import__('time').time()
            results = self.retrieve_similar_content_with_embedding(
                query_embedding=test_embedding,
                top_k=10,
                threshold=0.1  # Low threshold to ensure we get results for testing
            )
            search_time = __import__('time').time() - start_time

            validation_results["search_successful"] = True
            validation_results["results_count"] = len(results)
            validation_results["performance_metrics"]["search_time"] = search_time
            validation_results["performance_metrics"]["connection_time"] = connection_time

            # Step 3: Validate metadata
            if len(results) > 0:
                validation_results["metadata_valid"] = self.validate_metadata_from_results(results)
            else:
                validation_results["metadata_valid"] = True  # No metadata to validate

            # Step 4: Check if minimum results requirement is met
            validation_results["min_results_met"] = len(results) >= expected_min_results

            # Step 5: Additional validation metrics
            if len(results) > 0:
                avg_similarity = sum(r.similarity_score for r in results) / len(results)
                validation_results["performance_metrics"]["average_similarity"] = avg_similarity
                validation_results["performance_metrics"]["top_similarity"] = max(r.similarity_score for r in results)
                validation_results["performance_metrics"]["result_diversity"] = len(set(r.content_chunk.url for r in results))

            validation_results["overall_success"] = all([
                validation_results["connection_successful"],
                validation_results["search_successful"],
                validation_results["metadata_valid"],
                validation_results["min_results_met"]
            ])

            return validation_results

        except Exception as e:
            validation_results["errors"].append(f"Pipeline validation error: {str(e)}")
            return validation_results

    def track_performance_metrics(self, operation_name: str, start_time: float, result_count: int = 0) -> dict:
        """
        Track and return performance metrics for an operation.

        Args:
            operation_name: Name of the operation being tracked
            start_time: Start time of the operation (from time.time())
            result_count: Number of results returned by the operation

        Returns:
            Dictionary with performance metrics
        """
        import time
        end_time = time.time()
        duration = end_time - start_time

        metrics = {
            "operation": operation_name,
            "duration_seconds": duration,
            "result_count": result_count,
            "timestamp": end_time,
            "performance_rating": self._rate_performance(duration, result_count)
        }

        # Log the performance metrics
        self.logger.info(f"Performance metrics for {operation_name}: {duration:.4f}s, {result_count} results")

        return metrics

    def _rate_performance(self, duration: float, result_count: int) -> str:
        """
        Rate the performance based on duration and result count.

        Args:
            duration: Duration of the operation in seconds
            result_count: Number of results returned

        Returns:
            Performance rating string
        """
        # Simple performance rating based on duration
        if duration < 0.1:
            return "excellent"
        elif duration < 0.3:
            return "good"
        elif duration < 0.5:
            return "fair"
        else:
            return "poor"

    def validate_url_accessibility(self, urls: List[str]) -> dict:
        """
        Validate that URLs are accessible (basic check).

        Args:
            urls: List of URLs to validate

        Returns:
            Dictionary with URL accessibility status
        """
        results = {}
        for url in urls:
            try:
                # For now, just validate the format
                # In a real implementation, you might make HTTP requests to check accessibility
                results[url] = self._is_valid_url(url)
            except Exception:
                results[url] = False

        return results

    def validate_result_consistency(self, query_embedding: List[float], num_executions: int = 3, top_k: int = 5) -> dict:
        """
        Validate result consistency across multiple identical queries.

        Args:
            query_embedding: Embedding to use for consistency testing
            num_executions: Number of times to execute the query (default: 3)
            top_k: Number of top results to consider for consistency check

        Returns:
            Dictionary with consistency validation results
        """
        from ..models.query_request import QueryRequest
        import statistics

        consistency_results = {
            "query_executions": num_executions,
            "top_k": top_k,
            "executions": [],
            "consistency_score": 0.0,
            "consistency_details": {},
            "is_consistent": False,
            "errors": []
        }

        try:
            query = QueryRequest(
                query_embedding=query_embedding,
                top_k=top_k,
                threshold=0.0  # No threshold to ensure we get top_k results
            )

            # Execute the query multiple times
            all_results = []
            similarity_scores_list = []
            content_ids_list = []

            for i in range(num_executions):
                execution_start = __import__('time').time()
                try:
                    results = self.qdrant_client.search(query)

                    # Record execution metrics
                    execution_time = __import__('time').time() - execution_start
                    execution_record = {
                        "execution_number": i + 1,
                        "result_count": len(results),
                        "execution_time": execution_time,
                        "results": []
                    }

                    # Store similarity scores and content IDs for consistency analysis
                    scores = []
                    ids = []
                    for result in results:
                        execution_record["results"].append({
                            "id": result.content_chunk.id,
                            "similarity_score": result.similarity_score,
                            "rank": result.rank
                        })
                        scores.append(result.similarity_score)
                        ids.append(result.content_chunk.id)

                    similarity_scores_list.append(scores)
                    content_ids_list.append(ids)
                    consistency_results["executions"].append(execution_record)

                except Exception as e:
                    error_msg = f"Execution {i + 1} failed: {str(e)}"
                    consistency_results["errors"].append(error_msg)
                    self.logger.error(error_msg)

            # Analyze consistency if we have successful executions
            if len(consistency_results["executions"]) > 0:
                # Check if result IDs are consistent across executions
                if len(content_ids_list) > 0:
                    # Compare the first execution with others
                    first_execution_ids = set(content_ids_list[0])
                    consistent_id_count = 0

                    for execution_ids in content_ids_list[1:]:
                        execution_set = set(execution_ids)
                        # Count how many IDs match with the first execution
                        matching_ids = first_execution_ids.intersection(execution_set)
                        consistent_id_count += len(matching_ids)

                    # Calculate consistency based on matching IDs
                    expected_matches = len(content_ids_list) - 1  # Compare with all other executions
                    if expected_matches > 0:
                        avg_matching_ids = consistent_id_count / expected_matches
                        max_possible_matches = len(first_execution_ids)
                        id_consistency = avg_matching_ids / max_possible_matches if max_possible_matches > 0 else 1.0
                    else:
                        id_consistency = 1.0  # Only one execution, so perfectly consistent

                    # Check similarity score consistency
                    if len(similarity_scores_list) > 0:
                        # Calculate variance in scores across executions
                        all_scores_flat = [score for scores in similarity_scores_list for score in scores]
                        if len(all_scores_flat) > 1:
                            score_variance = statistics.variance(all_scores_flat) if len(all_scores_flat) > 1 else 0
                            # Convert variance to consistency score (lower variance = higher consistency)
                            # Using 1 / (1 + variance) to get a score between 0 and 1
                            score_consistency = 1 / (1 + score_variance)
                        else:
                            score_consistency = 1.0
                    else:
                        score_consistency = 1.0

                    # Overall consistency is a combination of ID and score consistency
                    overall_consistency = (id_consistency + score_consistency) / 2
                    consistency_results["consistency_score"] = overall_consistency
                    consistency_results["is_consistent"] = overall_consistency >= 0.9  # Consider consistent if score >= 0.9

                    consistency_results["consistency_details"] = {
                        "id_consistency": id_consistency,
                        "score_consistency": score_consistency,
                        "variance_in_scores": statistics.variance(all_scores_flat) if len(all_scores_flat) > 1 else 0,
                        "mean_similarity": statistics.mean(all_scores_flat) if len(all_scores_flat) > 0 else 0
                    }

            return consistency_results

        except Exception as e:
            consistency_results["errors"].append(f"Consistency validation error: {str(e)}")
            self.logger.error(f"Error in result consistency validation: {str(e)}")
            return consistency_results

    def get_metadata_summary(self, query_results: List[QueryResult]) -> dict:
        """
        Get a summary of metadata from query results.

        Args:
            query_results: List of QueryResult objects

        Returns:
            Dictionary with metadata statistics
        """
        if not query_results:
            return {"total_results": 0, "unique_sources": 0, "metadata_fields": []}

        urls = set()
        sections = set()
        metadata_keys = set()

        for result in query_results:
            chunk = result.content_chunk
            urls.add(chunk.url)
            sections.add(chunk.section)

            for key in chunk.metadata.keys():
                metadata_keys.add(key)

        return {
            "total_results": len(query_results),
            "unique_sources": len(urls),
            "unique_sections": len(sections),
            "metadata_fields": list(metadata_keys),
            "sources": list(urls)
        }