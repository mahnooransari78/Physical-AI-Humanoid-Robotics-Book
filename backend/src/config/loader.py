import os
from typing import Optional
from pydantic import BaseModel, Field, validator
from dotenv import load_dotenv


# Load environment variables from .env file
load_dotenv()


class QdrantConfig(BaseModel):
    """
    Configuration parameters for connecting to Qdrant service.
    """
    host: str = Field(default="localhost", description="Qdrant server host")
    port: int = Field(default=6333, ge=1, le=65535, description="Qdrant server port")
    collection_name: str = Field(default="content_chunks", min_length=1, description="Name of the vector collection")
    api_key: Optional[str] = Field(default=None, description="Authentication key (optional)")
    timeout: int = Field(default=30, ge=1, description="Request timeout in seconds")

    @validator('host')
    def validate_host(cls, v):
        """Validate that host is provided."""
        if not v or not isinstance(v, str) or len(v.strip()) == 0:
            raise ValueError('Host must be a non-empty string')

        return v

    @validator('port')
    def validate_port(cls, v):
        """Validate that port is between 1 and 65535."""
        if not isinstance(v, int) or v < 1 or v > 65535:
            raise ValueError('Port must be between 1 and 65535')

        return v

    @validator('collection_name')
    def validate_collection_name(cls, v):
        """Validate that collection name is provided."""
        if not v or not isinstance(v, str) or len(v.strip()) == 0:
            raise ValueError('Collection name must be a non-empty string')

        return v

    @validator('timeout')
    def validate_timeout(cls, v):
        """Validate that timeout is positive."""
        if not isinstance(v, int) or v <= 0:
            raise ValueError('Timeout must be a positive integer')

        return v

    @classmethod
    def from_env(cls) -> 'QdrantConfig':
        """Create configuration from environment variables."""
        return cls(
            host=os.getenv("QDRANT_HOST", "localhost"),
            port=int(os.getenv("QDRANT_PORT", "6333")),
            collection_name=os.getenv("QDRANT_COLLECTION_NAME", "content_chunks"),
            api_key=os.getenv("QDRANT_API_KEY"),
            timeout=int(os.getenv("QDRANT_TIMEOUT", "30"))
        )


def load_config() -> QdrantConfig:
    """
    Load Qdrant configuration with validation.

    Returns:
        Validated QdrantConfig object
    """
    config = QdrantConfig.from_env()

    # Additional validation can be performed here if needed
    try:
        config.validate_host(config.host)
        config.validate_port(config.port)
        config.validate_collection_name(config.collection_name)
        config.validate_timeout(config.timeout)
    except ValueError as e:
        raise ValueError(f"Configuration validation error: {str(e)}")

    return config


def validate_environment() -> bool:
    """
    Validate that required environment variables are set.

    Returns:
        True if environment is properly configured, False otherwise
    """
    try:
        load_config()
        return True
    except ValueError:
        return False