import { useState } from 'react';
import { QueryClient, QueryClientProvider, useMutation, useQueryClient } from '@tanstack/react-query';
import { Sidebar } from './components/Sidebar';
import { ChatArea } from './components/ChatArea';
import { Settings } from './components/Settings';
import { MCPServers } from './components/MCPServers';
import { Tabs, TabPanel } from './components/Tabs';
import { api } from './api';

const queryClient = new QueryClient();

function AppContent() {
  const [selectedConvId, setSelectedConvId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState('chat');
  const queryClient = useQueryClient();

  const createConvMutation = useMutation({
    mutationFn: () => api.conversations.create(),
    onSuccess: (newConv) => {
      queryClient.invalidateQueries({ queryKey: ['conversations'] });
      setSelectedConvId(newConv.id);
      setActiveTab('chat'); // Switch to chat tab when creating new conversation
    },
  });

  const tabs = [
    { id: 'chat', label: 'Chat' },
    { id: 'settings', label: 'Settings' },
    { id: 'mcp', label: 'MCP Servers' },
  ];

  return (
    <div className="flex flex-col h-screen bg-gray-900">
      <Tabs activeTab={activeTab} onTabChange={setActiveTab} tabs={tabs} />

      <TabPanel activeTab={activeTab} tabId="chat">
        <div className="flex h-full">
          <Sidebar
            selectedId={selectedConvId}
            onSelect={setSelectedConvId}
            onNew={() => createConvMutation.mutate()}
          />
          <ChatArea conversationId={selectedConvId} />
        </div>
      </TabPanel>

      <TabPanel activeTab={activeTab} tabId="settings">
        <Settings />
      </TabPanel>

      <TabPanel activeTab={activeTab} tabId="mcp">
        <MCPServers />
      </TabPanel>
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AppContent />
    </QueryClientProvider>
  );
}
