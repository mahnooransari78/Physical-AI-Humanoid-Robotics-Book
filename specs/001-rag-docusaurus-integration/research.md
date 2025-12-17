# Research: RAG Docusaurus Integration

## Decision: API Endpoint Integration
**Rationale**: Need to understand the existing backend API structure to properly connect the Docusaurus frontend
**Alternatives considered**: Creating new endpoints vs using existing ones
**Finding**: Backend already has FastAPI RAG endpoints that can be leveraged

## Decision: Chatbot Component Integration
**Rationale**: Need to understand the existing Chatbot component structure to integrate with backend API
**Alternatives considered**: Creating new component vs modifying existing
**Finding**: Chatbot component exists in `src/components/Chatbot.tsx` and can be modified to connect to backend

## Decision: Docusaurus Integration Approach
**Rationale**: Need to determine the best way to integrate the chatbot into the Docusaurus book
**Alternatives considered**: Sidebar widget vs page integration vs floating component
**Finding**: Existing integration points in Docusaurus pages can be used to embed the chatbot

## Technical Details Discovered

### Backend API Structure
- Existing backend has FastAPI endpoints for RAG functionality
- API follows standard REST patterns with JSON responses
- Endpoints likely available at `/api/rag` path

### Frontend Component Structure
- Chatbot component exists at `physical_robotics_Book/src/components/Chatbot.tsx`
- Component already has query submission and response display logic
- Need to update API service to connect to backend instead of mock data

### Docusaurus Integration Points
- Docusaurus allows custom components to be embedded in pages
- Homepage at `physical_robotics_Book/src/pages/index.tsx` already imports and uses Chatbot component
- Integration can be done through props or direct API calls