import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Briefcase, ChevronRight, Trash2, Search } from 'lucide-react';
import { GlassCard } from '../components/GlassCard';
import { RiskBadge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { FullPageSpinner } from '../components/ui/Spinner';
import { EmptyState } from '../components/ui/EmptyState';
import { extractApiError } from '../utils/errors';
import { portfoliosApi } from '../api/portfolios.api';
import { clientsApi } from '../api/clients.api';
import { useAuthStore } from '../store/auth.store';
import { formatDate } from '../utils/formatters';
import type { Portfolio, PortfolioCreate, RiskProfile } from '../types';

const RISK_OPTIONS: { value: RiskProfile; label: string }[] = [
  { value: 'conservative', label: 'Консервативный' },
  { value: 'moderate', label: 'Умеренный' },
  { value: 'aggressive', label: 'Агрессивный' },
];

interface PortfolioFormData {
  client_id: string;
  name: string;
  risk_profile: RiskProfile;
  currency: string;
  description: string;
}

const DEFAULT_FORM: PortfolioFormData = {
  client_id: '',
  name: '',
  risk_profile: 'moderate',
  currency: 'RUB',
  description: '',
};

export const PortfoliosPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const qc = useQueryClient();
  const { user } = useAuthStore();
  const isAdmin = user?.role === 'admin';

  const clientIdParam = searchParams.get('client_id');
  const clientId = clientIdParam ? parseInt(clientIdParam, 10) : undefined;

  const [createOpen, setCreateOpen] = useState(false);
  const [deletePortfolio, setDeletePortfolio] = useState<Portfolio | null>(null);
  const [formData, setFormData] = useState<PortfolioFormData>({ ...DEFAULT_FORM, client_id: clientIdParam ?? '' });
  const [formError, setFormError] = useState('');
  const [search, setSearch] = useState('');

  const { data: portfoliosData, isLoading } = useQuery({
    queryKey: ['portfolios', clientId],
    queryFn: () => portfoliosApi.list(clientId, 1, 100),
    staleTime: 30_000,
  });

  const { data: clientsData } = useQuery({
    queryKey: ['clients', 'all'],
    queryFn: () => clientsApi.list(1, 100),
    staleTime: 60_000,
    enabled: !clientId,
  });

  // Client name lookup
  const clientsMap = Object.fromEntries(
    (clientsData?.items ?? []).map((c) => [c.id, c.full_name]),
  );

  // Client info if filtered
  const { data: clientInfo } = useQuery({
    queryKey: ['client', clientId],
    queryFn: () => clientsApi.get(clientId!),
    enabled: !!clientId,
  });

  const createMutation = useMutation({
    mutationFn: (d: PortfolioCreate) => portfoliosApi.create(d),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['portfolios'] });
      setCreateOpen(false);
      setFormData(DEFAULT_FORM);
    },
    onError: (err: unknown) => setFormError(extractApiError(err, 'Ошибка при создании')),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => portfoliosApi.remove(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['portfolios'] });
      setDeletePortfolio(null);
    },
  });

  const filteredPortfolios = (portfoliosData?.items ?? []).filter((p) =>
    p.name.toLowerCase().includes(search.toLowerCase()),
  );

  const openCreate = () => {
    setFormData({ ...DEFAULT_FORM, client_id: clientIdParam ?? '' });
    setFormError('');
    setCreateOpen(true);
  };

  const submitCreate = () => {
    setFormError('');
    if (!formData.client_id) { setFormError('Выберите клиента'); return; }
    if (!formData.name) { setFormError('Введите название'); return; }
    createMutation.mutate({
      client_id: parseInt(formData.client_id, 10),
      name: formData.name,
      risk_profile: formData.risk_profile,
      currency: formData.currency || 'RUB',
      description: formData.description || null,
    });
  };

  if (isLoading) return <FullPageSpinner />;

  return (
    <div className="p-8 space-y-6 animate-fade-in">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-[#1A1A1A]">
            {clientInfo ? `Портфели: ${clientInfo.full_name}` : 'Портфели'}
          </h1>
          <p className="text-[#666] mt-1">
            {portfoliosData?.total ?? 0} портфелей{clientId ? ' этого клиента' : ''}
          </p>
        </div>
        <button
          onClick={openCreate}
          className="flex items-center gap-2 px-5 py-2.5 bg-[#007AFF] text-white rounded-[14px] text-sm font-semibold hover:bg-[#0066DD] transition-colors shadow-[0_4px_16px_rgba(0,122,255,0.25)]"
        >
          <Plus size={18} /> Создать портфель
        </button>
      </header>

      {/* Search */}
      <GlassCard noHover padding="p-4">
        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#999]" />
          <input
            className="glass-input w-full pl-9 pr-4 py-2.5 rounded-[12px] text-sm"
            placeholder="Поиск по названию..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </GlassCard>

      {/* Portfolio grid */}
      {filteredPortfolios.length === 0 ? (
        <GlassCard noHover>
          <EmptyState
            icon={Briefcase}
            title="Портфели не найдены"
            description="Создайте первый портфель"
            action={
              <button
                onClick={openCreate}
                className="flex items-center gap-2 px-5 py-2.5 bg-[#007AFF] text-white rounded-[14px] text-sm font-semibold hover:bg-[#0066DD] transition-colors"
              >
                <Plus size={16} /> Создать
              </button>
            }
          />
        </GlassCard>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {filteredPortfolios.map((p) => (
            <GlassCard
              key={p.id}
              onClick={() => navigate(`/portfolios/${p.id}`)}
              className="group relative"
            >
              <div className="flex items-start justify-between mb-3">
                <div className="w-10 h-10 rounded-[12px] bg-[#007AFF]/10 flex items-center justify-center">
                  <Briefcase size={20} className="text-[#007AFF]" />
                </div>
                {isAdmin && (
                  <button
                    onClick={(e) => { e.stopPropagation(); setDeletePortfolio(p); }}
                    className="p-1.5 rounded-lg opacity-0 group-hover:opacity-100 hover:bg-[#FF3B30]/10 text-[#FF3B30] transition-all"
                  >
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
              <h3 className="text-base font-semibold text-[#1A1A1A] mb-1 truncate">{p.name}</h3>
              {clientsMap[p.client_id] && (
                <p className="text-xs text-[#666] mb-2">{clientsMap[p.client_id]}</p>
              )}
              <div className="flex items-center justify-between mt-3">
                <RiskBadge profile={p.risk_profile} />
                <span className="text-xs text-[#999]">{p.currency}</span>
              </div>
              <p className="text-xs text-[#999] mt-2">Создан {formatDate(p.created_date)}</p>
              <div className="absolute bottom-5 right-5 opacity-0 group-hover:opacity-100 transition-opacity">
                <ChevronRight size={16} className="text-[#007AFF]" />
              </div>
            </GlassCard>
          ))}
        </div>
      )}

      {/* Create Modal */}
      <Modal isOpen={createOpen} onClose={() => setCreateOpen(false)} title="Новый портфель" maxWidth="max-w-md">
        <div className="space-y-4">
          {!clientId && (
            <div>
              <label className="block text-sm font-medium text-[#666] mb-1.5">Клиент *</label>
              <select
                className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm bg-white/60"
                value={formData.client_id}
                onChange={(e) => setFormData((p) => ({ ...p, client_id: e.target.value }))}
                disabled={createMutation.isPending}
              >
                <option value="">Выберите клиента</option>
                {(clientsData?.items ?? []).map((c) => (
                  <option key={c.id} value={c.id}>{c.full_name}</option>
                ))}
              </select>
            </div>
          )}
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Название *</label>
            <input
              className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm"
              value={formData.name}
              onChange={(e) => setFormData((p) => ({ ...p, name: e.target.value }))}
              placeholder="Основной портфель"
              disabled={createMutation.isPending}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-[#666] mb-1.5">Риск-профиль</label>
              <select
                className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm bg-white/60"
                value={formData.risk_profile}
                onChange={(e) => setFormData((p) => ({ ...p, risk_profile: e.target.value as RiskProfile }))}
                disabled={createMutation.isPending}
              >
                {RISK_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-[#666] mb-1.5">Валюта</label>
              <select
                className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm bg-white/60"
                value={formData.currency}
                onChange={(e) => setFormData((p) => ({ ...p, currency: e.target.value }))}
                disabled={createMutation.isPending}
              >
                <option value="RUB">RUB</option>
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Описание</label>
            <textarea
              className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm resize-none"
              rows={2}
              value={formData.description}
              onChange={(e) => setFormData((p) => ({ ...p, description: e.target.value }))}
              placeholder="Описание стратегии..."
              disabled={createMutation.isPending}
            />
          </div>
        </div>
        {formError && <p className="mt-3 text-sm text-[#FF3B30]">{formError}</p>}
        <div className="flex gap-3 justify-end mt-5">
          <button
            onClick={() => setCreateOpen(false)}
            className="px-4 py-2 rounded-xl text-sm font-medium text-[#666] bg-[#666]/10 hover:bg-[#666]/20 transition-colors"
          >
            Отмена
          </button>
          <button
            onClick={submitCreate}
            disabled={createMutation.isPending}
            className="px-5 py-2 rounded-xl text-sm font-semibold text-white bg-[#007AFF] hover:bg-[#0066DD] transition-colors disabled:opacity-60"
          >
            {createMutation.isPending ? 'Создание...' : 'Создать'}
          </button>
        </div>
      </Modal>

      {/* Delete Confirm */}
      <ConfirmDialog
        isOpen={!!deletePortfolio}
        onClose={() => setDeletePortfolio(null)}
        onConfirm={() => deletePortfolio && deleteMutation.mutate(deletePortfolio.id)}
        title="Удалить портфель"
        message={`Вы уверены, что хотите удалить портфель "${deletePortfolio?.name}"?`}
        confirmLabel="Удалить"
        danger
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
};
