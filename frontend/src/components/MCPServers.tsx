import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api';

interface MCPServer {
  name: string;
  command: string;
  args: string[];
  enabled: boolean;
}

export function MCPServers() {
  const queryClient = useQueryClient();
  const [editingServer, setEditingServer] = useState<MCPServer | null>(null);
  const [newServer, setNewServer] = useState<MCPServer>({
    name: '',
    command: '',
    args: [],
    enabled: true,
  });
  const [testResults, setTestResults] = useState<{ [key: number]: any }>({});
  const [discoveredServers, setDiscoveredServers] = useState<any[]>([]);
  const [showDiscovered, setShowDiscovered] = useState(false);

  const { data: config, isLoading } = useQuery({
    queryKey: ['config'],
    queryFn: api.config.get,
  });

  const updateMutation = useMutation({
    mutationFn: (updates: any) => api.config.update(updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
    },
  });

  const testMutation = useMutation({
    mutationFn: (serverIndex: number) => api.mcp.testServer(serverIndex),
    onSuccess: (data, serverIndex) => {
      setTestResults((prev) => ({ ...prev, [serverIndex]: data }));
    },
    onError: (error, serverIndex) => {
      setTestResults((prev) => ({
        ...prev,
        [serverIndex]: {
          status: 'error',
          message: error instanceof Error ? error.message : 'Connection failed',
        },
      }));
    },
  });

  const toggleServer = (index: number) => {
    if (!config) return;
    const servers = [...config.mcp_servers];
    servers[index].enabled = !servers[index].enabled;
    updateMutation.mutate({ mcp_servers: servers });
  };

  const deleteServer = (index: number) => {
    if (!config) return;
    if (confirm('Delete this MCP server?')) {
      const servers = config.mcp_servers.filter((_: any, i: number) => i !== index);
      updateMutation.mutate({ mcp_servers: servers });
    }
  };

  const addServer = () => {
    if (!config || !newServer.name || !newServer.command) return;
    const servers = [...config.mcp_servers, newServer];
    updateMutation.mutate({ mcp_servers: servers });
    setNewServer({ name: '', command: '', args: [], enabled: true });
  };

  const discoverServers = async () => {
    try {
      const result = await api.mcp.discover();
      setDiscoveredServers(result.servers || []);
      setShowDiscovered(true);
    } catch (error) {
      console.error('Failed to discover servers:', error);
    }
  };

  const addDiscoveredServer = (server: any) => {
    if (!config) return;
    const servers = [...config.mcp_servers, {
      name: server.name,
      command: server.command,
      args: server.args,
      enabled: false,
    }];
    updateMutation.mutate({ mcp_servers: servers });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full text-gray-400">
        Loading MCP servers...
      </div>
    );
  }

  return (
    <div className="flex-1 bg-gray-900 p-8 overflow-y-auto">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-2">
          <h1 className="text-2xl font-bold text-white">MCP Servers</h1>
          <button
            onClick={discoverServers}
            className="px-4 py-2 bg-blue-900 text-blue-200 rounded hover:bg-blue-800 transition-colors text-sm flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            Discover Servers
          </button>
        </div>
        <p className="text-gray-400 mb-6">
          Model Context Protocol servers provide tools and context to your LLM conversations.
          Only Claude models support MCP tools.
        </p>

        {/* Discovered Servers */}
        {showDiscovered && discoveredServers.length > 0 && (
          <div className="mb-8 bg-blue-900/20 border border-blue-800 rounded-lg p-4">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-lg font-semibold text-blue-200">Discovered Servers</h2>
              <button
                onClick={() => setShowDiscovered(false)}
                className="text-gray-400 hover:text-white"
              >
                ×
              </button>
            </div>
            <div className="space-y-2">
              {discoveredServers.map((server, index) => (
                <div key={index} className="flex items-center justify-between bg-gray-800 p-3 rounded">
                  <div className="flex-1">
                    <div className="text-sm text-white font-medium">{server.name}</div>
                    <div className="text-xs text-gray-400">{server.command} {server.args.join(' ')}</div>
                  </div>
                  <button
                    onClick={() => addDiscoveredServer(server)}
                    className="px-3 py-1 bg-green-900 text-green-200 rounded text-xs hover:bg-green-800"
                  >
                    Add
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Existing Servers */}
        <div className="space-y-4 mb-8">
          {config?.mcp_servers?.map((server: MCPServer, index: number) => (
            <div
              key={index}
              className="bg-gray-800 border border-gray-700 rounded-lg p-4"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="text-lg font-medium text-white">{server.name}</h3>
                    <span
                      className={`px-2 py-0.5 text-xs rounded ${
                        server.enabled
                          ? 'bg-green-900 text-green-200'
                          : 'bg-gray-700 text-gray-400'
                      }`}
                    >
                      {server.enabled ? 'Enabled' : 'Disabled'}
                    </span>
                  </div>
                  <div className="text-sm text-gray-400 space-y-1">
                    <div>
                      <span className="text-gray-500">Command:</span> {server.command}
                    </div>
                    {server.args.length > 0 && (
                      <div>
                        <span className="text-gray-500">Args:</span> {server.args.join(' ')}
                      </div>
                    )}
                  </div>
                  {/* Test Results */}
                  {testResults[index] && (
                    <div className={`mt-2 text-xs px-2 py-1 rounded ${
                      testResults[index].status === 'connected'
                        ? 'bg-green-900/30 text-green-300'
                        : 'bg-red-900/30 text-red-300'
                    }`}>
                      {testResults[index].status === 'connected'
                        ? `✓ Connected (${testResults[index].tool_count} tools)`
                        : `✗ ${testResults[index].message}`}
                    </div>
                  )}
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => testMutation.mutate(index)}
                    disabled={testMutation.isPending}
                    className="px-3 py-1.5 bg-blue-900 text-blue-200 rounded text-sm hover:bg-blue-800 disabled:opacity-50 transition-colors"
                  >
                    {testMutation.isPending ? 'Testing...' : 'Test'}
                  </button>
                  <button
                    onClick={() => toggleServer(index)}
                    className="px-3 py-1.5 bg-gray-700 text-gray-200 rounded text-sm hover:bg-gray-600 transition-colors"
                  >
                    {server.enabled ? 'Disable' : 'Enable'}
                  </button>
                  <button
                    onClick={() => deleteServer(index)}
                    className="px-3 py-1.5 bg-red-900 text-red-200 rounded text-sm hover:bg-red-800 transition-colors"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}

          {(!config?.mcp_servers || config.mcp_servers.length === 0) && (
            <div className="text-center py-12 text-gray-500">
              No MCP servers configured. Add one below to get started.
            </div>
          )}
        </div>

        {/* Add New Server */}
        <div className="bg-gray-800 border border-gray-700 rounded-lg p-6">
          <h2 className="text-xl font-semibold text-white mb-4">Add New MCP Server</h2>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Server Name
              </label>
              <input
                type="text"
                value={newServer.name}
                onChange={(e) => setNewServer({ ...newServer, name: e.target.value })}
                placeholder="e.g., filesystem, github, brave-search"
                className="w-full bg-gray-900 text-white px-4 py-2 rounded border border-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-600"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Command
              </label>
              <input
                type="text"
                value={newServer.command}
                onChange={(e) => setNewServer({ ...newServer, command: e.target.value })}
                placeholder="e.g., npx, node, python"
                className="w-full bg-gray-900 text-white px-4 py-2 rounded border border-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-600"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Arguments (one per line)
              </label>
              <textarea
                value={newServer.args.join('\n')}
                onChange={(e) =>
                  setNewServer({
                    ...newServer,
                    args: e.target.value.split('\n').filter((a) => a.trim()),
                  })
                }
                placeholder="-y&#10;@modelcontextprotocol/server-filesystem&#10;/tmp"
                rows={4}
                className="w-full bg-gray-900 text-white px-4 py-2 rounded border border-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-600"
              />
              <p className="text-xs text-gray-500 mt-1">
                Example for filesystem MCP: -y, @modelcontextprotocol/server-filesystem, /tmp
              </p>
            </div>

            <button
              onClick={addServer}
              disabled={!newServer.name || !newServer.command || updateMutation.isPending}
              className="px-6 py-2 bg-gray-700 text-gray-200 rounded hover:bg-gray-600 disabled:opacity-50 transition-colors"
            >
              {updateMutation.isPending ? 'Adding...' : 'Add Server'}
            </button>

            {updateMutation.isError && (
              <div className="text-sm text-red-400">
                Error: {updateMutation.error instanceof Error ? updateMutation.error.message : 'Unknown error'}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
