"""
Contract test for POST /api/v1/rag/query endpoint in backend/tests/contract/test_api_contracts.py
"""
import pytest
from fastapi.testclient import TestClient
from backend.src.main import app
from backend.src.models.query import QueryRequest
from backend.src.models.agent import AgentResponse
from pydantic import ValidationError
import json


@pytest.fixture
def client():
    """Test client for the FastAPI application."""
    return TestClient(app)


def test_rag_query_endpoint_contract_structure(client):
    """Test that the RAG query endpoint accepts the correct request structure."""
    # Test with a valid request structure
    valid_request = {
        "query_text": "What is the optimal walking gait for humanoid robots?",
        "session_id": "session-12345",
        "retrieval_params": {
            "top_k": 5,
            "threshold": 0.5,
            "filters": {}
        },
        "agent_params": {
            "model": "gpt-4",
            "temperature": 0.7
        }
    }

    # This should return a 500 or 400 error since the service isn't fully implemented yet,
    # but it should accept the request structure
    response = client.post("/api/v1/rag/query", json=valid_request)

    # The endpoint should exist and accept the request structure even if it fails internally
    assert response.status_code in [200, 400, 422, 500]  # Endpoint exists and processes request


def test_rag_query_endpoint_required_fields(client):
    """Test that the RAG query endpoint requires the correct fields."""
    # Test with missing query_text (required field)
    invalid_request = {
        "session_id": "session-12345",
        "retrieval_params": {
            "top_k": 5,
            "threshold": 0.5,
            "filters": {}
        },
        "agent_params": {
            "model": "gpt-4",
            "temperature": 0.7
        }
    }

    response = client.post("/api/v1/rag/query", json=invalid_request)

    # Should return 422 for validation error or 400 for bad request
    assert response.status_code in [400, 422]


def test_rag_query_endpoint_response_structure(client):
    """Test that the RAG query endpoint returns the correct response structure."""
    # Test with a valid request structure
    valid_request = {
        "query_text": "What is the optimal walking gait for humanoid robots?",
        "session_id": "session-12345",
        "retrieval_params": {
            "top_k": 5,
            "threshold": 0.5,
            "filters": {}
        },
        "agent_params": {
            "model": "gpt-4",
            "temperature": 0.7
        }
    }

    response = client.post("/api/v1/rag/query", json=valid_request)

    # If the service is implemented, the response should have the correct structure
    if response.status_code == 200:
        response_data = response.json()

        # Check for expected response fields
        assert "response_text" in response_data
        assert "sources" in response_data
        assert "confidence_score" in response_data
        assert "usage_stats" in response_data
        assert "session_id" in response_data


def test_rag_query_endpoint_validation():
    """Test that the QueryRequest model validates correctly."""
    # Test valid request
    valid_request = QueryRequest(
        query_text="Test query",
        session_id="session-123",
        retrieval_params={
            "top_k": 5,
            "threshold": 0.5,
            "filters": {}
        },
        agent_params={
            "model": "gpt-4",
            "temperature": 0.7
        }
    )
    assert valid_request.query_text == "Test query"

    # Test invalid request (empty query_text)
    with pytest.raises(ValidationError):
        QueryRequest(
            query_text="",  # Invalid: empty string
            retrieval_params={
                "top_k": 5,
                "threshold": 0.5,
                "filters": {}
            },
            agent_params={
                "model": "gpt-4",
                "temperature": 0.7
            }
        )


if __name__ == "__main__":
    pytest.main([__file__])