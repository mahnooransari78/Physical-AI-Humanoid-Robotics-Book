# Quickstart: Connect Backend RAG API with Frontend

## Prerequisites

- Node.js 18+ installed
- Backend RAG API service running (FastAPI server)
- Access to OpenAI API key
- Access to Qdrant vector database

## Setup Backend (if not already running)

1. Ensure the backend RAG API is running:
   ```bash
   cd backend
   pip install -r requirements.txt
   python -m src.main
   ```

2. Verify the API is accessible at `http://localhost:8000`

## Frontend Setup

1. Create the frontend project structure:
   ```bash
   mkdir frontend
   cd frontend
   npm init -y
   ```

2. Install required dependencies:
   ```bash
   npm install react react-dom typescript @types/react @types/react-dom axios
   npm install --save-dev vite @vitejs/plugin-react
   ```

3. Create the basic project structure:
   ```bash
   mkdir -p src/{components,services,types,hooks}
   ```

## Environment Configuration

Create a `.env` file in the frontend directory:
```env
VITE_API_BASE_URL=http://localhost:8000
```

## Core Files Implementation

### 1. Types Definition
Create `src/types/index.ts`:
```typescript
export interface ChatMessage {
  id: string;
  content: string;
  sender: 'user' | 'agent';
  timestamp: Date;
  status: 'sent' | 'pending' | 'error';
  sources?: Array<{
    id: string;
    url: string;
    similarity_score: number;
  }>;
  confidence?: number;
}

export interface ConversationSession {
  id: string;
  messages: ChatMessage[];
  createdAt: Date;
  updatedAt: Date;
  sessionId?: string;
}

export interface ApiResponse {
  response_text: string;
  sources: Array<{
    id: string;
    url: string;
    similarity_score: number;
  }>;
  confidence_score: number;
  usage_stats: {
    input_tokens: number;
    output_tokens: number;
    total_tokens: number;
    processing_time_ms: number;
  };
  quality_metrics?: {
    overall_quality_score: number;
    content_utilization: number;
    query_alignment: number;
    response_coherence_score: number;
    factual_consistency_score: number;
  };
}

export interface ApiRequest {
  query_text: string;
  session_id?: string;
  retrieval_params: {
    top_k: number;
    threshold: number;
    filters: Record<string, any>;
  };
  agent_params: {
    model: string;
    temperature: number;
  };
}
```

### 2. API Service
Create `src/services/apiService.ts`:
```typescript
import axios from 'axios';
import { ApiResponse, ApiRequest } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 second timeout
  headers: {
    'Content-Type': 'application/json',
  },
});

export const submitQuery = async (request: ApiRequest): Promise<ApiResponse> => {
  try {
    const response = await api.post('/api/v1/rag/query', request);
    return response.data;
  } catch (error) {
    if (axios.isAxiosError(error)) {
      // Handle specific error responses
      if (error.response) {
        // Server responded with error status
        throw new Error(`API Error: ${error.response.status} - ${error.response.data.detail || 'Unknown error'}`);
      } else if (error.request) {
        // Request made but no response received
        throw new Error('Network Error: Unable to reach the server');
      } else {
        // Something else happened
        throw new Error(`Request Error: ${error.message}`);
      }
    }
    throw error;
  }
};

export const checkHealth = async (): Promise<any> => {
  try {
    const response = await api.get('/api/v1/rag/health');
    return response.data;
  } catch (error) {
    throw new Error('Health check failed');
  }
};
```

### 3. Custom Hook for Chat Session
Create `src/hooks/useChatSession.ts`:
```typescript
import { useState, useCallback } from 'react';
import { ChatMessage, ConversationSession, ApiResponse, ApiRequest } from '../types';
import { submitQuery } from '../services/apiService';

export const useChatSession = () => {
  const [session, setSession] = useState<ConversationSession | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const initializeSession = useCallback(() => {
    const newSession: ConversationSession = {
      id: `session-${Date.now()}`,
      messages: [],
      createdAt: new Date(),
      updatedAt: new Date(),
    };
    setSession(newSession);
    setError(null);
  }, []);

  const addMessage = useCallback((message: ChatMessage) => {
    setSession(prev => {
      if (!prev) return prev;
      return {
        ...prev,
        messages: [...prev.messages, message],
        updatedAt: new Date(),
      };
    });
  }, []);

  const sendMessage = useCallback(async (query: string) => {
    if (!session) {
      initializeSession();
    }

    setIsLoading(true);
    setError(null);

    try {
      // Add user message to UI immediately
      const userMessage: ChatMessage = {
        id: `msg-${Date.now()}`,
        content: query,
        sender: 'user' as const,
        timestamp: new Date(),
        status: 'sent',
      };

      addMessage(userMessage);

      // Prepare API request
      const apiRequest: ApiRequest = {
        query_text: query,
        session_id: session?.id,
        retrieval_params: {
          top_k: 3,
          threshold: 0.5,
          filters: {},
        },
        agent_params: {
          model: 'gpt-4',
          temperature: 0.7,
        },
      };

      // Call the API
      const response: ApiResponse = await submitQuery(apiRequest);

      // Create agent response message
      const agentMessage: ChatMessage = {
        id: `msg-${Date.now() + 1}`,
        content: response.response_text,
        sender: 'agent' as const,
        timestamp: new Date(),
        status: 'sent',
        sources: response.sources,
        confidence: response.confidence_score,
      };

      addMessage(agentMessage);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');

      // Add error message to UI
      const errorMessage: ChatMessage = {
        id: `msg-${Date.now() + 1}`,
        content: 'Sorry, I encountered an error processing your request.',
        sender: 'agent' as const,
        timestamp: new Date(),
        status: 'error',
      };

      addMessage(errorMessage);
    } finally {
      setIsLoading(false);
    }
  }, [session, addMessage, initializeSession]);

  const clearSession = useCallback(() => {
    setSession(null);
    setError(null);
  }, []);

  return {
    session,
    isLoading,
    error,
    initializeSession,
    sendMessage,
    clearSession,
  };
};
```

### 4. Main App Component
Create `src/App.tsx`:
```tsx
import React from 'react';
import { ChatInterface } from './components/ChatInterface';

function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
          <h1 className="text-3xl font-bold text-gray-900">RAG Chat Interface</h1>
        </div>
      </header>
      <main className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
        <ChatInterface />
      </main>
    </div>
  );
}

export default App;
```

### 5. Chat Interface Component
Create `src/components/ChatInterface.tsx`:
```tsx
import React, { useState } from 'react';
import { useChatSession } from '../hooks/useChatSession';
import { MessageDisplay } from './MessageDisplay';
import { QueryInput } from './QueryInput';
import { LoadingIndicator } from './LoadingIndicator';

export const ChatInterface: React.FC = () => {
  const { session, isLoading, error, sendMessage, clearSession } = useChatSession();
  const [inputValue, setInputValue] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (inputValue.trim() && !isLoading) {
      sendMessage(inputValue);
      setInputValue('');
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-200px)] max-w-4xl mx-auto">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-semibold">Conversation</h2>
        {session && (
          <button
            onClick={clearSession}
            className="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-md hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500"
          >
            Clear Chat
          </button>
        )}
      </div>

      <div className="flex-1 overflow-y-auto mb-4 space-y-4 bg-white p-4 rounded-lg shadow">
        {error && (
          <div className="bg-red-50 border-l-4 border-red-500 p-4 mb-4">
            <p className="text-red-700">{error}</p>
          </div>
        )}

        {session?.messages.map((message) => (
          <MessageDisplay key={message.id} message={message} />
        ))}

        {isLoading && <LoadingIndicator />}
      </div>

      <form onSubmit={handleSubmit} className="mt-auto">
        <QueryInput
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onSubmit={handleSubmit}
          disabled={isLoading}
        />
      </form>
    </div>
  );
};
```

### 6. Message Display Component
Create `src/components/MessageDisplay.tsx`:
```tsx
import React from 'react';
import { ChatMessage } from '../types';

interface MessageDisplayProps {
  message: ChatMessage;
}

export const MessageDisplay: React.FC<MessageDisplayProps> = ({ message }) => {
  const isUser = message.sender === 'user';

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[80%] rounded-lg px-4 py-2 ${
          isUser
            ? 'bg-blue-500 text-white'
            : 'bg-gray-200 text-gray-800'
        }`}
      >
        <div className="whitespace-pre-wrap">{message.content}</div>

        {message.sources && message.sources.length > 0 && (
          <div className="mt-2 pt-2 border-t border-gray-300 text-xs opacity-75">
            <p className="font-semibold">Sources:</p>
            <ul className="list-disc list-inside">
              {message.sources.slice(0, 3).map((source, index) => (
                <li key={index}>
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="underline hover:text-blue-300"
                  >
                    {source.url}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        )}

        {message.confidence !== undefined && (
          <div className="mt-1 text-xs opacity-75">
            Confidence: {(message.confidence * 100).toFixed(1)}%
          </div>
        )}
      </div>
    </div>
  );
};
```

### 7. Query Input Component
Create `src/components/QueryInput.tsx`:
```tsx
import React from 'react';

interface QueryInputProps {
  value: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  onSubmit: (e: React.FormEvent) => void;
  disabled: boolean;
}

export const QueryInput: React.FC<QueryInputProps> = ({
  value,
  onChange,
  onSubmit,
  disabled
}) => {
  return (
    <div className="flex shadow rounded-md">
      <input
        type="text"
        value={value}
        onChange={onChange}
        disabled={disabled}
        placeholder="Ask a question about robotics..."
        className="flex-1 border border-gray-300 rounded-l-md px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            onSubmit(e);
          }
        }}
      />
      <button
        type="submit"
        disabled={disabled || !value.trim()}
        className="px-4 py-2 bg-blue-500 text-white rounded-r-md hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        Send
      </button>
    </div>
  );
};
```

### 8. Loading Indicator Component
Create `src/components/LoadingIndicator.tsx`:
```tsx
import React from 'react';

export const LoadingIndicator: React.FC = () => {
  return (
    <div className="flex justify-start">
      <div className="bg-gray-200 text-gray-800 rounded-lg px-4 py-2">
        <div className="flex space-x-2">
          <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"></div>
          <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
          <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
        </div>
      </div>
    </div>
  );
};
```

## Running the Application

1. Create a `vite.config.ts` file:
```ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    open: true,
  },
});
```

2. Add scripts to `package.json`:
```json
{
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  }
}
```

3. Start the frontend development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000` and will connect to the backend RAG API at `http://localhost:8000`.

## Testing the Integration

1. Make sure the backend RAG API is running
2. Start the frontend with `npm run dev`
3. Open the application in a browser
4. Type a query in the chat interface
5. Verify that:
   - The query is sent to the backend API
   - The response is received and displayed
   - Loading indicators show during processing
   - Error handling works when API is unavailable