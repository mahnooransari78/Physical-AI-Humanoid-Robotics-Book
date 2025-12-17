# Data Model: Connect Backend RAG API with Frontend

## Frontend Data Models

### ChatMessage
Represents a single message in the conversation

**Fields**:
- `id`: string - Unique identifier for the message
- `content`: string - The text content of the message
- `sender`: 'user' | 'agent' - Indicates who sent the message
- `timestamp`: Date - When the message was created
- `status`: 'sent' | 'pending' | 'error' - Current status of the message
- `sources?`: Array<{id: string, url: string, similarity_score: number}> - Optional sources for agent responses
- `confidence?`: number - Confidence score for agent responses (0-1)

**Validation**:
- `id` must be non-empty string
- `content` must be non-empty string
- `sender` must be either 'user' or 'agent'
- `timestamp` must be valid date
- `status` must be one of allowed values

### ConversationSession
Represents a single chat session with a sequence of messages

**Fields**:
- `id`: string - Unique identifier for the session
- `messages`: ChatMessage[] - Array of messages in the conversation
- `createdAt`: Date - When the session was created
- `updatedAt`: Date - When the session was last updated
- `sessionId?`: string - Optional backend session tracking ID

**Validation**:
- `id` must be non-empty string
- `messages` must be an array
- `createdAt` must be valid date
- `updatedAt` must be valid date

### ApiResponse
Represents the structured response from the backend RAG API

**Fields** (from backend API):
- `response_text`: string - The agent's generated response
- `sources`: Array<{id: string, url: string, similarity_score: number}> - List of sources used in the response
- `confidence_score`: number - Confidence level of the response (0-1)
- `usage_stats`: {input_tokens: number, output_tokens: number, total_tokens: number, processing_time_ms: number} - API usage statistics
- `quality_metrics?`: {overall_quality_score: number, content_utilization: number, query_alignment: number, response_coherence_score: number, factual_consistency_score: number} - Optional quality metrics

**Validation**:
- `response_text` must be non-empty string
- `sources` must be an array
- `confidence_score` must be between 0 and 1
- `usage_stats` must contain the required fields with appropriate types

### ApiRequest
Represents the request structure sent to the backend RAG API

**Fields**:
- `query_text`: string - The natural language query from the user
- `session_id?`: string - Identifier for maintaining conversation context
- `retrieval_params`: {top_k: number, threshold: number, filters: Record<string, any>} - Configuration for the retrieval process
- `agent_params`: {model: string, temperature: number} - Configuration for the OpenAI agent

**Validation**:
- `query_text` must be non-empty string
- `retrieval_params.top_k` must be positive number
- `retrieval_params.threshold` must be between 0 and 1
- `agent_params.temperature` must be between 0 and 2

## State Management Models

### ChatState
Represents the current state of the chat interface

**Fields**:
- `session`: ConversationSession | null - Current conversation session
- `isLoading`: boolean - Whether the system is processing a query
- `error`: string | null - Any error messages to display
- `inputValue`: string - Current value in the query input field

**Validation**:
- `isLoading` must be boolean
- `error` must be string or null
- `inputValue` must be string

## API Contract Models

### QueryRequestPayload
The payload structure for sending queries to the backend

**Structure**:
```json
{
  "query_text": "string",
  "session_id": "string | null",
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
```

### QueryResponsePayload
The response structure from the backend API

**Structure**:
```json
{
  "response_text": "string",
  "sources": [
    {
      "id": "string",
      "url": "string",
      "similarity_score": 0.85
    }
  ],
  "confidence_score": 0.92,
  "usage_stats": {
    "input_tokens": 150,
    "output_tokens": 200,
    "total_tokens": 350,
    "processing_time_ms": 2500
  },
  "quality_metrics": {
    "overall_quality_score": 0.87,
    "content_utilization": 0.75,
    "query_alignment": 0.92
  }
}
```