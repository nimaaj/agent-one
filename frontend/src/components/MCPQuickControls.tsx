import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api';

export function MCPQuickControls() {
  const [isExpanded, setIsExpanded] = useState(false);
  const queryClient = useQueryClient();

  const { data: config } = useQuery({
    queryKey: ['config'],
    queryFn: api.config.get,
  });

  const updateMutation = useMutation({
    mutationFn: (updates: any) => api.config.update(updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
    },
  });

  const toggleServer = (index: number) => {
    if (!config) return;
    const servers = [...config.mcp_servers];
    servers[index].enabled = !servers[index].enabled;
    updateMutation.mutate({ mcp_servers: servers });
  };

  const mcpServers = config?.mcp_servers || [];
  const hasServers = mcpServers.length > 0;
  const enabledCount = mcpServers.filter((s: any) => s.enabled).length;

  if (!hasServers) return null;

  return (
    <div className="border-t border-gray-700 bg-gray-800">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-4 py-2 flex items-center justify-between text-sm text-gray-300 hover:bg-gray-700 transition-colors"
      >
        <div className="flex items-center gap-2">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z" />
          </svg>
          <span>MCP Tools</span>
          <span className="text-xs px-1.5 py-0.5 bg-gray-700 rounded">
            {enabledCount}/{mcpServers.length}
          </span>
        </div>
        <svg
          className={`w-4 h-4 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isExpanded && (
        <div className="px-4 pb-3 space-y-2">
          {mcpServers.map((server: any, index: number) => (
            <div
              key={index}
              className="flex items-center justify-between p-2 bg-gray-900 rounded"
            >
              <div className="flex-1">
                <div className="text-sm text-white">{server.name}</div>
                <div className="text-xs text-gray-500">{server.command}</div>
              </div>
              <button
                onClick={() => toggleServer(index)}
                className={`px-3 py-1 text-xs rounded transition-colors ${
                  server.enabled
                    ? 'bg-green-900 text-green-200 hover:bg-green-800'
                    : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
                }`}
              >
                {server.enabled ? 'ON' : 'OFF'}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
