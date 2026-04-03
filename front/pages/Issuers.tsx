import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Building2, Plus, Pencil, Trash2, Search, ChevronRight, BarChart3,
  X, MapPin, Layers,
} from 'lucide-react';
import { GlassCard } from '../components/GlassCard';
import { Badge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { FullPageSpinner, Spinner } from '../components/ui/Spinner';
import { EmptyState } from '../components/ui/EmptyState';
import { issuersApi, type IssuerCreate } from '../api/issuers.api';
import { extractApiError } from '../utils/errors';
import { useAuthStore } from '../store/auth.store';
import type { Issuer, IssuerDetail } from '../types';

// ── Sector badge colours ─────────────────────────────────────
const SECTOR_COLORS: Record<string, string> = {
  'Финансовый': 'blue',
  'Нефть и газ': 'yellow',
  'Технологии': 'purple',
  'Металлургия': 'gray',
  'Потребительский': 'green',
};

const SectorBadge: React.FC<{ sector: string | null }> = ({ sector }) => {
  if (!sector) return null;
  const color = SECTOR_COLORS[sector] ?? 'gray';
  const cls: Record<string, string> = {
    blue: 'bg-[#007AFF]/10 text-[#007AFF]',
    yellow: 'bg-[#FF9500]/10 text-[#FF9500]',
    purple: 'bg-[#5856D6]/10 text-[#5856D6]',
    gray: 'bg-[#666]/10 text-[#666]',
    green: 'bg-[#34C759]/10 text-[#34C759]',
  };
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${cls[color]}`}>
      {sector}
    </span>
  );
};

// ── Issuer detail modal ───────────────────────────────────────
const IssuerDetailModal: React.FC<{ issuerId: number | null; onClose: () => void }> = ({
  issuerId,
  onClose,
}) => {
  const navigate = useNavigate();
  const { data: detail, isLoading } = useQuery<IssuerDetail>({
    queryKey: ['issuers', issuerId],
    queryFn: () => issuersApi.get(issuerId!),
    enabled: issuerId != null,
    staleTime: 60_000,
  });

  return (
    <Modal isOpen={issuerId != null} onClose={onClose} title={detail?.name ?? 'Эмитент'} maxWidth="max-w-xl">
      {isLoading ? (
        <div className="flex justify-center py-8"><Spinner size="lg" /></div>
      ) : detail ? (
        <div className="space-y-5">
          {/* Meta info */}
          <div className="flex flex-wrap gap-3">
            <SectorBadge sector={detail.sector} />
            {detail.country && (
              <span className="flex items-center gap-1 text-xs text-[#666]">
                <MapPin size={12} /> {detail.country}
              </span>
            )}
            <span className="flex items-center gap-1 text-xs text-[#666]">
              <Layers size={12} /> {detail.instrument_count} инструментов
            </span>
          </div>

          {detail.description && (
            <p className="text-sm text-[#666] leading-relaxed">{detail.description}</p>
          )}

          {/* Linked instruments */}
          {detail.instruments.length > 0 ? (
            <div>
              <p className="text-sm font-semibold text-[#1A1A1A] mb-2">
                Инструменты (топ-5)
              </p>
              <div className="space-y-2">
                {detail.instruments.map((instr) => {
                  const isStock = instr.instrument_type?.toLowerCase().includes('share') ||
                    instr.instrument_type?.toLowerCase().includes('stock');
                  return (
                    <div
                      key={instr.uid}
                      className="flex items-center justify-between p-3 bg-white/40 rounded-[12px]"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-[10px] bg-[#007AFF]/10 flex items-center justify-center">
                          <span className="text-xs font-bold text-[#007AFF]">
                            {(instr.ticker ?? '?').slice(0, 4)}
                          </span>
                        </div>
                        <div>
                          <p className="text-sm font-medium text-[#1A1A1A]">
                            {instr.ticker ?? '—'}
                            {isStock && (
                              <span className="ml-1.5 text-xs font-normal text-[#FF9500]">акция</span>
                            )}
                          </p>
                          <p className="text-xs text-[#666] truncate max-w-[220px]">{instr.name ?? ''}</p>
                        </div>
                      </div>
                      <button
                        onClick={() => { onClose(); navigate(`/instruments?q=${encodeURIComponent(instr.ticker ?? '')}`); }}
                        className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF] transition-colors"
                        title="Найти в инструментах"
                      >
                        <Search size={14} />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : (
            <div className="text-center py-4">
              <p className="text-sm text-[#999] mb-3">Связанные инструменты не найдены в базе</p>
            </div>
          )}

          {/* Search button */}
          <button
            onClick={() => { onClose(); navigate(`/instruments?q=${encodeURIComponent(detail.name)}`); }}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 glass-button rounded-[12px] text-sm font-medium"
          >
            <Search size={15} />
            Найти инструменты в Tinkoff API
          </button>
        </div>
      ) : null}
    </Modal>
  );
};

// ── Create / Edit modal ───────────────────────────────────────
const IssuerFormModal: React.FC<{
  issuer: Issuer | null;
  isOpen: boolean;
  onClose: () => void;
}> = ({ issuer, isOpen, onClose }) => {
  const qc = useQueryClient();
  const [form, setForm] = useState<IssuerCreate>({
    name: issuer?.name ?? '',
    sector: issuer?.sector ?? '',
    country: issuer?.country ?? 'Россия',
    description: issuer?.description ?? '',
  });
  const [error, setError] = useState('');

  React.useEffect(() => {
    setForm({
      name: issuer?.name ?? '',
      sector: issuer?.sector ?? '',
      country: issuer?.country ?? 'Россия',
      description: issuer?.description ?? '',
    });
    setError('');
  }, [issuer, isOpen]);

  const createMutation = useMutation({
    mutationFn: (d: IssuerCreate) => issuersApi.create(d),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['issuers'] }); onClose(); },
    onError: (e: unknown) => setError(extractApiError(e, 'Ошибка сохранения')),
  });

  const updateMutation = useMutation({
    mutationFn: (d: IssuerCreate) => issuersApi.update(issuer!.id, d),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['issuers'] }); onClose(); },
    onError: (e: unknown) => setError(extractApiError(e, 'Ошибка сохранения')),
  });

  const isPending = createMutation.isPending || updateMutation.isPending;

  const save = () => {
    if (!form.name.trim()) { setError('Название обязательно'); return; }
    setError('');
    const payload = { ...form, sector: form.sector || null, description: form.description || null };
    issuer ? updateMutation.mutate(payload) : createMutation.mutate(payload);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={issuer ? 'Редактировать эмитента' : 'Новый эмитент'}>
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-[#666] mb-1.5">Название *</label>
          <input className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={form.name} onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))} disabled={isPending} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Сектор</label>
            <input className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={form.sector ?? ''} onChange={(e) => setForm((p) => ({ ...p, sector: e.target.value }))} disabled={isPending} placeholder="Финансовый" />
          </div>
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Страна</label>
            <input className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={form.country ?? ''} onChange={(e) => setForm((p) => ({ ...p, country: e.target.value }))} disabled={isPending} placeholder="Россия" />
          </div>
        </div>
        <div>
          <label className="block text-sm font-medium text-[#666] mb-1.5">Описание</label>
          <textarea className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm resize-none" rows={3} value={form.description ?? ''} onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))} disabled={isPending} />
        </div>
        {error && <p className="text-sm text-[#FF3B30]">{error}</p>}
        <div className="flex gap-3 justify-end pt-1">
          <button onClick={onClose} className="px-4 py-2 rounded-xl text-sm font-medium text-[#666] bg-[#666]/10">Отмена</button>
          <button onClick={save} disabled={isPending} className="px-5 py-2 rounded-xl text-sm font-semibold text-white bg-[#007AFF] disabled:opacity-60">
            {isPending ? <Spinner size="sm" className="border-white/30 border-t-white" /> : 'Сохранить'}
          </button>
        </div>
      </div>
    </Modal>
  );
};

// ── Main page ─────────────────────────────────────────────────
export const IssuersPage: React.FC = () => {
  const { user } = useAuthStore();
  const qc = useQueryClient();
  const isAdmin = user?.role === 'admin';

  const [detailId, setDetailId] = useState<number | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editIssuer, setEditIssuer] = useState<Issuer | null>(null);
  const [deleteIssuer, setDeleteIssuer] = useState<Issuer | null>(null);

  const { data: issuers, isLoading } = useQuery<Issuer[]>({
    queryKey: ['issuers'],
    queryFn: () => issuersApi.list(),
    staleTime: 60_000,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => issuersApi.remove(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['issuers'] }); setDeleteIssuer(null); },
  });

  if (isLoading) return <FullPageSpinner />;

  return (
    <div className="p-8 space-y-6 animate-fade-in">
      <header className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-bold text-[#1A1A1A]">Эмитенты</h1>
          <p className="text-[#666] mt-1">Компании, чьи ценные бумаги обращаются на рынке</p>
        </div>
        {isAdmin && (
          <button
            onClick={() => { setEditIssuer(null); setFormOpen(true); }}
            className="flex items-center gap-2 px-5 py-2.5 bg-[#007AFF] text-white rounded-[14px] text-sm font-semibold hover:bg-[#0066DD] transition-colors"
          >
            <Plus size={16} /> Добавить
          </button>
        )}
      </header>

      {!issuers?.length ? (
        <GlassCard noHover>
          <EmptyState icon={Building2} title="Эмитенты не найдены" description="Эмитенты появятся здесь после добавления." />
        </GlassCard>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {issuers.map((iss) => (
            <GlassCard key={iss.id} onClick={() => setDetailId(iss.id)} className="relative group">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-11 h-11 rounded-[14px] bg-[#007AFF]/10 flex items-center justify-center flex-shrink-0">
                    <Building2 size={20} className="text-[#007AFF]" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-[#1A1A1A] truncate">{iss.name}</p>
                    <p className="text-xs text-[#999] mt-0.5">{iss.country ?? '—'}</p>
                  </div>
                </div>
                <ChevronRight size={16} className="text-[#999] flex-shrink-0 mt-1 group-hover:translate-x-0.5 transition-transform" />
              </div>

              <div className="flex items-center gap-2 mt-3 flex-wrap">
                <SectorBadge sector={iss.sector} />
                {iss.instrument_count > 0 && (
                  <span className="flex items-center gap-1 text-xs text-[#999]">
                    <BarChart3 size={11} /> {iss.instrument_count}
                  </span>
                )}
              </div>

              {isAdmin && (
                <div
                  className="absolute top-3 right-8 flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
                  onClick={(e) => e.stopPropagation()}
                >
                  <button onClick={() => { setEditIssuer(iss); setFormOpen(true); }} className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF]"><Pencil size={13} /></button>
                  <button onClick={() => setDeleteIssuer(iss)} className="p-1.5 rounded-lg hover:bg-[#FF3B30]/10 text-[#FF3B30]"><Trash2 size={13} /></button>
                </div>
              )}
            </GlassCard>
          ))}
        </div>
      )}

      <IssuerDetailModal issuerId={detailId} onClose={() => setDetailId(null)} />
      <IssuerFormModal issuer={editIssuer} isOpen={formOpen} onClose={() => { setFormOpen(false); setEditIssuer(null); }} />
      <ConfirmDialog
        isOpen={!!deleteIssuer}
        onClose={() => setDeleteIssuer(null)}
        onConfirm={() => deleteIssuer && deleteMutation.mutate(deleteIssuer.id)}
        title="Удалить эмитента"
        message={`Удалить "${deleteIssuer?.name}"?`}
        confirmLabel="Удалить"
        danger
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
};
