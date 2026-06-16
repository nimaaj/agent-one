import axios from 'axios';
import type { Conversation, ConversationSummary } from './types';

const API_BASE = 'http://localhost:8000/api';

export const api = {
  conversations: {
    list: async (): Promise<ConversationSummary[]> => {
      const response = await axios.get(`${API_BASE}/conversations`);
      return response.data;
    },

    get: async (id: string): Promise<Conversation> => {
      const response = await axios.get(`${API_BASE}/conversations/${id}`);
      return response.data;
    },

    create: async (title: string = 'New Conversation'): Promise<Conversation> => {
      const response = await axios.post(`${API_BASE}/conversations`, { title });
      return response.data;
    },

    delete: async (id: string): Promise<void> => {
      await axios.delete(`${API_BASE}/conversations/${id}`);
    },

    updateMessage: async (conversationId: string, messageId: string, content: string): Promise<void> => {
      await axios.patch(`${API_BASE}/conversations/${conversationId}/messages/${messageId}`, {
        content,
      });
    },

    deleteMessage: async (conversationId: string, messageId: string): Promise<void> => {
      await axios.delete(`${API_BASE}/conversations/${conversationId}/messages/${messageId}`);
    },
  },

  agent: {
    chat: async (conversationId: string, message: string, model?: string): Promise<any> => {
      const response = await axios.post(`${API_BASE}/agent/chat`, {
        conversation_id: conversationId,
        message,
        model,
      });
      return response.data;
    },
  },

  config: {
    get: async (): Promise<any> => {
      const response = await axios.get(`${API_BASE}/config`);
      return response.data;
    },

    update: async (updates: any): Promise<void> => {
      await axios.patch(`${API_BASE}/config`, updates);
    },
  },

  mcp: {
    testServer: async (serverIndex: number): Promise<any> => {
      const response = await axios.post(`${API_BASE}/mcp/test/${serverIndex}`);
      return response.data;
    },

    discover: async (): Promise<any> => {
      const response = await axios.get(`${API_BASE}/mcp/discover`);
      return response.data;
    },
  },
};
