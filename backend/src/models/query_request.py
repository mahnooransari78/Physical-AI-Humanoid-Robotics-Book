from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, List, Union


class QueryRequest(BaseModel):
    """
    Represents a search request for vector similarity.

    Fields:
    - query_text: Original text query (optional if embedding provided)
    - query_embedding: Vector representation of the query
    - top_k: Number of results to return (default: 10)
    - threshold: Minimum similarity threshold (default: 0.5)
    - filters: Metadata filters to apply to results
    """
    query_text: Optional[str] = Field(None, description="Original text query (optional if embedding provided)")
    query_embedding: Optional[List[float]] = Field(None, description="Vector representation of the query")
    top_k: int = Field(10, gt=0, description="Number of results to return (default: 10)")
    threshold: float = Field(0.5, ge=0.0, le=1.0, description="Minimum similarity threshold (default: 0.5)")
    filters: Dict = Field(default_factory=dict, description="Metadata filters to apply to results")

    @field_validator('query_text', mode='before')
    def validate_query_text(cls, v):
        """Validate that query_text is a non-empty string if provided."""
        if v is not None:
            if not isinstance(v, str) or len(v.strip()) == 0:
                raise ValueError('query_text must be a non-empty string')
        return v

    @field_validator('query_embedding', mode='before')
    def validate_query_embedding(cls, v):
        """Validate that query_embedding is a non-empty list of numbers if provided."""
        if v is not None:
            if not isinstance(v, list) or len(v) == 0:
                raise ValueError('query_embedding must be a non-empty list')

            # Check that all items are floats/numbers
            for item in v:
                if not isinstance(item, (int, float)):
                    raise ValueError('All embedding values must be numeric')
        return v

    @field_validator('top_k')
    def validate_top_k(cls, v):
        """Validate that top_k is positive."""
        if not isinstance(v, int) or v <= 0:
            raise ValueError('top_k must be a positive integer')
        return v

    @field_validator('threshold')
    def validate_threshold(cls, v):
        """Validate that threshold is between 0.0 and 1.0."""
        if not 0.0 <= v <= 1.0:
            raise ValueError('threshold must be between 0.0 and 1.0')
        return v

    def model_post_init(self, __context):
        """Validate that either query_text or query_embedding is provided."""
        if self.query_text is None and self.query_embedding is None:
            raise ValueError('Either query_text or query_embedding must be provided')