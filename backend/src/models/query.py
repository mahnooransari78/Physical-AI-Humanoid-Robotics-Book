"""
Query request/response models for the RAG Agent with OpenAI Agents SDK.
"""
from pydantic import BaseModel, Field
from pydantic.functional_validators import field_validator
from typing import Optional, Dict, List, Any
from datetime import datetime


class RetrievalParams(BaseModel):
    """
    Configuration for the retrieval process.
    """
    top_k: int = Field(5, ge=1, le=20, description="Number of results to retrieve (default: 5)")
    threshold: float = Field(0.5, ge=0.0, le=1.0, description="Similarity threshold for filtering (default: 0.5)")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Metadata filters to apply during retrieval")


class AgentParams(BaseModel):
    """
    Configuration for the OpenAI agent.
    """
    model: str = Field("gpt-4", description="OpenAI model to use (default: gpt-4)")
    temperature: float = Field(0.7, ge=0.0, le=2.0, description="Temperature for response generation (default: 0.7)")


class QueryRequest(BaseModel):
    """
    Represents a user's natural language query to the RAG system.
    """
    query_text: str = Field(..., min_length=1, description="The natural language query from the user")
    session_id: Optional[str] = Field(None, description="Identifier for maintaining conversation context")
    retrieval_params: RetrievalParams = Field(default_factory=RetrievalParams, description="Configuration for the retrieval process")
    agent_params: AgentParams = Field(default_factory=AgentParams, description="Configuration for the OpenAI agent")

    class Config:
        # Enable arbitrary types to support complex embedding vectors
        arbitrary_types_allowed = True

    @field_validator('query_text')
    @classmethod
    def validate_query_text(cls, v):
        """Validate that query text is not empty."""
        if not v or not isinstance(v, str) or len(v.strip()) == 0:
            raise ValueError('Query text must be a non-empty string')

        return v


class QueryResponse(BaseModel):
    """
    Response from the RAG system to a query request.
    """
    response_text: str = Field(..., min_length=1, description="The agent's generated response")
    sources: List[Dict[str, Any]] = Field(default_factory=list, description="List of sources used in the response")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence level of the response")
    usage_stats: Dict[str, Any] = Field(default_factory=dict, description="API usage statistics")
    session_id: Optional[str] = Field(None, description="Identifier for the session")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp of the response")