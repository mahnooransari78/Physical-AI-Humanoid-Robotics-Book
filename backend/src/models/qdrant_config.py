from pydantic import BaseModel, Field, validator
from typing import Optional


class QdrantConfig(BaseModel):
    """
    Configuration parameters for connecting to Qdrant service.

    Fields:
    - host: Qdrant server host
    - port: Qdrant server port
    - collection_name: Name of the vector collection
    - api_key: Authentication key (optional)
    - timeout: Request timeout in seconds
    """
    host: str = Field(..., min_length=1, description="Qdrant server host")
    port: int = Field(..., ge=1, le=65535, description="Qdrant server port")
    collection_name: str = Field(..., min_length=1, description="Name of the vector collection")
    api_key: Optional[str] = Field(None, description="Authentication key (optional)")
    timeout: int = Field(30, ge=1, description="Request timeout in seconds")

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