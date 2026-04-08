import axios from 'axios';
import { ChatResponse, Conversation, Lead } from '../types/conversation';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

class ApiService {
  private api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Chat endpoints
  async sendMessage(message: string, sessionId: string): Promise<ChatResponse> {
    const response = await this.api.post('/api/chat', {
      message,
      session_id: sessionId,
    });
    return response.data;
  }

  async sendMessageStream(
    message: string,
    sessionId: string,
    onChunk: (chunk: string) => void,
    onComplete: (response: ChatResponse) => void,
    onError: (error: string) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_BASE_URL}/api/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message,
          session_id: sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('Failed to get response reader');
      }

      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            
            if (data === '[DONE]') {
              return;
            }

            try {
              const parsed = JSON.parse(data);
              
              if (parsed.chunk) {
                onChunk(parsed.chunk);
              } else if (parsed.state) {
                onComplete({
                  message: '', // Will be accumulated from chunks
                  session_id: sessionId,
                  state: parsed.state,
                  is_completed: parsed.is_completed,
                  qualification_result: parsed.qualification_result,
                });
              } else if (parsed.error) {
                onError(parsed.error);
              }
            } catch (e) {
              console.error('Failed to parse SSE data:', data);
            }
          }
        }
      }
    } catch (error) {
      console.error('Stream error:', error);
      onError(error instanceof Error ? error.message : 'Unknown error occurred');
    }
  }

  // Conversation endpoints
  async getConversation(sessionId: string): Promise<Conversation> {
    const response = await this.api.get(`/api/conversation/${sessionId}`);
    return response.data;
  }

  // Lead endpoints
  async getLeads(skip: number = 0, limit: number = 100): Promise<Lead[]> {
    const response = await this.api.get('/api/leads', {
      params: { skip, limit },
    });
    return response.data;
  }

  // Health check
  async healthCheck(): Promise<{ status: string; version: string }> {
    const response = await this.api.get('/health');
    return response.data;
  }
}

export const apiService = new ApiService();
