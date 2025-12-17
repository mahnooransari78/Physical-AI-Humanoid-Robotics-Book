// src/utils/apiService.ts
// API service for connecting to the backend RAG API

interface RAGQueryRequest {
  query: string;
  sessionId?: string;
}

interface RAGQueryResponse {
  response: string;
  sources?: any[];
  sessionId?: string;
}

class APIService {
  private baseUrl: string;
  private defaultHeaders: HeadersInit;
  private readonly DEFAULT_TIMEOUT = 10000; // 10 seconds
  private readonly MAX_RETRIES = 3;
  private readonly RETRY_DELAY = 1000; // 1 second
  private sessionId: string | null = null; // Maintain session context between queries

  constructor() {
    // Use the environment variable or default to /api/v1/rag for proxying (matches backend API structure)
    // In Docusaurus, environment variables should be defined with proper prefix to be available in browser
    // Check multiple possible sources for the API URL
    const envApiUrl = typeof process !== 'undefined' && process.env ? process.env.RAG_API_URL : undefined;
    const windowEnvApiUrl = typeof window !== 'undefined' && (window as any).RAG_API_URL;
    const defaultApiUrl = '/api/v1/rag';

    // Use environment variable if available, otherwise use default
    this.baseUrl = envApiUrl || windowEnvApiUrl || defaultApiUrl;

    this.defaultHeaders = {
      'Content-Type': 'application/json',
    };
  }

  /**
   * Validate request parameters
   */
  private validateRequest(request: RAGQueryRequest): void {
    if (!request.query || typeof request.query !== 'string' || request.query.trim().length === 0) {
      throw new Error('Query is required and must be a non-empty string');
    }

    if (request.query.length > 1000) {
      throw new Error('Query must not exceed 1000 characters');
    }

    if (request.sessionId && typeof request.sessionId !== 'string') {
      throw new Error('Session ID must be a string if provided');
    }
  }

  /**
   * Validate response data
   */
  private validateResponse(response: any): RAGQueryResponse {
    if (!response) {
      throw new Error('Response is null or undefined');
    }

    if (typeof response !== 'object') {
      throw new Error('Response must be an object');
    }

    if (typeof response.response !== 'string') {
      throw new Error('Response must contain a "response" string field');
    }

    if (response.sources && !Array.isArray(response.sources)) {
      throw new Error('Sources field must be an array if provided');
    }

    if (response.sessionId && typeof response.sessionId !== 'string') {
      throw new Error('Session ID must be a string if provided');
    }

    return response as RAGQueryResponse;
  }

  /**
   * Create a timeout promise
   */
  private timeout(ms: number): Promise<never> {
    return new Promise((_, reject) => {
      setTimeout(() => reject(new Error(`Request timeout after ${ms}ms`)), ms);
    });
  }

  /**
   * Fetch with timeout
   */
  private async fetchWithTimeout(url: string, options: RequestInit, timeoutMs: number = this.DEFAULT_TIMEOUT): Promise<Response> {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal
      });
      clearTimeout(timeoutId);
      return response;
    } catch (error) {
      clearTimeout(timeoutId);
      if (error instanceof Error && error.name === 'AbortError') {
        throw new Error(`Request timeout after ${timeoutMs}ms`);
      }
      throw error;
    }
  }

  /**
   * Query the RAG backend API with retry logic and session context
   */
  async queryRAG(request: RAGQueryRequest): Promise<RAGQueryResponse> {
    // Validate request
    this.validateRequest(request);

    // If no sessionId is provided in the request but we have one in memory, use the stored one
    const requestWithSession: RAGQueryRequest = {
      ...request,
      sessionId: request.sessionId || this.sessionId || undefined
    };

    console.log(`[API Service] Querying RAG API with base URL: ${this.baseUrl}`, requestWithSession);

    let lastError: Error | null = null;

    for (let attempt = 1; attempt <= this.MAX_RETRIES; attempt++) {
      try {
        console.log(`[API Service] Attempt ${attempt} of ${this.MAX_RETRIES} for query: ${requestWithSession.query.substring(0, 50)}...`);
        console.log(`[API Service] Full request URL: ${this.baseUrl}`);

        const response = await this.fetchWithTimeout(this.baseUrl, {
          method: 'POST',
          headers: this.defaultHeaders,
          body: JSON.stringify(requestWithSession),
        }, this.DEFAULT_TIMEOUT);

        console.log(`[API Service] Response status: ${response.status}`);

        if (!response.ok) {
          const errorMessage = `API request failed with status ${response.status}: ${response.statusText}`;
          console.error(`[API Service] ${errorMessage}`);
          throw new Error(errorMessage);
        }

        const data: any = await response.json();

        // Validate response
        const validatedData = this.validateResponse(data);

        // Update session ID if returned from the API
        if (validatedData.sessionId) {
          this.sessionId = validatedData.sessionId;
          console.log(`[API Service] Updated session ID: ${validatedData.sessionId}`);
        }

        console.log(`[API Service] Successfully received response for query: ${requestWithSession.query.substring(0, 50)}...`);
        return validatedData;

      } catch (error) {
        lastError = error as Error;
        console.error(`[API Service] Attempt ${attempt} failed:`, error);
        console.error(`[API Service] Failed URL: ${this.baseUrl}`);

        if (attempt < this.MAX_RETRIES) {
          console.log(`[API Service] Waiting ${this.RETRY_DELAY}ms before retry...`);
          await new Promise(resolve => setTimeout(resolve, this.RETRY_DELAY));
        }
      }
    }

    // If all retries failed, throw the last error
    const finalError = lastError || new Error('Unknown error occurred during API request');
    console.error(`[API Service] All ${this.MAX_RETRIES} attempts failed. Final error:`, finalError);
    throw finalError;
  }

  /**
   * Health check for the RAG API
   */
  async healthCheck(): Promise<boolean> {
    console.log(`[API Service] Performing health check for ${this.baseUrl}/health`);

    try {
      const response = await this.fetchWithTimeout(`${this.baseUrl}/health`, {
        method: 'GET',
        headers: this.defaultHeaders,
      }, this.DEFAULT_TIMEOUT);

      const isHealthy = response.ok;
      console.log(`[API Service] Health check result: ${isHealthy ? 'healthy' : 'unhealthy'}`);
      return isHealthy;
    } catch (error) {
      console.error(`[API Service] Health check failed:`, error);
      return false;
    }
  }

  /**
   * Set a new base URL for the API
   */
  setBaseUrl(url: string): void {
    console.log(`[API Service] Changing base URL from ${this.baseUrl} to ${url}`);
    this.baseUrl = url;
  }

  /**
   * Get the current session ID
   */
  getSessionId(): string | null {
    return this.sessionId;
  }

  /**
   * Set the session ID for maintaining conversation context
   */
  setSessionId(sessionId: string): void {
    console.log(`[API Service] Setting session ID: ${sessionId}`);
    this.sessionId = sessionId;
  }

  /**
   * Reset the session ID
   */
  resetSession(): void {
    console.log(`[API Service] Resetting session ID`);
    this.sessionId = null;
  }
}

// Create a singleton instance
export const apiService = new APIService();

// Export the types for use in other components
export type { RAGQueryRequest, RAGQueryResponse };