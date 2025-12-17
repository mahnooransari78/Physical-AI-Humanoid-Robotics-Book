"""
API endpoints for RAG (Retrieval Augmented Generation) functionality.
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
import logging
import time

from src.models.query import QueryRequest
from src.models.agent import AgentResponse
from src.services.rag_agent import RAGAgentService
from src.config.settings import settings

# Create API router
router = APIRouter(prefix="/rag", tags=["rag"])

# Setup logging
logger = logging.getLogger(__name__)


def get_rag_agent_service() -> RAGAgentService:
    """
    Dependency to get the RAG agent service instance.

    Returns:
        RAGAgentService instance
    """
    return RAGAgentService()


@router.post("/query", response_model=AgentResponse)
async def rag_query(
    query_request: QueryRequest,
    rag_agent: RAGAgentService = Depends(get_rag_agent_service)
) -> AgentResponse:
    """
    Process a RAG query and return an AI-generated response based on retrieved context.

    Args:
        query_request: Query request containing the query text and parameters
        rag_agent: RAG agent service instance (injected via dependency)

    Returns:
        AgentResponse containing the generated response and metadata

    Raises:
        HTTPException: For various error conditions (400 for bad request, 503 for service unavailable)
    """
    try:
        # Log the incoming query for monitoring
        logger.info(f"Received RAG query request: {query_request.query_text[:50]}...")

        # Additional validation for query content quality
        if len(query_request.query_text.strip()) < 3:
            raise HTTPException(status_code=400, detail="Query must be at least 3 characters long")

        if len(query_request.query_text) > 1000:
            raise HTTPException(status_code=400, detail="Query must not exceed 1000 characters")

        # Check for potentially harmful content
        suspicious_patterns = ["DROP", "DELETE", "INSERT", "UPDATE", "EXEC", "EVAL", "__import__"]
        query_upper = query_request.query_text.upper()
        for pattern in suspicious_patterns:
            if pattern in query_upper:
                logger.warning(f"Suspicious pattern detected in query: {pattern}")
                raise HTTPException(status_code=400, detail="Query contains invalid content")

        # Process the query through the RAG agent service
        start_time = time.time()
        response = await rag_agent.process_query(query_request)
        end_time = time.time()

        # Log successful completion with timing
        processing_time = round((end_time - start_time) * 1000, 2)
        logger.info(f"Successfully processed RAG query in {processing_time}ms, response length: {len(response.response_text)}")

        return response

    except HTTPException:
        # Re-raise HTTP exceptions as they are already handled
        raise
    except ValueError as e:
        # Handle validation errors (400 Bad Request)
        logger.error(f"Validation error in RAG query: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid query parameters: {str(e)}")
    except ConnectionError as e:
        # Handle service connection errors (503 Service Unavailable)
        logger.error(f"Service connection error in RAG query: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Required service unavailable: {str(e)}")
    except Exception as e:
        # Handle unexpected errors (500 Internal Server Error)
        logger.error(f"Unexpected error in RAG query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/health")
async def rag_health_check(
    rag_agent: RAGAgentService = Depends(get_rag_agent_service)
) -> Dict[str, Any]:
    """
    Health check endpoint for the RAG service.

    Args:
        rag_agent: RAG agent service instance (injected via dependency)

    Returns:
        Dictionary with health status of the RAG service and its dependencies
    """
    try:
        health_status = rag_agent.health_check()
        logger.info(f"RAG health check: {health_status}")

        return {
            "status": "healthy" if health_status["overall_status"] else "unhealthy",
            "details": health_status,
            "service": "rag-agent"
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "service": "rag-agent"
        }


@router.get("/qdrant-health")
async def qdrant_health_check(
    rag_agent: RAGAgentService = Depends(get_rag_agent_service)
) -> Dict[str, Any]:
    """
    Health check endpoint specifically for the Qdrant service.

    Args:
        rag_agent: RAG agent service instance (injected via dependency)

    Returns:
        Dictionary with health status of the Qdrant service
    """
    try:
        # Access the Qdrant service through the RAG agent
        qdrant_healthy = rag_agent.qdrant_service.validate_connection()

        # Get additional Qdrant-specific information
        collection_info = rag_agent.qdrant_service.get_collection_info()

        logger.info(f"Qdrant health check: connected={qdrant_healthy}, collection_exists={collection_info.get('exists', False)}")

        return {
            "status": "healthy" if qdrant_healthy and collection_info.get("exists", False) else "unhealthy",
            "connected": qdrant_healthy,
            "collection_info": collection_info,
            "service": "qdrant"
        }
    except Exception as e:
        logger.error(f"Qdrant health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "connected": False,
            "service": "qdrant"
        }


@router.get("/info")
async def rag_service_info(
    rag_agent: RAGAgentService = Depends(get_rag_agent_service)
) -> Dict[str, Any]:
    """
    Get information about the RAG service and its configuration.

    Args:
        rag_agent: RAG agent service instance (injected via dependency)

    Returns:
        Dictionary with service information
    """
    try:
        service_info = rag_agent.get_service_info()
        logger.info("RAG service info requested")

        return {
            "service": "rag-agent",
            "version": settings.app_version,
            "info": service_info
        }
    except Exception as e:
        logger.error(f"Service info request failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get service info: {str(e)}")