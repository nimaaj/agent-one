import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api';

interface SidebarProps {
  selectedId: string | null;
  onSelect: (id: string) => void;
  onNew: () => void;
}

export function Sidebar({ selectedId, onSelect, onNew }: SidebarProps) {
  const queryClient = useQueryClient();
  const { data: conversations = [], isLoading } = useQuery({
    queryKey: ['conversations'],
    queryFn: api.conversations.list,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.conversations.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations'] });
    },
  });

  const handleDelete = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (confirm('Delete this conversation?')) {
      deleteMutation.mutate(id);
      if (selectedId === id) {
        onSelect('');
      }
    }
  };

  if (isLoading) {
    return (
      <div className="w-64 bg-gray-800 border-r border-gray-700 p-4">
        <div className="text-gray-400">Loading...</div>
      </div>
    );
  }

  return (
    <div className="w-64 bg-gray-900 border-r border-gray-800 flex flex-col h-screen">
      <div className="p-4 border-b border-gray-800">
        <button
          onClick={onNew}
          className="w-full bg-gray-800 text-gray-200 px-4 py-2 rounded hover:bg-gray-700 transition-colors"
        >
          New Chat
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {conversations.map((conv) => (
          <div
            key={conv.id}
            className={`flex items-center gap-1 w-full mb-1 rounded ${
              selectedId === conv.id
                ? 'bg-gray-700'
                : 'bg-gray-800 hover:bg-gray-750'
            }`}
          >
            <button
              onClick={() => onSelect(conv.id)}
              className="flex-1 text-left p-3"
            >
              <div className="font-medium truncate text-white">{conv.title}</div>
              <div className={`text-xs mt-1 ${
                selectedId === conv.id ? 'text-gray-300' : 'text-gray-500'
              }`}>
                {conv.message_count} messages
              </div>
            </button>
            <button
              onClick={(e) => handleDelete(e, conv.id)}
              className="flex-shrink-0 w-6 h-6 flex items-center justify-center text-gray-500 hover:text-red-500 hover:bg-gray-600 rounded mr-2"
              title="Delete conversation"
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
