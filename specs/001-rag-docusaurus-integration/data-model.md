# Data Model: RAG Docusaurus Integration

## Entities

### User Query
- **Fields**:
  - query: string (the user's question)
  - sessionId: string (optional, for conversation context)
- **Relationships**: Sent to backend RAG API
- **Validation**: Must not be empty, max length 1000 characters

### RAG Response
- **Fields**:
  - response: string (the AI-generated answer)
  - sources: array (optional, references to source documents)
  - sessionId: string (optional, for conversation context)
- **Relationships**: Returned from backend RAG API to frontend
- **Validation**: Response must be present and non-empty

### Chat Session
- **Fields**:
  - sessionId: string (unique identifier for conversation)
  - messages: array (list of query/response pairs)
  - createdAt: timestamp (when session started)
- **Relationships**: Maintains conversation context between user queries
- **State transitions**: Created on first query, updated with each exchange

## API Data Contracts

### Request Format
```json
{
  "query": "string",
  "sessionId": "string (optional)"
}
```

### Response Format
```json
{
  "response": "string",
  "sources": ["string"],
  "sessionId": "string"
}
```

## Validation Rules from Requirements

- FR-001: User query must be a valid text string
- FR-002: Request must be properly formatted JSON
- FR-003: Response must contain the answer text
- FR-004: Response formatting must preserve readability
- FR-005: Error responses must contain appropriate feedback
- FR-006: Session context must be maintained between exchanges
- FR-007: End-to-end flow must preserve all data elements