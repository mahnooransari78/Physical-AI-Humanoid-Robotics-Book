"""
RAG agent service for the RAG Agent with OpenAI Agents SDK.
"""
from typing import List, Optional, Dict, Any
from backend.src.models.agent import ContentChunk, AgentResponse
from backend.src.models.query import QueryRequest
from backend.src.services.qdrant_retrieval import QdrantRetrievalService
from backend.src.services.openai_agent import OpenAIAgentService
from backend.src.config.settings import settings
import logging


class RAGAgentService:
    """
    Service for orchestrating the RAG (Retrieval Augmented Generation) flow.

    This class handles the complete RAG pipeline: receiving a query, retrieving relevant
    content from Qdrant, and generating an AI response using OpenAI based on the context.
    """

    def __init__(
        self,
        qdrant_service: Optional[QdrantRetrievalService] = None,
        openai_service: Optional[OpenAIAgentService] = None
    ):
        """
        Initialize the RAG agent service.

        Args:
            qdrant_service: Qdrant retrieval service instance (defaults to new instance)
            openai_service: OpenAI agent service instance (defaults to new instance)
        """
        self.qdrant_service = qdrant_service or QdrantRetrievalService()
        self.openai_service = openai_service or OpenAIAgentService()

        # Setup logging
        self.logger = logging.getLogger(__name__)

    async def process_query(self, query_request: QueryRequest) -> AgentResponse:
        """
        Process a RAG query request through the complete pipeline.

        Args:
            query_request: QueryRequest object containing the query and parameters

        Returns:
            AgentResponse containing the generated response and metadata

        Raises:
            ConnectionError: If either Qdrant or OpenAI service is unavailable
            ValueError: For invalid query parameters
        """
        try:
            # Log the query request for monitoring
            self.logger.info(f"Processing RAG query: {query_request.query_text[:50]}...")

            # Validate the query request
            self._validate_query_request(query_request)

            # Step 1: Generate embedding for the query (in a real implementation,
            # this would be done with an embedding model like OpenAI's embeddings API)
            # For now, we'll assume the embedding is provided or we'll use a mock embedding
            query_embedding = self._generate_query_embedding(query_request.query_text)

            # Step 2: Retrieve relevant content from Qdrant
            content_chunks = self.qdrant_service.search(
                query_embedding=query_embedding,
                top_k=query_request.retrieval_params.top_k,
                threshold=query_request.retrieval_params.threshold,
                filters=query_request.retrieval_params.filters
            )

            # Log retrieval results
            self.logger.info(f"Retrieved {len(content_chunks)} content chunks from Qdrant")

            # Calculate quality metrics for retrieved content
            retrieval_quality_metrics = self._calculate_retrieval_quality_metrics(content_chunks, query_request.query_text)

            # Step 3: Generate response using OpenAI based on retrieved context
            agent_response = await self.openai_service.process_context_and_generate_response(
                query_text=query_request.query_text,
                content_chunks=content_chunks,
                model=query_request.agent_params.model,
                temperature=query_request.agent_params.temperature
            )

            # Calculate response quality metrics
            response_quality_metrics = self._calculate_response_quality_metrics(
                agent_response, content_chunks, query_request.query_text
            )

            # Add quality metrics to the response's usage_stats
            if 'quality_metrics' not in agent_response.usage_stats:
                agent_response.usage_stats['quality_metrics'] = {}
            agent_response.usage_stats['quality_metrics'].update(response_quality_metrics)
            agent_response.usage_stats['quality_metrics'].update(retrieval_quality_metrics)

            # Log the completion of the RAG flow with quality metrics
            self.logger.info(f"RAG query completed successfully, response length: {len(agent_response.response_text)}, "
                           f"quality_score: {response_quality_metrics.get('overall_quality_score', 0.0):.2f}")

            return agent_response

        except ConnectionError as e:
            error_msg = f"Service connection error during RAG processing: {str(e)}"
            self.logger.error(error_msg)
            raise
        except ValueError as e:
            error_msg = f"Value error during RAG processing: {str(e)}"
            self.logger.error(error_msg)
            raise
        except Exception as e:
            error_msg = f"Unexpected error during RAG processing: {str(e)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg) from e

    def _calculate_retrieval_quality_metrics(self, content_chunks: List[ContentChunk], query_text: str) -> Dict[str, Any]:
        """
        Calculate quality metrics for the retrieved content.

        Args:
            content_chunks: List of retrieved content chunks
            query_text: Original query text

        Returns:
            Dictionary containing retrieval quality metrics
        """
        if not content_chunks:
            return {
                "retrieval_quality_score": 0.0,
                "avg_similarity_score": 0.0,
                "total_chunks_retrieved": 0,
                "query_relevance_score": 0.0
            }

        # Calculate average similarity score
        total_similarity = 0.0
        valid_chunks = 0
        for chunk in content_chunks:
            similarity_score = getattr(chunk, 'similarity_score', 0.0)
            if similarity_score > 0:
                total_similarity += similarity_score
                valid_chunks += 1

        avg_similarity_score = total_similarity / valid_chunks if valid_chunks > 0 else 0.0

        # Calculate retrieval quality score based on average similarity and number of chunks
        retrieval_quality_score = min(1.0, avg_similarity_score * 1.5)  # Boost score based on similarity

        # Calculate query relevance based on content coverage
        query_words = set(query_text.lower().split())
        context_text = " ".join([chunk.content.lower() for chunk in content_chunks])
        context_words = set(context_text.split())
        query_coverage = len(query_words.intersection(context_words)) / len(query_words) if query_words else 0.0

        return {
            "retrieval_quality_score": retrieval_quality_score,
            "avg_similarity_score": avg_similarity_score,
            "total_chunks_retrieved": len(content_chunks),
            "query_relevance_score": min(1.0, query_coverage * 2),  # Boost coverage score
            "similarity_variance": self._calculate_similarity_variance(content_chunks)
        }

    def _calculate_similarity_variance(self, content_chunks: List[ContentChunk]) -> float:
        """
        Calculate the variance of similarity scores in the retrieved chunks.

        Args:
            content_chunks: List of content chunks with similarity scores

        Returns:
            Variance of similarity scores
        """
        similarity_scores = [getattr(chunk, 'similarity_score', 0.0) for chunk in content_chunks]
        if len(similarity_scores) <= 1:
            return 0.0

        mean_score = sum(similarity_scores) / len(similarity_scores)
        variance = sum((score - mean_score) ** 2 for score in similarity_scores) / len(similarity_scores)
        return variance

    def _calculate_response_quality_metrics(self, agent_response: AgentResponse, content_chunks: List[ContentChunk], query_text: str) -> Dict[str, Any]:
        """
        Calculate quality metrics for the generated response.

        Args:
            agent_response: The generated agent response
            content_chunks: Content chunks used as context
            query_text: Original query text

        Returns:
            Dictionary containing response quality metrics
        """
        response_text = agent_response.response_text

        # Calculate response length metrics
        response_length = len(response_text)
        query_length = len(query_text)

        # Calculate content utilization (how much of the context was likely used)
        context_text = " ".join([chunk.content for chunk in content_chunks])
        response_words = set(response_text.lower().split())
        context_words = set(context_text.lower().split())
        content_utilization = len(response_words.intersection(context_words)) / len(response_words) if response_words else 0.0

        # Calculate query alignment (how well the response addresses the query)
        query_words = set(query_text.lower().split())
        query_alignment = len(response_words.intersection(query_words)) / len(query_words) if query_words else 0.0

        # Calculate overall quality score based on multiple factors
        # Weight the different metrics to create an overall quality score
        overall_quality_score = (
            0.4 * agent_response.confidence_score +  # 40% from agent's confidence
            0.3 * min(1.0, content_utilization * 2) +  # 30% from content utilization
            0.2 * min(1.0, query_alignment * 3) +  # 20% from query alignment
            0.1 * min(1.0, response_length / 500)  # 10% from appropriate response length
        )

        return {
            "overall_quality_score": overall_quality_score,
            "content_utilization": content_utilization,
            "query_alignment": query_alignment,
            "response_length": response_length,
            "response_coherence_score": self._estimate_response_coherence(response_text),
            "factual_consistency_score": self._estimate_factual_consistency(response_text, content_chunks)
        }

    def _estimate_response_coherence(self, response_text: str) -> float:
        """
        Estimate the coherence of the response text.

        Args:
            response_text: The response text to evaluate

        Returns:
            Estimated coherence score between 0.0 and 1.0
        """
        # Simple heuristic: check for repetitive phrases and sentence structure
        sentences = [s.strip() for s in response_text.split('.') if s.strip()]
        if len(sentences) == 0:
            return 0.0

        # Count unique words vs total words (repetition indicator)
        all_words = response_text.lower().split()
        unique_words = set(all_words)
        repetition_score = len(unique_words) / len(all_words) if all_words else 0.0

        # Basic sentence structure variety score
        sentence_lengths = [len(s.split()) for s in sentences]
        avg_length = sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0
        length_variance = sum((l - avg_length) ** 2 for l in sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0
        structure_score = min(1.0, length_variance / 10)  # Normalize variance score

        # Combine scores (simple heuristic)
        coherence_score = (repetition_score * 0.7) + (structure_score * 0.3)
        return min(1.0, coherence_score)

    def _estimate_factual_consistency(self, response_text: str, content_chunks: List[ContentChunk]) -> float:
        """
        Estimate how factually consistent the response is with the provided context.

        Args:
            response_text: The response text to evaluate
            content_chunks: Content chunks used as context

        Returns:
            Estimated factual consistency score between 0.0 and 1.0
        """
        if not content_chunks:
            return 0.0

        # Combine all context content
        context_text = " ".join([chunk.content for chunk in content_chunks]).lower()
        response_lower = response_text.lower()

        # Simple heuristic: check if response contains key phrases from context
        response_sentences = response_text.split('.')
        context_sentences = context_text.split('.')

        # Count overlapping phrases (simple n-gram approach)
        response_words = response_lower.split()
        context_words = context_text.split()

        if not response_words:
            return 0.0

        # Calculate overlap of longer phrases (3-grams)
        response_trigrams = set()
        context_trigrams = set()

        for i in range(len(response_words) - 2):
            response_trigrams.add(" ".join(response_words[i:i+3]))
        for i in range(len(context_words) - 2):
            context_trigrams.add(" ".join(context_words[i:i+3]))

        phrase_overlap = len(response_trigrams.intersection(context_trigrams))
        total_response_trigrams = len(response_trigrams)

        # Calculate consistency score based on phrase overlap
        consistency_score = phrase_overlap / total_response_trigrams if total_response_trigrams > 0 else 0.0
        return min(1.0, consistency_score * 2)  # Boost the score as this is a conservative measure

    def _validate_query_request(self, query_request: QueryRequest) -> None:
        """
        Validate the query request parameters.

        Args:
            query_request: QueryRequest object to validate

        Raises:
            ValueError: If validation fails
        """
        if not query_request.query_text or not query_request.query_text.strip():
            raise ValueError("Query text cannot be empty")

        if query_request.retrieval_params.top_k <= 0:
            raise ValueError("top_k must be greater than 0")

        if query_request.retrieval_params.top_k > settings.max_top_k:
            raise ValueError(f"top_k cannot exceed maximum value of {settings.max_top_k}")

        if query_request.retrieval_params.threshold < 0.0 or query_request.retrieval_params.threshold > 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0")

        if query_request.agent_params.temperature < 0.0 or query_request.agent_params.temperature > 2.0:
            raise ValueError("temperature must be between 0.0 and 2.0")

    def _generate_query_embedding(self, query_text: str) -> List[float]:
        """
        Generate an embedding for the query text.
        Note: In a real implementation, this would call an embedding API like OpenAI's embeddings.
        For this implementation, we'll return a mock embedding that's consistent for the same text.

        Args:
            query_text: Text to generate embedding for

        Returns:
            List of floats representing the embedding vector
        """
        # This is a placeholder implementation
        # In a real system, you would use an actual embedding model like:
        # response = openai.embeddings.create(input=query_text, model="text-embedding-ada-002")
        # return response.data[0].embedding

        # For now, create a deterministic mock embedding based on the text
        # This is only for demonstration purposes
        import hashlib
        import struct

        # Create a hash of the query text
        hash_input = query_text.lower().strip().encode('utf-8')
        hash_obj = hashlib.md5(hash_input)
        hash_hex = hash_obj.hexdigest()

        # Convert hash to a list of floats to simulate an embedding
        embedding = []
        for i in range(0, len(hash_hex), 2):
            if i + 1 < len(hash_hex):
                hex_pair = hash_hex[i:i+2]
                # Convert hex pair to a value between 0 and 1
                value = int(hex_pair, 16) / 255.0
                # Normalize to approximately standard normal distribution
                value = (value - 0.5) * 2
                embedding.append(value)

        # Pad or truncate to a fixed size (e.g., 1536 dimensions like OpenAI's text-embedding-ada-002)
        target_size = 1536
        while len(embedding) < target_size:
            embedding.append(0.0)
        if len(embedding) > target_size:
            embedding = embedding[:target_size]

        return embedding

    def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check of the RAG services.

        Returns:
            Dictionary with health status of dependent services
        """
        qdrant_healthy = self.qdrant_service.validate_connection()
        openai_healthy = self.openai_service.validate_api_connection()

        return {
            "qdrant_service": qdrant_healthy,
            "openai_service": openai_healthy,
            "overall_status": qdrant_healthy and openai_healthy
        }

    def get_service_info(self) -> Dict[str, Any]:
        """
        Get information about the RAG agent service and its dependencies.

        Returns:
            Dictionary with service information
        """
        qdrant_info = self.qdrant_service.get_collection_info()
        openai_model_info = self.openai_service.get_model_info()

        return {
            "qdrant_info": qdrant_info,
            "openai_model_info": openai_model_info,
            "default_model": settings.openai_default_model,
            "default_temperature": settings.openai_temperature,
            "default_top_k": settings.default_top_k
        }