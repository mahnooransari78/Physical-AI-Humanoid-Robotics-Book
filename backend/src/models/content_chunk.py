from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
from pydantic.config import ConfigDict


class ContentChunk(BaseModel):
    """
    Represents a segment of embedded content with associated metadata.

    Fields:
    - id: Unique identifier for the chunk
    - content: The actual text content of the chunk
    - embedding: Vector representation of the content
    - url: Source URL where the content originated
    - section: Section or chapter identifier from source
    - chunk_id: Sequential identifier for the chunk within the document
    - metadata: Additional metadata fields
    """
    id: str = Field(..., description="Unique identifier for the chunk")
    content: str = Field(..., min_length=1, description="The actual text content of the chunk")
    embedding: List[float] = Field(..., min_length=1, description="Vector representation of the content")
    url: str = Field(..., description="Source URL where the content originated")
    section: str = Field(..., description="Section or chapter identifier from source")
    chunk_id: str = Field(..., description="Sequential identifier for the chunk within the document")
    metadata: Dict = Field(default_factory=dict, description="Additional metadata fields")

    model_config = ConfigDict(
        # Enable arbitrary types to support complex embedding vectors
        arbitrary_types_allowed=True
    )

    @field_validator('url')
    def validate_url(cls, v):
        """Validate that URL has proper format."""
        if not v or not isinstance(v, str):
            raise ValueError('URL must be a non-empty string')

        # Basic URL validation - should start with http:// or https://
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')

        return v

    @field_validator('embedding', mode='before')
    def validate_embedding(cls, v):
        """Validate that embedding is a list of floats."""
        if not v or not isinstance(v, list):
            raise ValueError('Embedding must be a non-empty list')

        # Check that all items are floats/numbers
        for item in v:
            if not isinstance(item, (int, float)):
                raise ValueError('All embedding values must be numeric')

        return v

    @field_validator('content')
    def validate_content(cls, v):
        """Validate that content is not empty."""
        if not v or not isinstance(v, str) or len(v.strip()) == 0:
            raise ValueError('Content must be a non-empty string')

        return v