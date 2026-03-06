import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { GlassCard, GlassInput, GlassButton, BodyText, DisplayText } from '../components/GlassComponents';
import { ShieldAlert, Bot, Satellite, Settings, CheckCircle, XCircle, Loader2, Save } from 'lucide-react';
import { PlatformSettings, AISettings } from '../types';

export const Admin: React.FC = () => {
  const [activePanel, setActivePanel] = useState<string | null>(null);

  if (activePanel === 'tinvest') return <TInvestPanel onBack={() => setActivePanel(null)} />;
  if (activePanel === 'ai') return <AIPanel onBack={() => setActivePanel(null)} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Admin Panel" />
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <GlassCard className="p-6 cursor-pointer hover:bg-white/10 transition-colors" onClick={() => setActivePanel('tinvest')}>
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 bg-green-500/20 text-green-400 rounded-xl">
              <Satellite size={24} />
            </div>
            <h3 className="text-xl font-medium text-white">T-Invest API</h3>
          </div>
          <p className="text-white/50 text-sm">Configure T-Invest API connection and test.</p>
        </GlassCard>

        <GlassCard className="p-6 cursor-pointer hover:bg-white/10 transition-colors" onClick={() => setActivePanel('ai')}>
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 bg-orange-500/20 text-orange-400 rounded-xl">
              <Bot size={24} />
            </div>
            <h3 className="text-xl font-medium text-white">AI Agent Settings</h3>
          </div>
          <p className="text-white/50 text-sm">Configure AI models, prompts, and search integrations.</p>
        </GlassCard>

        <GlassCard className="p-6 cursor-pointer hover:bg-white/10 transition-colors">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 bg-blue-500/20 text-blue-400 rounded-xl">
              <ShieldAlert size={24} />
            </div>
            <h3 className="text-xl font-medium text-white">Users</h3>
          </div>
          <p className="text-white/50 text-sm">Manage user accounts, roles, and permissions.</p>
        </GlassCard>
      </div>
    </div>
  );
};

const TInvestPanel: React.FC<{ onBack: () => void }> = ({ onBack }) => {
  const queryClient = useQueryClient();
  const [token, setToken] = useState('');
  const [testResult, setTestResult] = useState<{ success: boolean; message: string; accounts?: any[] } | null>(null);

  const { data: settingsRes } = useQuery({
    queryKey: ['admin', 'settings'],
    queryFn: () => apiClient.get('/admin/settings').then(res => res.data),
  });

  const settings: PlatformSettings | null = settingsRes?.data || null;

  const updateMutation = useMutation({
    mutationFn: (data: any) => apiClient.put('/admin/settings', data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin', 'settings'] }),
  });

  const testMutation = useMutation({
    mutationFn: () => apiClient.post('/admin/settings/test-tinvest').then(res => res.data),
    onSuccess: (data) => setTestResult(data.data),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <GlassButton onClick={onBack} variant="ghost" className="text-sm">← Back</GlassButton>
        <PageHeader title="T-Invest API Settings" />
      </div>

      <GlassCard className="p-6 max-w-2xl space-y-6">
        <div>
          <label className="block text-sm font-medium text-white/70 mb-2">API Token</label>
          <GlassInput
            type="password"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder={settings?.tinvest_token_set ? '••••••••  (token is set)' : 'Enter T-Invest token'}
            className="w-full"
          />
        </div>

        <div className="flex items-center gap-4">
          <label className="text-sm text-white/70">Sandbox Mode</label>
          <span className={`px-3 py-1 rounded-full text-xs ${settings?.tinvest_use_sandbox ? 'bg-yellow-500/20 text-yellow-400' : 'bg-green-500/20 text-green-400'}`}>
            {settings?.tinvest_use_sandbox ? 'Sandbox' : 'Production'}
          </span>
        </div>

        <div className="flex gap-3">
          <GlassButton
            variant="primary"
            onClick={() => {
              const payload: any = {};
              if (token) payload.tinvest_token = token;
              updateMutation.mutate(payload);
            }}
            disabled={updateMutation.isPending}
          >
            <Save size={16} className="mr-2" />
            {updateMutation.isPending ? 'Saving...' : 'Save'}
          </GlassButton>

          <GlassButton
            variant="secondary"
            onClick={() => testMutation.mutate()}
            disabled={testMutation.isPending}
          >
            {testMutation.isPending ? <Loader2 size={16} className="mr-2 animate-spin" /> : null}
            Test Connection
          </GlassButton>
        </div>

        {testResult && (
          <div className={`p-4 rounded-xl border ${testResult.success ? 'bg-green-500/10 border-green-500/20' : 'bg-red-500/10 border-red-500/20'}`}>
            <div className="flex items-center gap-2 mb-2">
              {testResult.success ? <CheckCircle size={16} className="text-green-400" /> : <XCircle size={16} className="text-red-400" />}
              <span className={testResult.success ? 'text-green-400' : 'text-red-400'}>{testResult.message}</span>
            </div>
            {testResult.accounts && (
              <div className="mt-2 space-y-1">
                {testResult.accounts.map((acc: any, i: number) => (
                  <div key={i} className="text-xs text-white/50">Account: {acc.name} ({acc.type})</div>
                ))}
              </div>
            )}
          </div>
        )}
      </GlassCard>
    </div>
  );
};

const AIPanel: React.FC<{ onBack: () => void }> = ({ onBack }) => {
  const queryClient = useQueryClient();

  const { data: aiRes } = useQuery({
    queryKey: ['admin', 'settings', 'ai'],
    queryFn: () => apiClient.get('/admin/settings/ai').then(res => res.data),
  });

  const aiSettings: AISettings | null = aiRes?.data || null;

  const [form, setForm] = useState({
    ai_provider: '',
    ai_model: '',
    ai_api_key: '',
    ai_base_url: '',
    ai_system_prompt: '',
    ai_temperature: 0.7,
    ai_max_tokens: 2048,
  });

  React.useEffect(() => {
    if (aiSettings) {
      setForm({
        ai_provider: aiSettings.ai_provider,
        ai_model: aiSettings.ai_model,
        ai_api_key: '',
        ai_base_url: aiSettings.ai_base_url,
        ai_system_prompt: aiSettings.ai_system_prompt,
        ai_temperature: aiSettings.ai_temperature,
        ai_max_tokens: aiSettings.ai_max_tokens,
      });
    }
  }, [aiSettings]);

  const updateMutation = useMutation({
    mutationFn: (data: any) => apiClient.put('/admin/settings/ai', data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin', 'settings', 'ai'] }),
  });

  const [testResult, setTestResult] = useState<string | null>(null);
  const testMutation = useMutation({
    mutationFn: (message: string) => apiClient.post('/admin/settings/ai/test', { message }).then(res => res.data),
    onSuccess: (data) => setTestResult(data.data.response || data.data.message),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <GlassButton onClick={onBack} variant="ghost" className="text-sm">← Back</GlassButton>
        <PageHeader title="AI Agent Settings" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 max-w-5xl">
        <GlassCard className="p-6 space-y-4">
          <DisplayText className="text-lg">Model Configuration</DisplayText>
          <div>
            <label className="block text-sm text-white/70 mb-2">Provider</label>
            <select
              value={form.ai_provider}
              onChange={(e) => setForm(f => ({...f, ai_provider: e.target.value}))}
              className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#D4FF00]"
            >
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="custom">Custom (OpenAI-compatible)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm text-white/70 mb-2">Model</label>
            <GlassInput value={form.ai_model} onChange={(e) => setForm(f => ({...f, ai_model: e.target.value}))} placeholder="gpt-4o" className="w-full" />
          </div>
          <div>
            <label className="block text-sm text-white/70 mb-2">API Key</label>
            <GlassInput 
              type="password" 
              value={form.ai_api_key} 
              onChange={(e) => setForm(f => ({...f, ai_api_key: e.target.value}))} 
              placeholder={aiSettings?.ai_api_key_set ? '••••••••  (key is set)' : 'Enter API key'}
              className="w-full" 
            />
          </div>
          {form.ai_provider === 'custom' && (
            <div>
              <label className="block text-sm text-white/70 mb-2">Base URL</label>
              <GlassInput value={form.ai_base_url} onChange={(e) => setForm(f => ({...f, ai_base_url: e.target.value}))} placeholder="https://api.example.com/v1" className="w-full" />
            </div>
          )}
          <div>
            <label className="block text-sm text-white/70 mb-2">Temperature: {form.ai_temperature}</label>
            <input type="range" min="0" max="2" step="0.1" value={form.ai_temperature} onChange={(e) => setForm(f => ({...f, ai_temperature: parseFloat(e.target.value)}))} className="w-full accent-[#D4FF00]" />
          </div>
        </GlassCard>

        <GlassCard className="p-6 space-y-4">
          <DisplayText className="text-lg">System Prompt</DisplayText>
          <textarea
            value={form.ai_system_prompt}
            onChange={(e) => setForm(f => ({...f, ai_system_prompt: e.target.value}))}
            className="w-full h-48 bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white/80 text-sm resize-none focus:outline-none focus:border-[#D4FF00]"
            placeholder="System prompt for the AI agent..."
          />

          <div className="flex gap-3 pt-2">
            <GlassButton
              variant="primary"
              onClick={() => {
                const payload: any = { ...form };
                if (!payload.ai_api_key) delete payload.ai_api_key;
                updateMutation.mutate(payload);
              }}
              disabled={updateMutation.isPending}
            >
              <Save size={16} className="mr-2" />
              {updateMutation.isPending ? 'Saving...' : 'Save All'}
            </GlassButton>
            <GlassButton
              variant="secondary"
              onClick={() => testMutation.mutate('Привет! Тестовое сообщение.')}
              disabled={testMutation.isPending}
            >
              {testMutation.isPending ? <Loader2 size={16} className="mr-2 animate-spin" /> : <Bot size={16} className="mr-2" />}
              Test AI
            </GlassButton>
          </div>

          {testResult && (
            <div className="p-4 rounded-xl bg-white/5 border border-white/10 text-sm text-white/80 max-h-40 overflow-y-auto">
              {testResult}
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
};
