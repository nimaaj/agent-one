import { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api';

const AVAILABLE_MODELS = [
  { value: 'claude-sonnet-4-20250514', label: 'Claude Sonnet 4' },
  { value: 'claude-3-7-sonnet-20250219', label: 'Claude 3.7 Sonnet' },
  { value: 'claude-3-5-haiku-20241022', label: 'Claude 3.5 Haiku' },
  { value: 'gpt-4o', label: 'GPT-4o' },
  { value: 'gpt-4o-mini', label: 'GPT-4o Mini' },
  { value: 'gemini-2.0-flash-exp', label: 'Gemini 2.0 Flash' },
];

export function Settings() {
  const queryClient = useQueryClient();
  const [defaultModel, setDefaultModel] = useState('');
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(4096);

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

  useEffect(() => {
    if (config) {
      setDefaultModel(config.default_model || '');
      setTemperature(config.temperature || 0.7);
      setMaxTokens(config.max_tokens || 4096);
    }
  }, [config]);

  const handleSave = () => {
    updateMutation.mutate({
      default_model: defaultModel,
      temperature,
      max_tokens: maxTokens,
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full text-gray-400">
        Loading settings...
      </div>
    );
  }

  return (
    <div className="flex-1 bg-gray-900 p-8 overflow-y-auto">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-bold text-white mb-6">Settings</h1>

        <div className="space-y-6">
          {/* Default Model */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Default Model
            </label>
            <select
              value={defaultModel}
              onChange={(e) => setDefaultModel(e.target.value)}
              className="w-full bg-gray-800 text-gray-200 px-4 py-2 rounded border border-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-600"
            >
              {AVAILABLE_MODELS.map((model) => (
                <option key={model.value} value={model.value}>
                  {model.label}
                </option>
              ))}
            </select>
            <p className="text-xs text-gray-500 mt-1">
              The default model to use for new conversations
            </p>
          </div>

          {/* Temperature */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Temperature: {temperature}
            </label>
            <input
              type="range"
              min="0"
              max="2"
              step="0.1"
              value={temperature}
              onChange={(e) => setTemperature(parseFloat(e.target.value))}
              className="w-full"
            />
            <p className="text-xs text-gray-500 mt-1">
              Controls randomness. Lower = more focused, higher = more creative (0.0 - 2.0)
            </p>
          </div>

          {/* Max Tokens */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Max Tokens
            </label>
            <input
              type="number"
              min="256"
              max="32000"
              step="256"
              value={maxTokens}
              onChange={(e) => setMaxTokens(parseInt(e.target.value))}
              className="w-full bg-gray-800 text-gray-200 px-4 py-2 rounded border border-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-600"
            />
            <p className="text-xs text-gray-500 mt-1">
              Maximum number of tokens in the response (256 - 32000)
            </p>
          </div>

          {/* Save Button */}
          <div className="pt-4">
            <button
              onClick={handleSave}
              disabled={updateMutation.isPending}
              className="px-6 py-2 bg-gray-700 text-gray-200 rounded hover:bg-gray-600 disabled:opacity-50 transition-colors"
            >
              {updateMutation.isPending ? 'Saving...' : 'Save Settings'}
            </button>
            {updateMutation.isSuccess && (
              <span className="ml-3 text-sm text-green-400">Settings saved!</span>
            )}
            {updateMutation.isError && (
              <span className="ml-3 text-sm text-red-400">
                Error: {updateMutation.error instanceof Error ? updateMutation.error.message : 'Unknown error'}
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
