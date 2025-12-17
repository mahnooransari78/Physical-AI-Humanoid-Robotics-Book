"""
Configuration management for the RAG Agent with OpenAI Agents SDK.
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """
    # OpenAI Configuration
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_default_model: str = os.getenv("OPENAI_DEFAULT_MODEL", "gpt-4")
    openai_temperature: float = float(os.getenv("OPENAI_TEMPERATURE", "0.7"))
    openai_timeout: int = int(os.getenv("OPENAI_TIMEOUT", "30"))

    # Qdrant Configuration
    qdrant_host: str = os.getenv("QDRANT_HOST", "localhost")
    qdrant_port: int = int(os.getenv("QDRANT_PORT", "6333"))
    qdrant_collection_name: str = os.getenv("QDRANT_COLLECTION_NAME", "content_chunks")
    qdrant_api_key: Optional[str] = os.getenv("QDRANT_API_KEY")
    qdrant_timeout: int = int(os.getenv("QDRANT_TIMEOUT", "30"))

    # Application Configuration
    app_name: str = os.getenv("APP_NAME", "RAG Agent with OpenAI Agents SDK")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    debug: bool = os.getenv("DEBUG", "False").lower() == "true"
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # Retrieval Configuration
    default_top_k: int = int(os.getenv("DEFAULT_TOP_K", "5"))
    default_threshold: float = float(os.getenv("DEFAULT_THRESHOLD", "0.5"))
    max_top_k: int = int(os.getenv("MAX_TOP_K", "20"))

    # Rate Limiting
    query_rate_limit: int = int(os.getenv("QUERY_RATE_LIMIT", "100"))  # requests per minute
    session_rate_limit: int = int(os.getenv("SESSION_RATE_LIMIT", "1000"))  # requests per minute

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def validate_settings():
    """
    Validate that required settings are properly configured.
    """
    errors = []

    if not settings.openai_api_key:
        errors.append("OPENAI_API_KEY is required")

    if settings.default_top_k <= 0 or settings.default_top_k > settings.max_top_k:
        errors.append(f"default_top_k must be between 1 and {settings.max_top_k}")

    if settings.default_threshold < 0.0 or settings.default_threshold > 1.0:
        errors.append("default_threshold must be between 0.0 and 1.0")

    if settings.openai_temperature < 0.0 or settings.openai_temperature > 2.0:
        errors.append("openai_temperature must be between 0.0 and 2.0")

    if errors:
        raise ValueError(f"Configuration validation failed: {'; '.join(errors)}")


# Validate settings on import
validate_settings()