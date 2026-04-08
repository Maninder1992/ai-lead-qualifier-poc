import React, { useState, useRef, useEffect } from 'react';
import { Message } from '../../types/conversation';
import { QualificationResult } from '../../types/conversation';
import { apiService } from '../../services/api';
import { ChatResponse } from '../../types/conversation';
import './ChatInterface.css';
import './MessageBubble.css';
import MessageBubble from './MessageBubble';
import TypingIndicator from './TypingIndicator';

const ChatInterface: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);
  const [isCompleted, setIsCompleted] = useState(false);
  const [qualificationResult, setQualificationResult] = useState<QualificationResult | null>(null);
  const [currentStreamingMessage, setCurrentStreamingMessage] = useState('');
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, currentStreamingMessage]);

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage: Message = {
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    setCurrentStreamingMessage('');

    try {
      let accumulatedResponse = '';
      
      await apiService.sendMessageStream(
        inputMessage,
        sessionId,
        (chunk: string) => {
          accumulatedResponse += chunk;
          setCurrentStreamingMessage(accumulatedResponse);
        },
        (response: ChatResponse) => {
          // Add the complete assistant message
          const assistantMessage: Message = {
            role: 'assistant',
            content: accumulatedResponse,
            timestamp: new Date().toISOString(),
          };
          
          setMessages(prev => [...prev, assistantMessage]);
          setCurrentStreamingMessage('');
          setIsCompleted(response.is_completed);
          
          if (response.qualification_result) {
            setQualificationResult(response.qualification_result);
          }
        },
        (error: string) => {
          console.error('Stream error:', error);
          const errorMessage: Message = {
            role: 'assistant',
            content: 'I apologize, but I encountered an error. Please try again.',
            timestamp: new Date().toISOString(),
          };
          setMessages(prev => [...prev, errorMessage]);
        }
      );
    } catch (error) {
      console.error('Send message error:', error);
      const errorMessage: Message = {
        role: 'assistant',
        content: 'I apologize, but I encountered an error. Please try again.',
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const resetConversation = () => {
    setMessages([]);
    setInputMessage('');
    setIsLoading(false);
    setIsCompleted(false);
    setQualificationResult(null);
    setCurrentStreamingMessage('');
    inputRef.current?.focus();
  };

  const getTierColor = (tier: string) => {
    switch (tier) {
      case 'tier_1':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'tier_2':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'tier_3':
        return 'bg-gray-100 text-gray-800 border-gray-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getTierLabel = (tier: string) => {
    switch (tier) {
      case 'tier_1':
        return 'Tier 1 - Instant Priority';
      case 'tier_2':
        return 'Tier 2 - Follow-up';
      case 'tier_3':
        return 'Tier 3 - Nurture';
      default:
        return 'Unknown';
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h1>ABC Energy Solutions</h1>
        <p>AI-Powered Lead Qualification</p>
        {isCompleted && (
          <button
            onClick={resetConversation}
            className="reset-button"
          >
            Start New Conversation
          </button>
        )}
      </div>

      <div className="chat-messages">
        {messages.map((message, index) => (
          <MessageBubble
            key={index}
            message={message.content}
            isUser={message.role === 'user'}
            timestamp={message.timestamp}
          />
        ))}
        
        {currentStreamingMessage && (
          <div className="message-bubble assistant">
            <div className="message-content">
              <div className="message-text">
                {currentStreamingMessage.split('\n').map((paragraph, index) => (
                  <p key={index} className="mb-2">
                    {paragraph}
                  </p>
                ))}
              </div>
              <div className="message-timestamp">
                {new Date().toLocaleTimeString([], { 
                  hour: '2-digit', 
                  minute: '2-digit' 
                })}
              </div>
            </div>
          </div>
        )}
        
        <TypingIndicator isVisible={isLoading && !currentStreamingMessage} />
        <div ref={messagesEndRef} />
      </div>

      {qualificationResult && (
        <div className="qualification-result">
          <div className={`qualification-badge ${getTierColor(qualificationResult.priority_tier)}`}>
            {getTierLabel(qualificationResult.priority_tier)}
          </div>
          <div className="qualification-details">
            <p><strong>Score:</strong> {qualificationResult.score}/100</p>
            <p><strong>Reasoning:</strong> {qualificationResult.reasoning}</p>
          </div>
        </div>
      )}

      <div className="chat-input">
        <input
          ref={inputRef}
          type="text"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder={
            isCompleted 
              ? "Start a new conversation to qualify another lead..." 
              : "Type your message here..."
          }
          disabled={isLoading || isCompleted}
          className="message-input"
        />
        <button
          onClick={handleSendMessage}
          disabled={isLoading || !inputMessage.trim() || isCompleted}
          className="send-button"
        >
          {isLoading ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
};

export default ChatInterface;
