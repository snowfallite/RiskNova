import React, { useState, useRef, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Users, Settings, Bot, Plus, Pencil, Trash2, Check, X, TestTube } from 'lucide-react';
import { GlassCard } from '../components/GlassCard';
import { RoleBadge, Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { FullPageSpinner, Spinner } from '../components/ui/Spinner';
import { adminApi } from '../api/admin.api';
import { aiApi } from '../api/ai.api';
import { useAuthStore } from '../store/auth.store';
import { formatDate, formatDateTime } from '../utils/formatters';
import { extractApiError } from '../utils/errors';
import type { Employee, EmployeeCreate, EmployeeUpdate, AiConfig, AiConfigUpdate, UserRole } from '../types';

type AdminTab = 'users' | 'ai' | 'settings';

// ── Users Tab ─────────────────────────────────────────────────
const UsersTab: React.FC = () => {
  const qc = useQueryClient();
  const { user: currentUser } = useAuthStore();
  const [createOpen, setCreateOpen] = useState(false);
  const [editUser, setEditUser] = useState<Employee | null>(null);
  const [deleteUser, setDeleteUser] = useState<Employee | null>(null);
  const [form, setForm] = useState<EmployeeCreate>({ login: '', full_name: '', email: null, role: 'analyst', password: '', is_active: true });
  const [editForm, setEditForm] = useState<EmployeeUpdate>({});
  const [formError, setFormError] = useState('');

  const { data: users, isLoading } = useQuery({
    queryKey: ['admin', 'users'],
    queryFn: () => adminApi.listUsers(),
    staleTime: 30_000,
  });

  const createMutation = useMutation({
    mutationFn: (d: EmployeeCreate) => adminApi.createUser(d),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['admin', 'users'] }); setCreateOpen(false); setForm({ login: '', full_name: '', email: null, role: 'analyst', password: '', is_active: true }); },
    onError: (e: unknown) => setFormError(extractApiError(e, 'Ошибка создания')),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: EmployeeUpdate }) => adminApi.updateUser(id, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['admin', 'users'] }); setEditUser(null); },
    onError: (e: unknown) => setFormError(extractApiError(e, 'Ошибка обновления')),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => adminApi.deleteUser(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['admin', 'users'] }); setDeleteUser(null); },
  });

  const openEdit = (u: Employee) => {
    setEditUser(u);
    setEditForm({ full_name: u.full_name, email: u.email, role: u.role, is_active: u.is_active });
    setFormError('');
  };

  if (isLoading) return <FullPageSpinner />;

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <button onClick={() => { setFormError(''); setCreateOpen(true); }} className="flex items-center gap-2 px-5 py-2.5 bg-[#007AFF] text-white rounded-[14px] text-sm font-semibold hover:bg-[#0066DD] transition-colors">
          <Plus size={16} /> Добавить пользователя
        </button>
      </div>

      <GlassCard noHover padding="p-0">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/30">
                {['Логин', 'ФИО', 'Email', 'Роль', 'Статус', 'Последний вход', ''].map((h) => (
                  <th key={h} className="px-5 py-4 text-left text-xs font-semibold text-[#666] uppercase tracking-wide">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(users ?? []).map((u) => (
                <tr key={u.id} className="border-b border-white/10 hover:bg-white/20 transition-colors group">
                  <td className="px-5 py-3 text-sm font-mono text-[#1A1A1A]">{u.login}</td>
                  <td className="px-5 py-3 text-sm font-medium text-[#1A1A1A]">{u.full_name}</td>
                  <td className="px-5 py-3 text-sm text-[#666]">{u.email ?? '—'}</td>
                  <td className="px-5 py-3"><RoleBadge role={u.role} /></td>
                  <td className="px-5 py-3">
                    <Badge variant={u.is_active ? 'green' : 'red'}>{u.is_active ? 'Активен' : 'Заблокирован'}</Badge>
                  </td>
                  <td className="px-5 py-3 text-sm text-[#666]">{formatDateTime(u.last_login)}</td>
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button onClick={() => openEdit(u)} className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF]"><Pencil size={14} /></button>
                      {u.id !== currentUser?.id && (
                        <button onClick={() => setDeleteUser(u)} className="p-1.5 rounded-lg hover:bg-[#FF3B30]/10 text-[#FF3B30]"><Trash2 size={14} /></button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>

      {/* Create user modal */}
      <Modal isOpen={createOpen} onClose={() => setCreateOpen(false)} title="Новый пользователь">
        <div className="space-y-4">
          {(['login', 'full_name', 'email', 'password'] as const).map((field) => (
            <div key={field}>
              <label className="block text-sm font-medium text-[#666] mb-1.5">
                {field === 'login' ? 'Логин *' : field === 'full_name' ? 'ФИО *' : field === 'email' ? 'Email' : 'Пароль *'}
              </label>
              <input
                type={field === 'password' ? 'password' : 'text'}
                className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm"
                value={(form[field] as string) ?? ''}
                onChange={(e) => setForm((p) => ({ ...p, [field]: e.target.value || (field === 'email' ? null : e.target.value) }))}
                disabled={createMutation.isPending}
              />
            </div>
          ))}
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Роль</label>
            <select className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm bg-white/60" value={form.role} onChange={(e) => setForm((p) => ({ ...p, role: e.target.value as UserRole }))} disabled={createMutation.isPending}>
              <option value="analyst">Аналитик</option>
              <option value="admin">Администратор</option>
            </select>
          </div>
        </div>
        {formError && <p className="mt-3 text-sm text-[#FF3B30]">{formError}</p>}
        <div className="flex gap-3 justify-end mt-5">
          <button onClick={() => setCreateOpen(false)} className="px-4 py-2 rounded-xl text-sm font-medium text-[#666] bg-[#666]/10">Отмена</button>
          <button onClick={() => { setFormError(''); createMutation.mutate(form); }} disabled={createMutation.isPending} className="px-5 py-2 rounded-xl text-sm font-semibold text-white bg-[#007AFF] disabled:opacity-60">
            {createMutation.isPending ? 'Создание...' : 'Создать'}
          </button>
        </div>
      </Modal>

      {/* Edit user modal */}
      <Modal isOpen={!!editUser} onClose={() => setEditUser(null)} title="Редактирование пользователя">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">ФИО</label>
            <input className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={editForm.full_name ?? ''} onChange={(e) => setEditForm((p) => ({ ...p, full_name: e.target.value }))} disabled={updateMutation.isPending} />
          </div>
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Email</label>
            <input className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={editForm.email ?? ''} onChange={(e) => setEditForm((p) => ({ ...p, email: e.target.value || null }))} disabled={updateMutation.isPending} />
          </div>
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Новый пароль</label>
            <input type="password" className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={editForm.password ?? ''} onChange={(e) => setEditForm((p) => ({ ...p, password: e.target.value || undefined }))} placeholder="Оставьте пустым, чтобы не менять" disabled={updateMutation.isPending} />
          </div>
          <div className="flex items-center gap-3">
            <select className="glass-input flex-1 px-4 py-2.5 rounded-[12px] text-sm bg-white/60" value={editForm.role ?? 'analyst'} onChange={(e) => setEditForm((p) => ({ ...p, role: e.target.value as UserRole }))} disabled={updateMutation.isPending}>
              <option value="analyst">Аналитик</option>
              <option value="admin">Администратор</option>
            </select>
            <label className="flex items-center gap-2 text-sm text-[#666] cursor-pointer">
              <input type="checkbox" checked={editForm.is_active ?? true} onChange={(e) => setEditForm((p) => ({ ...p, is_active: e.target.checked }))} className="rounded" />
              Активен
            </label>
          </div>
        </div>
        {formError && <p className="mt-3 text-sm text-[#FF3B30]">{formError}</p>}
        <div className="flex gap-3 justify-end mt-5">
          <button onClick={() => setEditUser(null)} className="px-4 py-2 rounded-xl text-sm font-medium text-[#666] bg-[#666]/10">Отмена</button>
          <button onClick={() => { if (editUser) { setFormError(''); updateMutation.mutate({ id: editUser.id, data: editForm }); } }} disabled={updateMutation.isPending} className="px-5 py-2 rounded-xl text-sm font-semibold text-white bg-[#007AFF] disabled:opacity-60">
            {updateMutation.isPending ? 'Сохранение...' : 'Сохранить'}
          </button>
        </div>
      </Modal>

      <ConfirmDialog isOpen={!!deleteUser} onClose={() => setDeleteUser(null)} onConfirm={() => deleteUser && deleteMutation.mutate(deleteUser.id)} title="Удалить пользователя" message={`Удалить "${deleteUser?.login}"?`} confirmLabel="Удалить" danger isLoading={deleteMutation.isPending} />
    </div>
  );
};

// ── AI Config Tab ─────────────────────────────────────────────
const AiConfigTab: React.FC = () => {
  const qc = useQueryClient();
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);
  const [testing, setTesting] = useState(false);
  const [saved, setSaved] = useState(false);

  const { data: config, isLoading } = useQuery({
    queryKey: ['ai', 'config'],
    queryFn: () => aiApi.getConfig(),
    staleTime: 60_000,
  });

  const [form, setForm] = useState<AiConfigUpdate>({});

  React.useEffect(() => {
    if (config) {
      setForm({
        provider: config.provider,
        model: config.model,
        api_key: '',
        api_base_url: config.api_base_url ?? '',
        system_prompt: config.system_prompt,
        temperature: config.temperature,
        max_tokens: config.max_tokens,
        is_active: config.is_active,
      });
    }
  }, [config]);

  const updateMutation = useMutation({
    mutationFn: (d: AiConfigUpdate) => aiApi.updateConfig(d),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['ai', 'config'] }); setSaved(true); setTimeout(() => setSaved(false), 2000); },
  });

  const testConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const r = await aiApi.testConfig();
      setTestResult(r);
    } catch {
      setTestResult({ success: false, message: 'Ошибка соединения' });
    } finally {
      setTesting(false);
    }
  };

  const promptRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize system prompt textarea
  useEffect(() => {
    const el = promptRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${el.scrollHeight}px`;
  }, [form.system_prompt]);

  const save = () => {
    const payload: AiConfigUpdate = { ...form };
    if (!payload.api_key) delete payload.api_key;
    if (!payload.api_base_url) delete payload.api_base_url;
    updateMutation.mutate(payload);
  };

  if (isLoading) return <FullPageSpinner />;

  return (
    <GlassCard noHover>
      <div className="space-y-5 max-w-2xl">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Провайдер</label>
            <select className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm bg-white/60" value={form.provider ?? 'openai'} onChange={(e) => setForm((p) => ({ ...p, provider: e.target.value as AiConfig['provider'] }))}>
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="ollama">Ollama</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Модель</label>
            <input className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={form.model ?? ''} onChange={(e) => setForm((p) => ({ ...p, model: e.target.value }))} placeholder="gpt-4o, claude-3-5-sonnet..." />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-[#666] mb-1.5">API ключ</label>
          <input type="password" className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={form.api_key ?? ''} onChange={(e) => setForm((p) => ({ ...p, api_key: e.target.value }))} placeholder="sk-... (оставьте пустым, чтобы не менять)" />
        </div>

        {form.provider === 'ollama' && (
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Base URL</label>
            <input className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={form.api_base_url ?? ''} onChange={(e) => setForm((p) => ({ ...p, api_base_url: e.target.value }))} placeholder="http://localhost:11434" />
          </div>
        )}

        <div>
          <label className="block text-sm font-medium text-[#666] mb-1.5">Системный промпт</label>
          <textarea
            ref={promptRef}
            className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm resize-none overflow-hidden"
            style={{ minHeight: '120px' }}
            value={form.system_prompt ?? ''}
            onChange={(e) => setForm((p) => ({ ...p, system_prompt: e.target.value }))}
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Temperature ({form.temperature?.toFixed(1)})</label>
            <input type="range" min="0" max="2" step="0.1" value={form.temperature ?? 0.7} onChange={(e) => setForm((p) => ({ ...p, temperature: parseFloat(e.target.value) }))} className="w-full" />
          </div>
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Max Tokens</label>
            <input type="number" min="100" max="32000" className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={form.max_tokens ?? 2000} onChange={(e) => setForm((p) => ({ ...p, max_tokens: parseInt(e.target.value, 10) }))} />
          </div>
        </div>

        {testResult && (
          <div className={`flex items-center gap-2 p-3 rounded-[12px] ${testResult.success ? 'bg-[#34C759]/10 text-[#34C759]' : 'bg-[#FF3B30]/10 text-[#FF3B30]'}`}>
            {testResult.success ? <Check size={16} /> : <X size={16} />}
            <span className="text-sm">{testResult.message}</span>
          </div>
        )}

        <div className="flex items-center gap-3 pt-2">
          <button onClick={save} disabled={updateMutation.isPending} className="px-6 py-2.5 bg-[#007AFF] text-white rounded-[12px] text-sm font-semibold hover:bg-[#0066DD] disabled:opacity-60 transition-colors">
            {saved ? <><Check size={14} className="inline mr-1" /> Сохранено</> : updateMutation.isPending ? 'Сохранение...' : 'Сохранить'}
          </button>
          <button onClick={testConnection} disabled={testing} className="flex items-center gap-2 px-5 py-2.5 glass-button rounded-[12px] text-sm font-medium">
            {testing ? <Spinner size="sm" /> : <TestTube size={15} />}
            Тест подключения
          </button>
        </div>
      </div>
    </GlassCard>
  );
};

// ── Settings Tab ──────────────────────────────────────────────
const SETTING_META: Record<string, { label: string; hint?: string; unit?: string; type?: 'number' | 'url' | 'text' }> = {
  cache_ttl_fundamentals:      { label: 'Кэш: фундаментальные данные',   hint: 'Как долго хранятся в кэше фундаментальные показатели (P/E, дивиденды и т.д.)',  unit: 'сек', type: 'number' },
  cache_ttl_price:             { label: 'Кэш: текущие цены',             hint: 'Срок жизни кэша рыночных котировок',                                            unit: 'сек', type: 'number' },
  cache_ttl_search:            { label: 'Кэш: поиск инструментов',       hint: 'Как долго хранятся результаты поиска инструментов',                             unit: 'сек', type: 'number' },
  cache_ttl_analytics:         { label: 'Кэш: аналитика портфеля',       hint: 'Срок жизни кэша расчётов по портфелям',                                        unit: 'сек', type: 'number' },
  max_positions_per_portfolio: { label: 'Макс. позиций в портфеле',      hint: 'Максимально допустимое количество позиций в одном портфеле',                   unit: 'шт',  type: 'number' },
  broker_api_url:              { label: 'URL брокерского API',            hint: 'Базовый URL REST-интерфейса T-Bank Invest API',                                           type: 'url'  },
};

const SettingsTab: React.FC = () => {
  const qc = useQueryClient();
  const [editKey, setEditKey] = useState<string | null>(null);
  const [editValue, setEditValue] = useState('');

  const { data: settings, isLoading } = useQuery({
    queryKey: ['admin', 'settings'],
    queryFn: () => adminApi.listSettings(),
    staleTime: 60_000,
  });

  const updateMutation = useMutation({
    mutationFn: ({ key, value }: { key: string; value: string }) => adminApi.updateSetting(key, value),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['admin', 'settings'] }); setEditKey(null); },
  });

  if (isLoading) return <FullPageSpinner />;

  return (
    <div className="space-y-3">
      <div className="px-1">
        <p className="text-xs text-[#999]">Системные настройки управляют поведением кэша, лимитами и конфигурацией внешних API. Изменения вступают в силу немедленно.</p>
      </div>
      <GlassCard noHover padding="p-0">
        <div className="overflow-hidden divide-y divide-white/20">
          {(settings ?? []).map((s) => {
            const meta = SETTING_META[s.setting_key];
            const label = meta?.label ?? s.setting_key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
            const hint = meta?.hint ?? s.description;
            const unit = meta?.unit;
            const inputType = meta?.type === 'number' ? 'number' : 'text';
            const isEditing = editKey === s.setting_key;

            return (
              <div key={s.setting_key} className="px-5 py-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-[#1A1A1A]">{label}</p>
                    {hint && <p className="text-xs text-[#888] mt-0.5 leading-relaxed">{hint}</p>}
                  </div>
                  {isEditing ? (
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <div className="relative flex items-center">
                        <input
                          type={inputType}
                          className="glass-input px-3 py-1.5 rounded-[10px] text-sm w-48"
                          value={editValue}
                          onChange={(e) => setEditValue(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') updateMutation.mutate({ key: s.setting_key, value: editValue });
                            if (e.key === 'Escape') setEditKey(null);
                          }}
                          autoFocus
                        />
                        {unit && <span className="absolute right-3 text-xs text-[#999] pointer-events-none">{unit}</span>}
                      </div>
                      <button onClick={() => updateMutation.mutate({ key: s.setting_key, value: editValue })} className="p-1.5 rounded-lg bg-[#34C759]/10 text-[#34C759] hover:bg-[#34C759]/20 transition-colors"><Check size={14} /></button>
                      <button onClick={() => setEditKey(null)} className="p-1.5 rounded-lg bg-[#666]/10 text-[#666] hover:bg-[#666]/20 transition-colors"><X size={14} /></button>
                    </div>
                  ) : (
                    <div className="flex items-center gap-3 flex-shrink-0">
                      <div className="flex items-baseline gap-1.5">
                        <span className="text-sm font-semibold text-[#007AFF] bg-[#007AFF]/8 px-3 py-1 rounded-lg">{s.setting_value}</span>
                        {unit && <span className="text-xs text-[#999]">{unit}</span>}
                      </div>
                      <button onClick={() => { setEditKey(s.setting_key); setEditValue(s.setting_value); }} className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF] transition-colors"><Pencil size={14} /></button>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
          {!settings?.length && <p className="px-5 py-10 text-sm text-[#666] text-center">Системные настройки не найдены</p>}
        </div>
      </GlassCard>
    </div>
  );
};

// ── Main Admin page ───────────────────────────────────────────
export const AdminPage: React.FC = () => {
  const { user } = useAuthStore();
  const [activeTab, setActiveTab] = useState<AdminTab>('users');

  if (user?.role !== 'admin') {
    return (
      <div className="p-8 flex items-center justify-center">
        <GlassCard noHover className="text-center max-w-sm">
          <p className="text-lg font-semibold text-[#FF3B30] mb-2">Нет доступа</p>
          <p className="text-sm text-[#666]">Эта страница доступна только администраторам.</p>
        </GlassCard>
      </div>
    );
  }

  const TABS: { key: AdminTab; label: string; icon: React.ElementType }[] = [
    { key: 'users', label: 'Пользователи', icon: Users },
    { key: 'ai', label: 'Настройки AI', icon: Bot },
    { key: 'settings', label: 'Система', icon: Settings },
  ];

  return (
    <div className="p-8 space-y-6 animate-fade-in">
      <header>
        <h1 className="text-3xl font-bold text-[#1A1A1A]">Администрирование</h1>
        <p className="text-[#666] mt-1">Управление пользователями, AI и системными настройками</p>
      </header>

      {/* Tabs */}
      <div className="flex gap-2 p-1 bg-white/40 rounded-[16px] w-fit">
        {TABS.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setActiveTab(key)}
            className={`flex items-center gap-2 px-5 py-2.5 rounded-[12px] text-sm font-medium transition-all ${
              activeTab === key
                ? 'bg-white shadow-sm text-[#007AFF]'
                : 'text-[#666] hover:text-[#1A1A1A]'
            }`}
          >
            <Icon size={16} />
            {label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      {activeTab === 'users' && <UsersTab />}
      {activeTab === 'ai' && <AiConfigTab />}
      {activeTab === 'settings' && <SettingsTab />}
    </div>
  );
};
