import React, { useState, useRef, useEffect } from 'react';
import clsx from 'clsx';
import styles from './Chatbot.module.css';
import { apiService } from '../utils/apiService';

// Define TypeScript interfaces
interface Message {
  id: string;
  content: string;
  role: 'user' | 'assistant';
  timestamp: Date;
  sources?: any[]; // Optional sources field for assistant messages
}

interface ChatbotProps {
  endpoint?: string; // Backend API endpoint, defaults to /api/rag if not provided
}

const Chatbot: React.FC<ChatbotProps> = ({ endpoint }) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      content: 'Hello! I\'m your RAG assistant. How can I help you with robotics today?',
      role: 'assistant',
      timestamp: new Date(),
    }
  ]);
  const [inputValue, setInputValue] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<null | HTMLDivElement>(null);

  // Initialize API service with endpoint if provided
  useEffect(() => {
    if (endpoint) {
      apiService.setBaseUrl(endpoint);
    }
  }, [endpoint]);

  // Scroll to bottom of messages when messages change
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    // Add user message to the chat
    const userMessage: Message = {
      id: Date.now().toString(),
      content: inputValue,
      role: 'user',
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);
    setError(null);

    try {
      // Call the backend RAG API using the service, maintaining session context
      const data = await apiService.queryRAG({
        query: inputValue,
        sessionId: apiService.getSessionId() || undefined // Use existing session if available
      });

      // Add assistant response to the chat
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: data.response || 'I couldn\'t process that request.',
        sources: data.sources, // Store sources separately for proper display
        role: 'assistant',
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (err) {
      console.error('Error calling RAG API:', err);
      const errorMessageText = err instanceof Error ? `Failed to get response from the RAG API: ${err.message}` : 'Failed to get response from the RAG API. Please try again.';
      setError(errorMessageText);

      // Add error message to the chat
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: `Sorry, I encountered an error processing your request: ${err instanceof Error ? err.message : 'Unknown error'}. Please make sure the backend server is running on http://localhost:8000.`,
        role: 'assistant',
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  // Function to format response content with proper paragraph breaks and source references
  const formatResponseContent = (content: string, sources?: any[]) => {
    // Split content into paragraphs for better readability
    const paragraphs = content.split(/\n\s*\n/).filter(p => p.trim() !== '');

    const formattedContent = paragraphs.map((paragraph, index) => (
      <p key={index} className={styles.responseParagraph}>
        {paragraph.split('\n').map((line, lineIndex) => (
          <React.Fragment key={lineIndex}>
            {line}
            {lineIndex < paragraph.split('\n').length - 1 && <br />}
          </React.Fragment>
        ))}
      </p>
    ));

    // If sources exist, add them below the response
    if (sources && sources.length > 0) {
      const uniqueSources = Array.from(new Set(sources.filter((source): source is string => typeof source === 'string')));

      return (
        <div className={styles.responseContainer}>
          {formattedContent}
          <details className={styles.sourcesSection} role="complementary" aria-label="Sources">
            <summary className={styles.sourcesSummary}>Sources</summary>
            <ul className={styles.sourcesList}>
              {uniqueSources.map((source, idx) => (
                <li key={idx} className={styles.sourceItem}>
                  <span className={styles.sourceText}>{source}</span>
                </li>
              ))}
            </ul>
          </details>
        </div>
      );
    }

    return <div className={styles.responseContainer}>{formattedContent}</div>;
  };

  return (
    <div className={clsx(styles.chatbotContainer, 'container')}>
      <div className={styles.chatbot} role="main" aria-label="RAG Chatbot Interface">
        <div className={styles.chatHeader}>
          <h3>Robotics RAG Assistant</h3>
        </div>

        <div className={styles.chatMessages} aria-live="polite" aria-atomic="true">
          {messages.map((message) => (
            <div
              key={message.id}
              className={clsx(
                styles.message,
                message.role === 'user' ? styles.userMessage : styles.assistantMessage
              )}
              role="listitem"
              aria-label={`${message.role} message`}
            >
              <div className={styles.messageContent} tabIndex={0}>
                {message.role === 'assistant' && message.content.includes('I couldn\'t process that request')
                  ? message.content
                  : formatResponseContent(message.content, message.sources)
                }
              </div>
              <div className={styles.messageTimestamp} aria-label={`Sent at ${message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`}>
                {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </div>
            </div>
          ))}
          {isLoading && (
            <div
              className={clsx(styles.message, styles.assistantMessage)}
              role="status"
              aria-label="Assistant is typing"
            >
              <div className={styles.messageContent}>
                <div className={styles.typingIndicator} role="img" aria-label="Typing indicator">
                  <div className={styles.typingDot}></div>
                  <div className={styles.typingDot}></div>
                  <div className={styles.typingDot}></div>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {error && (
          <div className={styles.error} role="alert" aria-live="assertive">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className={styles.chatInputForm} role="form">
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Ask about robotics..."
            className={styles.chatInput}
            disabled={isLoading}
            aria-label="Enter your question"
            autoComplete="off"
          />
          <button
            type="submit"
            className={styles.chatButton}
            disabled={isLoading || !inputValue.trim()}
            aria-label={isLoading ? "Sending message" : "Send message"}
          >
            {isLoading ? 'Sending...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
};

export default Chatbot;