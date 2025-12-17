"""
API v1 routing and middleware structure for the RAG Agent with OpenAI Agents SDK.
"""
from fastapi import APIRouter
from typing import Callable, Awaitable
from starlette.requests import Request
from starlette.responses import Response
import time
import uuid


# Create the main API router for version 1
router = APIRouter(prefix="/api/v1", tags=["v1"])


def add_request_id_middleware(app):
    """
    Add middleware to generate and track request IDs.

    Args:
        app: FastAPI application instance
    """
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        # Generate a unique request ID if not already present
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        # Add request ID to response headers
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id

        return response


def add_timing_middleware(app):
    """
    Add middleware to measure request processing time.

    Args:
        app: FastAPI application instance
    """
    @app.middleware("http")
    async def timing_middleware(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        start_time = time.time()

        response = await call_next(request)

        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = f"{process_time:.4f}s"

        return response


def setup_middleware(app):
    """
    Setup all middleware for the application.

    Args:
        app: FastAPI application instance
    """
    add_request_id_middleware(app)
    add_timing_middleware(app)


def include_api_routes(app):
    """
    Include all API routes for version 1.

    Args:
        app: FastAPI application instance
    """
    # Import routers here to avoid circular imports
    try:
        from backend.src.api.v1.rag import router as rag_router
        app.include_router(rag_router)
    except ImportError:
        # RAG router may not exist yet during initial setup
        pass


__all__ = [
    "router",
    "setup_middleware",
    "include_api_routes"
]