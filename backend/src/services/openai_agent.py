"""
OpenAI agent service for the RAG Agent with OpenAI Agents SDK.
"""
from typing import List, Optional, Dict, Any
import openai
from openai import OpenAI
from backend.src.models.agent import ContentChunk, AgentResponse
from backend.src.config.settings import settings
import logging
import time
from pydantic import BaseModel


class OpenAIAgentService:
    """
    Service for interacting with OpenAI API to generate responses based on retrieved context.

    This class handles the OpenAI API interaction, prompt construction, response generation,
    and error handling for the RAG agent.
    """

    def __init__(self, api_key: Optional[str] = None, default_model: str = None,
                 default_temperature: float = None, timeout: int = None):
        """
        Initialize the OpenAI agent service.

        Args:
            api_key: OpenAI API key (defaults to settings)
            default_model: Default model to use (defaults to settings.default_model)
            default_temperature: Default temperature for generation (defaults to settings.temperature)
            timeout: Request timeout in seconds (defaults to settings.timeout)
        """
        self.api_key = api_key or settings.openai_api_key
        self.default_model = default_model or settings.openai_default_model
        self.default_temperature = default_temperature or settings.openai_temperature
        self.timeout = timeout or settings.openai_timeout

        # Initialize the OpenAI client
        self._client = OpenAI(api_key=self.api_key)

        # Setup logging
        self.logger = logging.getLogger(__name__)

    async def process_context_and_generate_response(
        self,
        query_text: str,
        content_chunks: List[ContentChunk],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AgentResponse:
        """
        Process the retrieved context and generate a response using OpenAI API.

        Args:
            query_text: Original query from the user
            content_chunks: Retrieved content chunks to use as context
            model: Model to use for generation (defaults to default_model)
            temperature: Temperature for generation (defaults to default_temperature)
            max_tokens: Maximum tokens for the response (defaults to 1000)

        Returns:
            AgentResponse containing the generated response, sources, and usage stats

        Raises:
            ValueError: For invalid input parameters
            openai.APIError: For OpenAI API errors
        """
        model = model or self.default_model
        temperature = temperature or self.default_temperature
        max_tokens = max_tokens or 1000  # Default max tokens

        try:
            # Log the request for monitoring
            self.logger.info(f"Processing query with {len(content_chunks)} context chunks using model {model}")

            # Validate inputs
            if not query_text or not query_text.strip():
                raise ValueError("Query text cannot be empty")

            if not content_chunks:
                self.logger.warning("No content chunks provided for context")

            # Build the context from content chunks
            context_text = self._build_context_from_chunks(content_chunks)

            # Build the system message with context
            system_message = self._build_system_message(context_text)

            # Build the user message with the query
            user_message = f"Based on the provided context, please answer the following question:\n\n{query_text}"

            # Prepare the messages for the API call
            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ]

            # Make the API call
            start_time = time.time()
            response = self._client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "text"}  # Ensure text response
            )
            end_time = time.time()

            # Extract the response
            response_text = response.choices[0].message.content

            # Build sources from content chunks
            sources = [
                {
                    "id": chunk.id,
                    "url": chunk.url,
                    "similarity_score": getattr(chunk, 'similarity_score', 0.0),
                    "section": chunk.section
                }
                for chunk in content_chunks
            ]

            # Calculate confidence score based on context relevance
            confidence_score = self._calculate_confidence_score(content_chunks, response_text)

            # Validate that the response adheres to the provided context
            context_adherence = self._validate_context_adherence(content_chunks, response_text)

            # Adjust confidence score based on context adherence
            if not context_adherence["adheres_to_context"]:
                # Reduce confidence if the response doesn't properly adhere to context
                confidence_score *= 0.5
                self.logger.warning(f"Response may not fully adhere to provided context: {context_adherence['details']}")

            # Build usage statistics
            usage_stats = {
                "input_tokens": response.usage.prompt_tokens if response.usage else 0,
                "output_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
                "processing_time_ms": round((end_time - start_time) * 1000, 2)
            }

            # Log the response for monitoring
            self.logger.info(f"Generated response with {len(response_text)} characters, "
                           f"using {usage_stats['total_tokens']} tokens in {usage_stats['processing_time_ms']}ms. "
                           f"Context adherence: {context_adherence['adherence_score']:.2f}")

            return AgentResponse(
                response_text=response_text,
                sources=sources,
                confidence_score=confidence_score,
                usage_stats=usage_stats
            )

        except openai.APIError as e:
            error_msg = f"OpenAI API error: {str(e)}"
            self.logger.error(error_msg)
            raise openai.APIError(error_msg) from e
        except ValueError as e:
            error_msg = f"Value error during response generation: {str(e)}"
            self.logger.error(error_msg)
            raise
        except Exception as e:
            error_msg = f"Unexpected error during response generation: {str(e)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg) from e

    def _build_context_from_chunks(self, content_chunks: List[ContentChunk]) -> str:
        """
        Build a context string from content chunks.

        Args:
            content_chunks: List of content chunks to convert to context

        Returns:
            Formatted context string
        """
        if not content_chunks:
            return "No context available."

        context_parts = []
        for i, chunk in enumerate(content_chunks, 1):
            chunk_text = (
                f"--- Source {i} ---\n"
                f"URL: {chunk.url}\n"
                f"Section: {chunk.section}\n"
                f"Content: {chunk.content}\n"
            )
            context_parts.append(chunk_text)

        return "\n".join(context_parts)

    def _build_system_message(self, context_text: str) -> str:
        """
        Build the system message that includes the context for the AI.

        Args:
            context_text: Formatted context from content chunks

        Returns:
            System message with context
        """
        return (
            "You are a helpful AI assistant that answers questions based ONLY on the provided context. "
            "You must strictly adhere to the following rules:\n\n"
            "1. ANSWER ONLY BASED ON THE PROVIDED CONTEXT - Do not use any external knowledge or information\n"
            "2. If the context doesn't contain enough information to answer the question, explicitly state that you don't have sufficient information\n"
            "3. Do not make up, infer, or assume information that is not in the provided context\n"
            "4. If asked about topics not covered in the context, clearly state that the information is not available in the provided context\n"
            "5. Be concise and accurate in your response\n"
            "6. Maintain a professional and helpful tone\n\n"
            "IMPORTANT: Violating these rules will result in incorrect behavior. "
            "Always verify that your response is based solely on the information below.\n\n"
            f"CONTEXT:\n{context_text}"
        )

    def _calculate_confidence_score(self, content_chunks: List[ContentChunk], response_text: str) -> float:
        """
        Calculate a confidence score based on the relevance of context to the response.

        Args:
            content_chunks: List of content chunks used as context
            response_text: Generated response text

        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not content_chunks or not response_text:
            return 0.0

        # Calculate confidence based on average similarity score of chunks
        avg_similarity = 0.0
        valid_chunks = 0

        for chunk in content_chunks:
            similarity_score = getattr(chunk, 'similarity_score', 0.0)
            if similarity_score > 0:
                avg_similarity += similarity_score
                valid_chunks += 1

        if valid_chunks > 0:
            avg_similarity /= valid_chunks
        else:
            avg_similarity = 0.5  # Default if no similarity scores available

        # Additional confidence factors could be added here
        # For now, we'll use the average similarity as the primary confidence indicator
        return min(1.0, max(0.0, avg_similarity))

    def _validate_context_adherence(self, content_chunks: List[ContentChunk], response_text: str) -> Dict[str, Any]:
        """
        Validate that the response is based on the provided context.

        Args:
            content_chunks: List of content chunks used as context
            response_text: Generated response text

        Returns:
            Dictionary with validation results and adherence score
        """
        if not content_chunks or not response_text:
            return {
                "adheres_to_context": False,
                "adherence_score": 0.0,
                "details": "No context or response provided for validation"
            }

        # Check for key terms from context appearing in the response
        context_text = " ".join([chunk.content for chunk in content_chunks])
        response_lower = response_text.lower()
        context_lower = context_text.lower()

        # Count overlapping words between context and response
        response_words = set(response_lower.split())
        context_words = set(context_lower.split())

        if not response_words:
            return {
                "adheres_to_context": False,
                "adherence_score": 0.0,
                "details": "Response contains no words"
            }

        # Calculate word overlap ratio
        overlapping_words = response_words.intersection(context_words)
        overlap_ratio = len(overlapping_words) / len(response_words) if response_words else 0.0

        # Check if response mentions "insufficient information" or similar phrases
        insufficient_info_phrases = [
            "not enough information", "insufficient information", "not mentioned in context",
            "not provided in context", "not found in context", "not available in context"
        ]

        has_insufficient_info = any(phrase.lower() in response_lower for phrase in insufficient_info_phrases)

        # Determine adherence based on overlap and whether it properly indicated insufficient info
        if has_insufficient_info:
            # If the response properly indicates insufficient information, it's adhering to context rules
            adherence_score = 1.0
            adheres_to_context = True
            details = "Response properly indicates insufficient information from context"
        else:
            # Higher overlap indicates better adherence to context
            adherence_score = min(1.0, overlap_ratio * 2)  # Boost score slightly for context usage
            adheres_to_context = adherence_score > 0.1  # Consider adhering if using at least some context
            details = f"Context-response word overlap: {overlap_ratio:.2f}"

        return {
            "adheres_to_context": adheres_to_context,
            "adherence_score": adherence_score,
            "details": details,
            "overlap_ratio": overlap_ratio,
            "has_insufficient_info_indication": has_insufficient_info
        }

    def validate_api_connection(self) -> bool:
        """
        Validate the OpenAI API connection by making a simple test call.

        Returns:
            True if API connection is successful, False otherwise
        """
        try:
            # Make a simple test call to validate the API key and connection
            response = self._client.chat.completions.create(
                model=self.default_model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5,
                temperature=0.0
            )

            # If we get a response without exception, the connection is valid
            self.logger.info("OpenAI API connection validated successfully")
            return True
        except Exception as e:
            self.logger.warning(f"OpenAI API connection validation failed: {str(e)}")
            return False

    def get_model_info(self, model: Optional[str] = None) -> Dict[str, Any]:
        """
        Get information about the specified model.

        Args:
            model: Model name to get info for (defaults to default_model)

        Returns:
            Dictionary with model information
        """
        model_name = model or self.default_model

        try:
            # Get model details from OpenAI
            model_details = self._client.models.retrieve(model_name)

            return {
                "model": model_details.id,
                "created": model_details.created,
                "owned_by": model_details.owned_by,
                "active": True
            }
        except Exception as e:
            self.logger.error(f"Error getting model info for {model_name}: {str(e)}")
            return {
                "model": model_name,
                "active": False,
                "error": str(e)
            }