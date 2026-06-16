import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api';
import type { Message } from '../types';
import { MCPQuickControls } from './MCPQuickControls';

interface ChatAreaProps {
  conversationId: string | null;
}

const AVAILABLE_MODELS = [
  { value: 'claude-sonnet-4-20250514', label: 'Claude Sonnet 4' },
  { value: 'claude-3-7-sonnet-20250219', label: 'Claude 3.7 Sonnet' },
  { value: 'claude-3-5-haiku-20241022', label: 'Claude 3.5 Haiku' },
  { value: 'gpt-4o', label: 'GPT-4o' },
  { value: 'gpt-4o-mini', label: 'GPT-4o Mini' },
  { value: 'gemini-2.0-flash-exp', label: 'Gemini 2.0 Flash' },
];

export function ChatArea({ conversationId }: ChatAreaProps) {
  const [input, setInput] = useState('');
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [editingMessageId, setEditingMessageId] = useState<string | null>(null);
  const [editContent, setEditContent] = useState('');
  const queryClient = useQueryClient();

  const { data: conversation, isLoading } = useQuery({
    queryKey: ['conversation', conversationId],
    queryFn: () => conversationId ? api.conversations.get(conversationId) : null,
    enabled: !!conversationId,
  });

  const chatMutation = useMutation({
    mutationFn: async (message: string) => {
      if (!conversationId) throw new Error('No conversation selected');
      return api.agent.chat(conversationId, message, selectedModel || undefined);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversation', conversationId] });
      queryClient.invalidateQueries({ queryKey: ['conversations'] });
      setInput('');
    },
  });

  const updateMutation = useMutation({
    mutationFn: async ({ messageId, content }: { messageId: string; content: string }) => {
      if (!conversationId) throw new Error('No conversation selected');
      await api.conversations.updateMessage(conversationId, messageId, content);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversation', conversationId] });
      setEditingMessageId(null);
      setEditContent('');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (messageId: string) => {
      if (!conversationId) throw new Error('No conversation selected');
      await api.conversations.deleteMessage(conversationId, messageId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversation', conversationId] });
      queryClient.invalidateQueries({ queryKey: ['conversations'] });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim() && !chatMutation.isPending) {
      chatMutation.mutate(input);
    }
  };

  const startEditing = (msg: Message) => {
    setEditingMessageId(msg.id);
    setEditContent(msg.content);
  };

  const cancelEditing = () => {
    setEditingMessageId(null);
    setEditContent('');
  };

  const saveEdit = () => {
    if (editingMessageId && editContent.trim()) {
      updateMutation.mutate({ messageId: editingMessageId, content: editContent });
    }
  };

  const handleDelete = (messageId: string) => {
    if (confirm('Delete this message?')) {
      deleteMutation.mutate(messageId);
    }
  };

  if (!conversationId) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-400 bg-gray-900">
        Select a conversation or create a new one
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-400 bg-gray-900">
        Loading...
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col h-screen bg-gray-900">
      {/* Header with model selection */}
      <div className="border-b border-gray-700 p-3 bg-gray-800 flex-shrink-0">
        <div className="flex items-center justify-between">
          <h2 className="text-white font-semibold">{conversation?.title}</h2>
          <select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            className="bg-gray-800 text-gray-200 text-sm px-3 py-1.5 rounded border border-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-600 hover:bg-gray-700 transition-colors"
          >
            <option value="">Default Model</option>
            {AVAILABLE_MODELS.map((model) => (
              <option key={model.value} value={model.value}>
                {model.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {conversation?.messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div className="max-w-3xl w-full">
              {editingMessageId === msg.id ? (
                <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
                  <textarea
                    value={editContent}
                    onChange={(e) => setEditContent(e.target.value)}
                    className="w-full bg-gray-900 text-white p-3 rounded border border-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500 min-h-[100px]"
                    autoFocus
                  />
                  <div className="flex gap-2 mt-3">
                    <button
                      onClick={saveEdit}
                      disabled={updateMutation.isPending}
                      className="px-4 py-1.5 bg-gray-700 text-gray-200 rounded text-sm hover:bg-gray-600 disabled:opacity-50 transition-colors"
                    >
                      {updateMutation.isPending ? 'Saving...' : 'Save'}
                    </button>
                    <button
                      onClick={cancelEditing}
                      disabled={updateMutation.isPending}
                      className="px-4 py-1.5 bg-gray-800 text-gray-300 rounded text-sm hover:bg-gray-700 transition-colors"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className="group">
                  <div
                    className={`rounded-lg px-4 py-3 ${
                      msg.role === 'user'
                        ? 'bg-blue-900 text-white ml-auto'
                        : msg.metadata?.error
                        ? 'bg-red-900 text-red-100'
                        : 'bg-gray-800 text-gray-100 border border-gray-700'
                    }`}
                    style={msg.role === 'user' ? { maxWidth: '80%' } : { maxWidth: '100%' }}
                  >
                    <div className="whitespace-pre-wrap break-words">{msg.content}</div>
                    {msg.metadata?.edited && (
                      <div className="text-xs opacity-60 mt-1 italic">(edited)</div>
                    )}
                  </div>
                  {/* Model and timestamp info for assistant messages */}
                  {msg.role === 'assistant' && (
                    <div className="text-xs text-gray-500 mt-1">
                      {msg.metadata?.model && <span>{msg.metadata.model}</span>}
                      {msg.metadata?.model && msg.timestamp && <span> • </span>}
                      {msg.timestamp && (
                        <span>{new Date(msg.timestamp).toLocaleString()}</span>
                      )}
                    </div>
                  )}
                  {/* Action buttons - visible on hover */}
                  <div className={`flex gap-2 mt-1 opacity-0 group-hover:opacity-100 transition-opacity ${
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  }`}>
                    <button
                      onClick={() => startEditing(msg)}
                      className="text-gray-500 hover:text-blue-400 text-xs px-2 py-1 rounded hover:bg-gray-800 transition-colors flex items-center gap-1"
                      title="Edit message"
                    >
                      <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                      </svg>
                      <span>Edit</span>
                    </button>
                    <button
                      onClick={() => handleDelete(msg.id)}
                      className="text-gray-500 hover:text-red-400 text-xs px-2 py-1 rounded hover:bg-gray-800 transition-colors flex items-center gap-1"
                      title="Delete message"
                    >
                      <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                      </svg>
                      <span>Delete</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {chatMutation.isPending && (
          <div className="flex justify-start">
            <div className="bg-gray-800 text-gray-100 rounded-lg px-4 py-3 border border-gray-700">
              <div className="flex items-center gap-2">
                <div className="animate-pulse">●</div>
                <span>Thinking...</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* MCP Quick Controls */}
      <MCPQuickControls />

      {/* Input */}
      <div className="p-4 bg-gray-800 flex-shrink-0">
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type a message..."
            className="flex-1 px-4 py-3 bg-gray-900 text-white border border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 placeholder-gray-500"
            disabled={chatMutation.isPending}
          />
          <button
            type="submit"
            disabled={!input.trim() || chatMutation.isPending}
            className="px-6 py-3 bg-gray-700 text-gray-200 rounded-lg hover:bg-gray-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-medium"
          >
            Send
          </button>
        </form>

        {chatMutation.isError && (
          <div className="mt-2 text-red-400 text-sm bg-red-900/20 px-3 py-2 rounded border border-red-800">
            Error: {chatMutation.error instanceof Error ? chatMutation.error.message : 'Unknown error'}
          </div>
        )}
      </div>
    </div>
  );
}
