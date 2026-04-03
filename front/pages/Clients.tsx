import React, { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Search, Pencil, Trash2, Users, ChevronLeft, ChevronRight } from 'lucide-react';
import { GlassCard } from '../components/GlassCard';
import { Modal } from '../components/ui/Modal';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { FullPageSpinner } from '../components/ui/Spinner';
import { EmptyState } from '../components/ui/EmptyState';
import { clientsApi } from '../api/clients.api';
import { useAuthStore } from '../store/auth.store';
import { formatDate } from '../utils/formatters';
import { extractApiError } from '../utils/errors';
import type { Client, ClientCreate, ClientUpdate } from '../types';

interface ClientFormData {
  full_name: string;
  email: string;
  phone: string;
  notes: string;
}

const DEFAULT_FORM: ClientFormData = {
  full_name: '',
  email: '',
  phone: '',
  notes: '',
};

interface ClientFormProps {
  value: ClientFormData;
  onChange: (d: ClientFormData) => void;
  disabled?: boolean;
}

const ClientForm: React.FC<ClientFormProps> = ({ value, onChange, disabled }) => {
  const set = (field: keyof ClientFormData, v: string) =>
    onChange({ ...value, [field]: v });

  const handlePhoneChange = (val: string) => {
    const digits = val.replace(/\D/g, '').slice(0, 11);
    let masked = '';
    if (digits.length === 0) { masked = ''; }
    else if (digits.length <= 1) { masked = '+7'; }
    else if (digits.length <= 4) { masked = `+7 (${digits.slice(1)}`; }
    else if (digits.length <= 7) { masked = `+7 (${digits.slice(1, 4)}) ${digits.slice(4)}`; }
    else if (digits.length <= 9) { masked = `+7 (${digits.slice(1, 4)}) ${digits.slice(4, 7)}-${digits.slice(7)}`; }
    else { masked = `+7 (${digits.slice(1, 4)}) ${digits.slice(4, 7)}-${digits.slice(7, 9)}-${digits.slice(9, 11)}`; }
    set('phone', masked);
  };

  const handleEmailChange = (val: string) => {
    // Only allow ASCII characters valid in email
    const filtered = val.replace(/[^\x00-\x7F@.a-zA-Z0-9_+\-]/g, '');
    set('email', filtered);
  };

  return (
    <div className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-[#666] mb-1.5">ФИО *</label>
        <input
          className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm"
          value={value.full_name}
          onChange={(e) => set('full_name', e.target.value)}
          placeholder="Иванов Иван Иванович"
          required
          disabled={disabled}
        />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm font-medium text-[#666] mb-1.5">Email</label>
          <input
            className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm"
            type="email"
            value={value.email}
            onChange={(e) => handleEmailChange(e.target.value)}
            placeholder="email@example.com"
            disabled={disabled}
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-[#666] mb-1.5">Телефон</label>
          <input
            className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm"
            value={value.phone}
            onChange={(e) => handlePhoneChange(e.target.value)}
            placeholder="+7 (999) 000-00-00"
            disabled={disabled}
          />
        </div>
      </div>
      <div>
        <label className="block text-sm font-medium text-[#666] mb-1.5">Заметки</label>
        <textarea
          className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm resize-none"
          rows={3}
          value={value.notes}
          onChange={(e) => set('notes', e.target.value)}
          placeholder="Дополнительная информация..."
          disabled={disabled}
        />
      </div>
    </div>
  );
};

export const ClientsPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { user } = useAuthStore();
  const isAdmin = user?.role === 'admin';

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [createOpen, setCreateOpen] = useState(false);
  const [editClient, setEditClient] = useState<Client | null>(null);
  const [deleteClient, setDeleteClient] = useState<Client | null>(null);
  const [formData, setFormData] = useState<ClientFormData>(DEFAULT_FORM);
  const [formError, setFormError] = useState('');

  const PAGE_SIZE = 20;

  const { data, isLoading } = useQuery({
    queryKey: ['clients', page, PAGE_SIZE],
    queryFn: () => clientsApi.list(page, PAGE_SIZE),
    staleTime: 30_000,
  });

  const createMutation = useMutation({
    mutationFn: (d: ClientCreate) => clientsApi.create(d),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['clients'] });
      setCreateOpen(false);
      setFormData(DEFAULT_FORM);
    },
    onError: (err: unknown) => setFormError(extractApiError(err, 'Ошибка при создании клиента')),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: ClientUpdate }) =>
      clientsApi.update(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['clients'] });
      setEditClient(null);
    },
    onError: (err: unknown) => setFormError(extractApiError(err, 'Ошибка при обновлении')),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => clientsApi.remove(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['clients'] });
      setDeleteClient(null);
    },
  });

  const filteredItems = useMemo(
    () =>
      (data?.items ?? []).filter((c) =>
        c.full_name.toLowerCase().includes(search.toLowerCase()),
      ),
    [data?.items, search],
  );

  const openEdit = (client: Client) => {
    setEditClient(client);
    setFormData({
      full_name: client.full_name,
      email: client.email ?? '',
      phone: client.phone ?? '',
      notes: client.notes ?? '',
    });
    setFormError('');
  };

  const openCreate = () => {
    setFormData(DEFAULT_FORM);
    setFormError('');
    setCreateOpen(true);
  };

  const submitCreate = () => {
    if (formData.full_name.trim().length < 2) {
      setFormError('ФИО должно содержать не менее 2 символов');
      return;
    }
    setFormError('');
    createMutation.mutate({
      full_name: formData.full_name,
      email: formData.email || null,
      phone: formData.phone || null,
      notes: formData.notes || null,
    });
  };

  const submitEdit = () => {
    if (!editClient) return;
    setFormError('');
    updateMutation.mutate({
      id: editClient.id,
      data: {
        full_name: formData.full_name,
        email: formData.email || null,
        phone: formData.phone || null,
        notes: formData.notes || null,
      },
    });
  };

  if (isLoading) return <FullPageSpinner />;

  const totalPages = data?.pages ?? 1;

  return (
    <div className="p-8 space-y-6 animate-fade-in">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-[#1A1A1A]">Клиенты</h1>
          <p className="text-[#666] mt-1">Управление клиентами и их портфелями</p>
        </div>
        {isAdmin && (
          <button
            onClick={openCreate}
            className="flex items-center gap-2 px-5 py-2.5 bg-[#007AFF] text-white rounded-[14px] text-sm font-semibold hover:bg-[#0066DD] transition-colors shadow-[0_4px_16px_rgba(0,122,255,0.25)]"
          >
            <Plus size={18} /> Добавить клиента
          </button>
        )}
      </header>

      {/* Search */}
      <GlassCard noHover padding="p-4">
        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#999]" />
          <input
            className="glass-input w-full pl-9 pr-4 py-2.5 rounded-[12px] text-sm"
            placeholder="Поиск по имени..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
      </GlassCard>

      {/* Table */}
      <GlassCard noHover padding="p-0">
        {filteredItems.length === 0 ? (
          <EmptyState
            icon={Users}
            title="Клиенты не найдены"
            description={search ? 'Измените критерии поиска' : 'Добавьте первого клиента'}
            action={
              isAdmin ? (
                <button
                  onClick={openCreate}
                  className="flex items-center gap-2 px-5 py-2.5 bg-[#007AFF] text-white rounded-[14px] text-sm font-semibold hover:bg-[#0066DD] transition-colors"
                >
                  <Plus size={16} /> Добавить
                </button>
              ) : undefined
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-white/30">
                  {['ФИО', 'Email', 'Телефон', 'Дата создания', ''].map((h) => (
                    <th
                      key={h}
                      className="px-5 py-4 text-left text-xs font-semibold text-[#666] uppercase tracking-wide first:rounded-tl-[20px] last:rounded-tr-[20px]"
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filteredItems.map((client) => (
                  <tr
                    key={client.id}
                    className="border-b border-white/20 hover:bg-white/20 transition-colors group"
                  >
                    <td className="px-5 py-4">
                      <button
                        onClick={() => navigate(`/portfolios?client_id=${client.id}`)}
                        className="text-sm font-semibold text-[#007AFF] hover:underline text-left"
                      >
                        {client.full_name}
                      </button>
                      {!client.is_active && (
                        <span className="ml-2 text-xs text-[#FF3B30] bg-[#FF3B30]/10 px-1.5 py-0.5 rounded">
                          Неактивен
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-4 text-sm text-[#666]">{client.email ?? '—'}</td>
                    <td className="px-5 py-4 text-sm text-[#666]">{client.phone ?? '—'}</td>
                    <td className="px-5 py-4 text-sm text-[#666]">{formatDate(client.created_date)}</td>
                    <td className="px-5 py-4">
                      {isAdmin && (
                        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                          <button
                            onClick={() => openEdit(client)}
                            className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF] transition-colors"
                          >
                            <Pencil size={14} />
                          </button>
                          <button
                            onClick={() => setDeleteClient(client)}
                            className="p-1.5 rounded-lg hover:bg-[#FF3B30]/10 text-[#FF3B30] transition-colors"
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-5 py-4 border-t border-white/20">
            <p className="text-sm text-[#666]">
              Страница {page} из {totalPages} ({data?.total} клиентов)
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="p-2 rounded-xl bg-white/40 hover:bg-white/60 disabled:opacity-40 transition-colors"
              >
                <ChevronLeft size={16} />
              </button>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="p-2 rounded-xl bg-white/40 hover:bg-white/60 disabled:opacity-40 transition-colors"
              >
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        )}
      </GlassCard>

      {/* Create modal */}
      <Modal isOpen={createOpen} onClose={() => setCreateOpen(false)} title="Новый клиент">
        <ClientForm value={formData} onChange={setFormData} disabled={createMutation.isPending} />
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
            disabled={createMutation.isPending || !formData.full_name}
            className="px-5 py-2 rounded-xl text-sm font-semibold text-white bg-[#007AFF] hover:bg-[#0066DD] transition-colors disabled:opacity-60"
          >
            {createMutation.isPending ? 'Создание...' : 'Создать'}
          </button>
        </div>
      </Modal>

      {/* Edit modal */}
      <Modal isOpen={!!editClient} onClose={() => setEditClient(null)} title="Редактирование клиента">
        <ClientForm value={formData} onChange={setFormData} disabled={updateMutation.isPending} />
        {formError && <p className="mt-3 text-sm text-[#FF3B30]">{formError}</p>}
        <div className="flex gap-3 justify-end mt-5">
          <button
            onClick={() => setEditClient(null)}
            className="px-4 py-2 rounded-xl text-sm font-medium text-[#666] bg-[#666]/10 hover:bg-[#666]/20 transition-colors"
          >
            Отмена
          </button>
          <button
            onClick={submitEdit}
            disabled={updateMutation.isPending}
            className="px-5 py-2 rounded-xl text-sm font-semibold text-white bg-[#007AFF] hover:bg-[#0066DD] transition-colors disabled:opacity-60"
          >
            {updateMutation.isPending ? 'Сохранение...' : 'Сохранить'}
          </button>
        </div>
      </Modal>

      {/* Delete confirm */}
      <ConfirmDialog
        isOpen={!!deleteClient}
        onClose={() => setDeleteClient(null)}
        onConfirm={() => deleteClient && deleteMutation.mutate(deleteClient.id)}
        title="Удалить клиента"
        message={`Вы уверены, что хотите удалить клиента "${deleteClient?.full_name}"? Это действие нельзя отменить.`}
        confirmLabel="Удалить"
        danger
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
};
