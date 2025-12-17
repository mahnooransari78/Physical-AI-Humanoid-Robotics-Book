"""
Main application entry point for the RAG Agent with OpenAI Agents SDK.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.settings import settings
from src.lib.error_handlers import setup_global_exception_handlers
from src.api.v1 import setup_middleware, include_api_routes
import logging

# Configure logging based on settings
logging.basicConfig(level=getattr(logging, settings.log_level.upper()))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    """
    logger.info(f"Starting {settings.app_name} version {settings.app_version}...")

    # Startup logic can go here
    # For example: initialize connections, load models, etc.
    yield

    # Shutdown logic can go here
    # For example: close connections, save state, etc.
    logger.info(f"Shutting down {settings.app_name}...")


# Create FastAPI application instance with settings
app = FastAPI(
    title=settings.app_name,
    description="API for RAG-based question answering using OpenAI Agents and Qdrant retrieval",
    version=settings.app_version,
    lifespan=lifespan,
    debug=settings.debug
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup global exception and logging middleware
setup_global_exception_handlers(app)
setup_middleware(app)

# Include API routes
include_api_routes(app)

# Basic health check endpoint
@app.get("/health")
async def health_check():
    """
    Health check endpoint to verify the service is running.
    """
    return {
        "status": "healthy",
        "service": "rag-agent-openai-sdk",
        "version": settings.app_version,
        "debug": settings.debug
    }

# Root endpoint
@app.get("/")
async def root():
    """
    Root endpoint with service information.
    """
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "description": "RAG Agent with OpenAI Agents SDK",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level=settings.log_level.lower()
    )