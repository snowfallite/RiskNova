import React, { useState, useMemo, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Plus, Search, Pencil, Trash2, Users, ChevronLeft, ChevronRight,
  Eye, FileText, FileSpreadsheet, Download, Trash2 as DeleteIcon,
  X, RefreshCw, Loader2, ExternalLink,
} from 'lucide-react';
import { GlassCard } from '../components/GlassCard';
import { RiskBadge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { FullPageSpinner, Spinner } from '../components/ui/Spinner';
import { EmptyState } from '../components/ui/EmptyState';
import { clientsApi } from '../api/clients.api';
import { reportsApi } from '../api/reports.api';
import type { ClientReport, ExcelSheet, ExcelCell } from '../api/reports.api';
import { portfoliosApi } from '../api/portfolios.api';
import { useAuthStore } from '../store/auth.store';
import { formatDate, formatDateTime } from '../utils/formatters';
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

const ClientForm: React.FC<{
  value: ClientFormData;
  onChange: (d: ClientFormData) => void;
  disabled?: boolean;
}> = ({ value, onChange, disabled }) => {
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
            onChange={(e) => set('email', e.target.value.replace(/[^\x00-\x7F@.a-zA-Z0-9_+\-]/g, ''))}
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

// ── Excel Sheet Viewer ────────────────────────────────────────────────────────

/** Returns true if hex color (#RRGGBB) is perceived as dark */
function isDark(hex: string | null): boolean {
  if (!hex) return false;
  const h = hex.replace('#', '');
  if (h.length < 6) return false;
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  // Perceived luminance (WCAG formula)
  return (r * 299 + g * 587 + b * 114) / 1000 < 140;
}

const ExcelViewer: React.FC<{ sheets: ExcelSheet[] }> = ({ sheets }) => {
  const [activeSheet, setActiveSheet] = useState(0);
  const sheet = sheets[activeSheet];

  if (!sheet) return <p className="text-sm text-[#999] p-4">Нет данных</p>;

  // Find max columns
  const maxCols = Math.max(...sheet.rows.map((r) => r.length), 0);

  return (
    <div className="flex flex-col h-full">
      {/* Sheet tabs */}
      {sheets.length > 1 && (
        <div className="flex border-b border-gray-200 px-4 flex-shrink-0 overflow-x-auto">
          {sheets.map((s, i) => (
            <button
              key={i}
              onClick={() => setActiveSheet(i)}
              className={`px-4 py-2.5 text-sm font-medium border-b-2 whitespace-nowrap transition-colors ${
                activeSheet === i
                  ? 'border-[#007AFF] text-[#007AFF]'
                  : 'border-transparent text-[#666] hover:text-[#1A1A1A]'
              }`}
            >
              {s.name}
            </button>
          ))}
        </div>
      )}
      {/* Table */}
      <div className="flex-1 overflow-auto p-4">
        <table className="w-full border-collapse text-sm">
          <tbody>
            {sheet.rows.map((row, ri) => (
              <tr key={ri} className={ri % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                {Array.from({ length: maxCols }).map((_, ci) => {
                  const cell: ExcelCell = row[ci] ?? { v: '', bold: false, bg: null };
                  return (
                    <td
                      key={ci}
                      className="px-3 py-2 border border-gray-100 align-middle"
                      style={{
                        fontWeight: cell.bold ? 700 : 400,
                        backgroundColor: cell.bg ?? undefined,
                        color: isDark(cell.bg) ? '#fff' : '#1A1A1A',
                      }}
                    >
                      {cell.v}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ── Unified Report Viewer Modal ───────────────────────────────────────────────

const ReportViewerModal: React.FC<{
  report: ClientReport | null;
  onClose: () => void;
}> = ({ report, onClose }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [excelData, setExcelData] = useState<{ title: string; sheets: ExcelSheet[] } | null>(null);

  useEffect(() => {
    if (!report) {
      setPdfUrl(null);
      setExcelData(null);
      return;
    }
    let url: string | null = null;
    setLoading(true);
    setError(null);
    setPdfUrl(null);
    setExcelData(null);

    reportsApi.getPreview(report.id, report.format).then((result) => {
      if (result.type === 'pdf') {
        url = result.url;
        setPdfUrl(result.url);
      } else {
        setExcelData({ title: result.title, sheets: result.sheets });
      }
    }).catch((e) => {
      setError(e.message ?? 'Ошибка загрузки');
    }).finally(() => setLoading(false));

    return () => { if (url) URL.revokeObjectURL(url); };
  }, [report?.id]);

  useEffect(() => {
    if (!report) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [report, onClose]);

  if (!report) return null;

  const isPdf = report.format === 'pdf';
  const label = isPdf ? 'PDF' : 'Excel';

  return createPortal(
    <div
      className="fixed inset-0 z-[10000] flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="absolute inset-0"
        style={{ background: 'rgba(0,0,0,0.55)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)' }}
      />
      <div
        className="relative flex flex-col rounded-[20px] overflow-hidden shadow-2xl animate-fade-in"
        style={{ width: '92vw', height: '90vh', maxWidth: 1200, background: '#fff' }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-gray-100 flex-shrink-0">
          <div className="flex items-center gap-2.5 min-w-0">
            {isPdf ? (
              <div className="w-8 h-8 rounded-[8px] bg-red-50 flex items-center justify-center flex-shrink-0">
                <FileText size={16} className="text-[#FF3B30]" />
              </div>
            ) : (
              <div className="w-8 h-8 rounded-[8px] bg-green-50 flex items-center justify-center flex-shrink-0">
                <FileSpreadsheet size={16} className="text-[#34C759]" />
              </div>
            )}
            <span className="font-semibold text-[#1A1A1A] text-sm truncate">{report.title}</span>
          </div>
          <div className="flex items-center gap-2 flex-shrink-0">
            <button
              onClick={() => reportsApi.getBlobUrl(report.id).then((url) => {
                const a = document.createElement('a');
                a.href = url;
                a.download = report.filename;
                a.click();
                setTimeout(() => URL.revokeObjectURL(url), 5000);
              })}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-sm text-[#666] transition-colors"
            >
              <Download size={14} /> Скачать
            </button>
            <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-gray-100 transition-colors">
              <X size={18} className="text-[#666]" />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-hidden">
          {loading && (
            <div className="h-full flex flex-col items-center justify-center gap-3">
              <Spinner size="lg" />
              <p className="text-sm text-[#999]">Загрузка {label}...</p>
            </div>
          )}
          {error && (
            <div className="h-full flex items-center justify-center">
              <p className="text-sm text-[#FF3B30]">{error}</p>
            </div>
          )}
          {pdfUrl && !loading && (
            <iframe src={pdfUrl} className="w-full h-full border-0" title="PDF" />
          )}
          {excelData && !loading && (
            <ExcelViewer sheets={excelData.sheets} />
          )}
        </div>
      </div>
    </div>,
    document.body,
  );
};

// ── Client Card Modal ─────────────────────────────────────────────────────────

const RISK_LABELS: Record<string, string> = {
  conservative: 'Консервативный',
  moderate: 'Умеренный',
  aggressive: 'Агрессивный',
};

const ClientCard: React.FC<{
  client: Client;
  onClose: () => void;
  onEdit: () => void;
}> = ({ client, onClose, onEdit }) => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { user: currentUser } = useAuthStore();
  const isAdmin = currentUser?.role === 'admin';
  const [activeTab, setActiveTab] = useState<'info' | 'reports'>('info');
  const [viewReport, setViewReport] = useState<ClientReport | null>(null);
  const [deleteReportId, setDeleteReportId] = useState<number | null>(null);
  const [generateError, setGenerateError] = useState('');

  // Period for report
  const today = new Date();
  const firstOfYear = `${today.getFullYear()}-01-01`;
  const todayStr = today.toISOString().slice(0, 10);
  const [periodFrom, setPeriodFrom] = useState(firstOfYear);
  const [periodTo, setPeriodTo] = useState(todayStr);

  // Portfolios
  const { data: portfoliosData } = useQuery({
    queryKey: ['portfolios', 'client', client.id],
    queryFn: () => portfoliosApi.list(client.id, 1, 100),
    staleTime: 30_000,
    enabled: activeTab === 'info',
  });
  const portfolios = portfoliosData?.items ?? [];

  // Reports
  const { data: reports, isLoading: reportsLoading, refetch: refetchReports } = useQuery({
    queryKey: ['client-reports', client.id],
    queryFn: () => reportsApi.list(client.id),
    staleTime: 30_000,
    enabled: activeTab === 'reports',
  });

  // Generate report
  const generateMutation = useMutation({
    mutationFn: (format: 'pdf' | 'excel') =>
      reportsApi.generate(client.id, format, periodFrom, periodTo),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['client-reports', client.id] });
      setGenerateError('');
    },
    onError: (e: unknown) => {
      setGenerateError(extractApiError(e, 'Ошибка генерации отчёта'));
    },
  });

  // Delete report
  const deleteMutation = useMutation({
    mutationFn: (id: number) => reportsApi.remove(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['client-reports', client.id] });
      setDeleteReportId(null);
    },
  });

  const handleDownload = (report: ClientReport) => {
    const a = document.createElement('a');
    a.href = reportsApi.downloadUrl(report.id) + `?_t=${Date.now()}`;
    a.download = report.filename;
    // Append auth header workaround: use blob download
    reportsApi.getBlobUrl(report.id).then((url) => {
      a.href = url;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    });
  };

  useEffect(() => {
    document.body.style.overflow = 'hidden';
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => {
      document.body.style.overflow = '';
      document.removeEventListener('keydown', onKey);
    };
  }, [onClose]);

  return createPortal(
    <>
      <div
        className="fixed inset-0 z-[9999] flex items-center justify-center p-4"
        onClick={onClose}
      >
        {/* Backdrop */}
        <div
          className="absolute inset-0"
          style={{ background: 'rgba(0,0,0,0.45)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)' }}
        />
        {/* Card */}
        <div
          className="relative w-full max-w-2xl max-h-[90vh] flex flex-col rounded-[24px] overflow-hidden shadow-2xl animate-fade-in"
          style={{ background: '#ffffff' }}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Card header */}
          <div className="flex items-center justify-between px-6 py-5 border-b border-gray-100">
            <div>
              <h2 className="text-xl font-bold text-[#1A1A1A]">{client.full_name}</h2>
              <p className="text-sm text-[#999] mt-0.5">
                {client.email ?? ''}{client.email && client.phone ? ' · ' : ''}{client.phone ?? ''}
              </p>
            </div>
            <div className="flex items-center gap-2">
              {isAdmin && (
                <button
                  onClick={onEdit}
                  className="p-2 rounded-xl hover:bg-[#007AFF]/10 text-[#007AFF] transition-colors"
                  title="Редактировать"
                >
                  <Pencil size={16} />
                </button>
              )}
              <button
                onClick={onClose}
                className="p-2 rounded-xl hover:bg-gray-100 transition-colors text-[#666]"
              >
                <X size={16} />
              </button>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-gray-100 px-6">
            {(['info', 'reports'] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === tab
                    ? 'border-[#007AFF] text-[#007AFF]'
                    : 'border-transparent text-[#666] hover:text-[#1A1A1A]'
                }`}
              >
                {tab === 'info' ? 'Информация' : 'Отчёты'}
              </button>
            ))}
          </div>

          {/* Tab content */}
          <div className="flex-1 overflow-y-auto p-6">
            {activeTab === 'info' && (
              <div className="space-y-5">
                {/* Client details */}
                <div className="grid grid-cols-2 gap-4">
                  {[
                    ['Дата добавления', formatDate(client.created_date)],
                    client.email ? ['Email', client.email] : null,
                    client.phone ? ['Телефон', client.phone] : null,
                  ].filter(Boolean).map(([label, value]) => (
                    <div key={label} className="bg-white/60 rounded-[14px] px-4 py-3 border border-white/40">
                      <p className="text-xs text-[#999] mb-0.5">{label}</p>
                      <p className="text-sm font-medium text-[#1A1A1A]">{value}</p>
                    </div>
                  ))}
                </div>

                {/* Portfolios */}
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-semibold text-[#1A1A1A]">
                      Портфели ({portfolios.length})
                    </h3>
                    <button
                      onClick={() => { onClose(); navigate(`/portfolios?client_id=${client.id}`); }}
                      className="text-xs text-[#007AFF] flex items-center gap-1 hover:opacity-70 transition-opacity"
                    >
                      Все портфели <ExternalLink size={11} />
                    </button>
                  </div>
                  {portfolios.length === 0 ? (
                    <p className="text-sm text-[#999]">Портфели не найдены</p>
                  ) : (
                    <div className="space-y-2">
                      {portfolios.map((p) => (
                        <div
                          key={p.id}
                          onClick={() => { onClose(); navigate(`/portfolios/${p.id}`); }}
                          className="flex items-center justify-between p-3 bg-white border border-gray-100 rounded-[12px] hover:border-[#007AFF]/30 cursor-pointer transition-colors"
                        >
                          <div>
                            <p className="text-sm font-medium text-[#1A1A1A]">{p.name}</p>
                            <p className="text-xs text-[#999]">{p.currency} · {formatDate(p.created_date)}</p>
                          </div>
                          <RiskBadge profile={p.risk_profile} />
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            {activeTab === 'reports' && (
              <div className="space-y-5">
                {/* Generate buttons */}
                <div>
                  <h3 className="text-sm font-semibold text-[#1A1A1A] mb-3">Сформировать отчёт</h3>

                  {/* Period selector */}
                  <div className="flex items-center gap-2 mb-3 p-3 bg-white/60 rounded-[12px] border border-white/40">
                    <span className="text-xs text-[#666] font-medium whitespace-nowrap">Период:</span>
                    <input
                      type="date"
                      value={periodFrom}
                      onChange={e => setPeriodFrom(e.target.value)}
                      className="flex-1 text-xs px-2 py-1.5 rounded-[8px] border border-gray-200 bg-white text-[#1A1A1A] focus:outline-none focus:border-[#007AFF]"
                    />
                    <span className="text-xs text-[#999]">—</span>
                    <input
                      type="date"
                      value={periodTo}
                      onChange={e => setPeriodTo(e.target.value)}
                      className="flex-1 text-xs px-2 py-1.5 rounded-[8px] border border-gray-200 bg-white text-[#1A1A1A] focus:outline-none focus:border-[#007AFF]"
                    />
                  </div>

                  <div className="flex gap-3">
                    <button
                      onClick={() => generateMutation.mutate('pdf')}
                      disabled={generateMutation.isPending}
                      className="flex items-center gap-2 px-4 py-2.5 bg-[#FF3B30] text-white rounded-[12px] text-sm font-semibold hover:bg-[#E0342A] transition-colors disabled:opacity-60"
                    >
                      {generateMutation.isPending && generateMutation.variables === 'pdf' ? (
                        <Loader2 size={16} className="animate-spin" />
                      ) : (
                        <FileText size={16} />
                      )}
                      PDF
                    </button>
                    <button
                      onClick={() => generateMutation.mutate('excel')}
                      disabled={generateMutation.isPending}
                      className="flex items-center gap-2 px-4 py-2.5 bg-[#34C759] text-white rounded-[12px] text-sm font-semibold hover:bg-[#2DB54E] transition-colors disabled:opacity-60"
                    >
                      {generateMutation.isPending && generateMutation.variables === 'excel' ? (
                        <Loader2 size={16} className="animate-spin" />
                      ) : (
                        <FileSpreadsheet size={16} />
                      )}
                      Excel
                    </button>
                    <button
                      onClick={() => refetchReports()}
                      className="p-2.5 rounded-[12px] bg-gray-100 hover:bg-gray-200 transition-colors"
                      title="Обновить"
                    >
                      <RefreshCw size={15} className="text-[#666]" />
                    </button>
                  </div>
                  {generateError && (
                    <p className="mt-2 text-sm text-[#FF3B30]">{generateError}</p>
                  )}
                  {generateMutation.isPending && (
                    <p className="mt-2 text-sm text-[#007AFF] flex items-center gap-2">
                      <Loader2 size={14} className="animate-spin" />
                      Генерируется отчёт, подождите...
                    </p>
                  )}
                </div>

                {/* Reports list */}
                <div>
                  <h3 className="text-sm font-semibold text-[#1A1A1A] mb-3">
                    Сформированные отчёты
                  </h3>
                  {reportsLoading ? (
                    <div className="flex justify-center py-8"><Spinner size="md" /></div>
                  ) : !reports?.length ? (
                    <p className="text-sm text-[#999] py-4 text-center">
                      Отчёты ещё не формировались
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {reports.map((r) => (
                        <div
                          key={r.id}
                          className="flex items-center justify-between p-3 bg-white border border-gray-100 rounded-[14px]"
                        >
                          <div className="flex items-center gap-3 min-w-0">
                            {r.format === 'pdf' ? (
                              <div className="w-9 h-9 rounded-[10px] bg-red-50 flex items-center justify-center flex-shrink-0">
                                <FileText size={18} className="text-[#FF3B30]" />
                              </div>
                            ) : (
                              <div className="w-9 h-9 rounded-[10px] bg-green-50 flex items-center justify-center flex-shrink-0">
                                <FileSpreadsheet size={18} className="text-[#34C759]" />
                              </div>
                            )}
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-[#1A1A1A] truncate">{r.title}</p>
                              <p className="text-xs text-[#999]">{formatDateTime(r.created_date)}</p>
                            </div>
                          </div>
                          <div className="flex items-center gap-1.5 flex-shrink-0 ml-3">
                            <button
                              onClick={() => setViewReport(r)}
                              className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF] transition-colors"
                              title="Просмотр"
                            >
                              <Eye size={15} />
                            </button>
                            <button
                              onClick={() => handleDownload(r)}
                              className="p-1.5 rounded-lg hover:bg-gray-100 text-[#666] transition-colors"
                              title="Скачать"
                            >
                              <Download size={15} />
                            </button>
                            <button
                              onClick={() => setDeleteReportId(r.id)}
                              className="p-1.5 rounded-lg hover:bg-[#FF3B30]/10 text-[#FF3B30] transition-colors"
                              title="Удалить"
                            >
                              <DeleteIcon size={15} />
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Report Viewer */}
      <ReportViewerModal
        report={viewReport}
        onClose={() => setViewReport(null)}
      />

      {/* Delete report confirm */}
      <ConfirmDialog
        isOpen={deleteReportId !== null}
        onClose={() => setDeleteReportId(null)}
        onConfirm={() => deleteReportId !== null && deleteMutation.mutate(deleteReportId)}
        title="Удалить отчёт"
        message="Файл отчёта будет удалён без возможности восстановления."
        confirmLabel="Удалить"
        danger
        isLoading={deleteMutation.isPending}
      />
    </>,
    document.body,
  );
};

// ── Main Clients Page ─────────────────────────────────────────────────────────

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
  const [cardClient, setCardClient] = useState<Client | null>(null);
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
                    onClick={() => setCardClient(client)}
                    className="border-b border-white/20 hover:bg-white/20 transition-colors group cursor-pointer"
                  >
                    <td className="px-5 py-4">
                      <span className="text-sm font-semibold text-[#007AFF]">
                        {client.full_name}
                      </span>
                      {!client.is_active && (
                        <span className="ml-2 text-xs text-[#FF3B30] bg-[#FF3B30]/10 px-1.5 py-0.5 rounded">
                          Неактивен
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-4 text-sm text-[#666]">{client.email ?? '—'}</td>
                    <td className="px-5 py-4 text-sm text-[#666]">{client.phone ?? '—'}</td>
                    <td className="px-5 py-4 text-sm text-[#666]">{formatDate(client.created_date)}</td>
                    <td className="px-5 py-4" onClick={(e) => e.stopPropagation()}>
                      <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={() => setCardClient(client)}
                          className="p-1.5 rounded-lg hover:bg-[#5856D6]/10 text-[#5856D6] transition-colors"
                          title="Карточка клиента"
                        >
                          <Eye size={14} />
                        </button>
                        {isAdmin && (
                          <>
                            <button
                              onClick={() => openEdit(client)}
                              className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF] transition-colors"
                              title="Редактировать"
                            >
                              <Pencil size={14} />
                            </button>
                            <button
                              onClick={() => setDeleteClient(client)}
                              className="p-1.5 rounded-lg hover:bg-[#FF3B30]/10 text-[#FF3B30] transition-colors"
                              title="Удалить"
                            >
                              <Trash2 size={14} />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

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

      {/* Client Card */}
      {cardClient && (
        <ClientCard
          client={cardClient}
          onClose={() => setCardClient(null)}
          onEdit={() => {
            openEdit(cardClient);
            setCardClient(null);
          }}
        />
      )}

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
