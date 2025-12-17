from pydantic import BaseModel, Field, field_validator
from typing import Optional
from .content_chunk import ContentChunk


class QueryResult(BaseModel):
    """
    Represents the result of a similarity query operation.

    Fields:
    - content_chunk: The matched content chunk
    - similarity_score: Similarity score between 0.0 and 1.0
    - rank: Position in the ranked results list
    """
    content_chunk: ContentChunk = Field(..., description="The matched content chunk")
    similarity_score: float = Field(..., ge=0.0, le=1.0, description="Similarity score between 0.0 and 1.0")
    rank: int = Field(..., gt=0, description="Position in the ranked results list")

    @field_validator('similarity_score')
    def validate_similarity_score(cls, v):
        """Validate that similarity score is between 0.0 and 1.0."""
        if not 0.0 <= v <= 1.0:
            raise ValueError('Similarity score must be between 0.0 and 1.0')

        return v

    @field_validator('rank')
    def validate_rank(cls, v):
        """Validate that rank is a positive integer."""
        if not isinstance(v, int) or v <= 0:
            raise ValueError('Rank must be a positive integer')

        return v