import React, { useState, useMemo, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft, Plus, Search, Download, Bot, RefreshCw,
  TrendingUp, TrendingDown, Wallet, BarChart2, Trash2, Pencil,
} from 'lucide-react';
import {
  PieChart, Pie, Cell, Tooltip as RCTooltip, ResponsiveContainer, Legend,
} from 'recharts';
import { GlassCard } from '../components/GlassCard';
import { RiskBadge } from '../components/ui/Badge';
import { Modal } from '../components/ui/Modal';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { FullPageSpinner } from '../components/ui/Spinner';
import { Spinner } from '../components/ui/Spinner';
import { portfoliosApi } from '../api/portfolios.api';
import { instrumentsApi } from '../api/instruments.api';
import { aiApi } from '../api/ai.api';
import { formatRub, formatPercent } from '../utils/formatters';
import type { PositionAnalytics, PositionCreate } from '../types';

const PIE_COLORS = ['#007AFF', '#34C759', '#FF9500', '#FF3B30', '#5856D6', '#32ADE6', '#FF2D55', '#AC8E68'];

type SortKey = keyof PositionAnalytics | '';
type SortDir = 'asc' | 'desc';

// ── P&L colored cell ─────────────────────────────────────────
const PnlCell: React.FC<{ value: number; isPercent?: boolean }> = ({ value, isPercent }) => (
  <span style={{ color: value >= 0 ? '#34C759' : '#FF3B30' }} className="font-medium">
    {isPercent ? formatPercent(value) : formatRub(value)}
  </span>
);

// ── Column header with sort ───────────────────────────────────
const ColHeader: React.FC<{
  label: string;
  field: SortKey;
  sortKey: SortKey;
  sortDir: SortDir;
  onSort: (k: SortKey) => void;
}> = ({ label, field, sortKey, sortDir, onSort }) => (
  <th
    className="px-4 py-3 text-left text-xs font-semibold text-[#666] uppercase tracking-wide cursor-pointer hover:text-[#1A1A1A] transition-colors select-none whitespace-nowrap"
    onClick={() => onSort(field)}
  >
    {label} {sortKey === field ? (sortDir === 'asc' ? '↑' : '↓') : ''}
  </th>
);

// ── Add Position Modal ────────────────────────────────────────
interface AddPositionModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (d: PositionCreate) => void;
  isLoading: boolean;
}

const AddPositionModal: React.FC<AddPositionModalProps> = ({ isOpen, onClose, onSubmit, isLoading }) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Array<{ uid: string; ticker: string; name: string }>>([]);
  const [selected, setSelected] = useState<{ uid: string; ticker: string; name: string } | null>(null);
  const [qty, setQty] = useState('');
  const [cost, setCost] = useState('');
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState('');

  const doSearch = async () => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const res = await instrumentsApi.search(query.trim());
      setResults(res.items.slice(0, 8));
    } finally {
      setSearching(false);
    }
  };

  const pick = (item: { uid: string; ticker: string; name: string }) => {
    setSelected(item);
    setResults([]);
  };

  const submit = () => {
    setError('');
    if (!selected) { setError('Выберите инструмент'); return; }
    const q = parseInt(qty, 10);
    const c = parseFloat(cost);
    if (!q || q <= 0) { setError('Некорректное количество'); return; }
    if (!c || c <= 0) { setError('Некорректная цена'); return; }
    onSubmit({ instrument_uid: selected.uid, quantity: q, avg_cost: c });
  };

  const reset = () => {
    setQuery(''); setResults([]); setSelected(null);
    setQty(''); setCost(''); setError('');
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={reset} title="Добавить позицию" maxWidth="max-w-md">
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-[#666] mb-1.5">Инструмент *</label>
          {selected ? (
            <div className="flex items-center justify-between p-3 bg-[#007AFF]/10 rounded-[12px] border border-[#007AFF]/20">
              <span className="text-sm font-semibold text-[#007AFF]">{selected.ticker} — {selected.name}</span>
              <button onClick={() => setSelected(null)} className="text-[#666] hover:text-[#FF3B30] text-lg leading-none">×</button>
            </div>
          ) : (
            <>
              <div className="flex gap-2">
                <input
                  className="glass-input flex-1 px-4 py-2.5 rounded-[12px] text-sm"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && doSearch()}
                  placeholder="SBER, Газпром, ISIN..."
                />
                <button
                  onClick={doSearch}
                  disabled={searching || !query.trim()}
                  className="px-4 py-2.5 bg-[#007AFF] text-white rounded-[12px] text-sm font-medium hover:bg-[#0066DD] transition-colors disabled:opacity-50"
                >
                  {searching ? '...' : 'Найти'}
                </button>
              </div>
              {results.length > 0 && (
                <div className="mt-2 bg-white/80 rounded-[12px] border border-white/60 overflow-hidden max-h-48 overflow-y-auto">
                  {results.map((r) => (
                    <button
                      key={r.uid}
                      onClick={() => pick(r)}
                      className="w-full px-4 py-2.5 text-left hover:bg-[#007AFF]/10 transition-colors border-b border-white/40 last:border-0"
                    >
                      <span className="text-sm font-semibold text-[#1A1A1A]">{r.ticker}</span>
                      <span className="text-xs text-[#666] ml-2">{r.name}</span>
                    </button>
                  ))}
                </div>
              )}
            </>
          )}
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Количество *</label>
            <input type="number" min="1" className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={qty} onChange={(e) => setQty(e.target.value)} placeholder="100" />
          </div>
          <div>
            <label className="block text-sm font-medium text-[#666] mb-1.5">Ср. цена (₽) *</label>
            <input type="number" min="0.01" step="0.01" className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm" value={cost} onChange={(e) => setCost(e.target.value)} placeholder="250.50" />
          </div>
        </div>
      </div>
      {error && <p className="mt-3 text-sm text-[#FF3B30]">{error}</p>}
      <div className="flex gap-3 justify-end mt-5">
        <button onClick={reset} className="px-4 py-2 rounded-xl text-sm font-medium text-[#666] bg-[#666]/10 hover:bg-[#666]/20 transition-colors">Отмена</button>
        <button onClick={submit} disabled={isLoading} className="px-5 py-2 rounded-xl text-sm font-semibold text-white bg-[#007AFF] hover:bg-[#0066DD] transition-colors disabled:opacity-60">
          {isLoading ? 'Добавление...' : 'Добавить'}
        </button>
      </div>
    </Modal>
  );
};

// ── Main page ─────────────────────────────────────────────────
export const PortfolioDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const portfolioId = parseInt(id!, 10);

  const [sortKey, setSortKey] = useState<SortKey>('weight');
  const [sortDir, setSortDir] = useState<SortDir>('desc');
  const [filter, setFilter] = useState('');
  const [addPosOpen, setAddPosOpen] = useState(false);
  const [deletePos, setDeletePos] = useState<PositionAnalytics | null>(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [editStrategy, setEditStrategy] = useState(false);
  const [strategyText, setStrategyText] = useState('');

  const { data: portfolio, isLoading: portLoading } = useQuery({
    queryKey: ['portfolio', portfolioId],
    queryFn: () => portfoliosApi.get(portfolioId),
  });

  const { data: analytics, isLoading: analyticsLoading, refetch } = useQuery({
    queryKey: ['analytics', portfolioId],
    queryFn: () => portfoliosApi.getAnalytics(portfolioId),
    staleTime: 120_000,
  });

  const { data: positions } = useQuery({
    queryKey: ['positions', portfolioId],
    queryFn: () => portfoliosApi.getPositions(portfolioId),
    staleTime: 60_000,
  });

  const addMutation = useMutation({
    mutationFn: (d: PositionCreate) => portfoliosApi.addPosition(portfolioId, d),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['analytics', portfolioId] });
      qc.invalidateQueries({ queryKey: ['positions', portfolioId] });
      setAddPosOpen(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (posId: number) => portfoliosApi.removePosition(portfolioId, posId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['analytics', portfolioId] });
      qc.invalidateQueries({ queryKey: ['positions', portfolioId] });
      setDeletePos(null);
    },
  });

  const updatePortfolioMutation = useMutation({
    mutationFn: (description: string | null) =>
      portfoliosApi.update(portfolioId, { description }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['portfolio', portfolioId] });
      setEditStrategy(false);
    },
  });

  const findPosId = useCallback(
    (uid: string) => positions?.find((p) => p.instrument_uid === uid)?.id,
    [positions],
  );

  const handleSort = (key: SortKey) => {
    if (sortKey === key) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else { setSortKey(key); setSortDir('desc'); }
  };

  const sortedPositions = useMemo(() => {
    const items = (analytics?.positions ?? []).filter(
      (p) => p.ticker.toLowerCase().includes(filter.toLowerCase()) || p.name.toLowerCase().includes(filter.toLowerCase()),
    );
    if (!sortKey) return items;
    return [...items].sort((a, b) => {
      const av = a[sortKey as keyof PositionAnalytics];
      const bv = b[sortKey as keyof PositionAnalytics];
      const cmp = typeof av === 'string' ? (av as string).localeCompare(bv as string) : (av as number) - (bv as number);
      return sortDir === 'asc' ? cmp : -cmp;
    });
  }, [analytics?.positions, filter, sortKey, sortDir]);

  const exportCsv = () => {
    const header = 'Тикер,Название,Кол-во,Ср.цена,Тек.цена,Стоимость,PnL,PnL%,Вес%\n';
    const rows = sortedPositions.map((p) =>
      `${p.ticker},${p.name},${p.quantity},${p.avg_cost},${p.current_price},${p.position_value},${p.pnl},${p.pnl_percent.toFixed(2)},${p.weight.toFixed(2)}`
    ).join('\n');
    const blob = new Blob(['\uFEFF' + header + rows], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = Object.assign(document.createElement('a'), { href: url, download: `portfolio_${portfolioId}.csv` });
    a.click();
    URL.revokeObjectURL(url);
  };

  const runAi = async () => {
    setAiLoading(true);
    try {
      const session = await aiApi.createSession({
        context_type: 'portfolio',
        context_id: portfolioId,
        title: `Анализ: ${portfolio?.name ?? `Портфель ${portfolioId}`}`,
      });
      await aiApi.sendMessage(session.id, `Проведи детальный анализ портфеля #${portfolioId}: оцени диверсификацию, риски, P&L и дай рекомендации.`);
      navigate(`/ai?session=${session.id}`);
    } catch {
      setAiLoading(false);
    }
  };

  const byTypeData = Object.entries(analytics?.allocation?.by_type ?? {})
    .filter(([, v]) => v > 0)
    .map(([k, v]) => ({ name: k, value: parseFloat((v as number).toFixed(1)) }));

  const bySectorData = Object.entries(analytics?.allocation?.by_sector ?? {})
    .filter(([, v]) => v > 0)
    .map(([k, v]) => ({ name: k, value: parseFloat((v as number).toFixed(1)) }));

  if (portLoading || analyticsLoading) return <FullPageSpinner />;

  const colProps = { sortKey, sortDir, onSort: handleSort };

  return (
    <div className="p-8 space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="p-2 rounded-[12px] bg-white/40 hover:bg-white/60 transition-colors">
          <ArrowLeft size={20} className="text-[#666]" />
        </button>
        <div className="flex-1">
          <h1 className="text-3xl font-bold text-[#1A1A1A]">{portfolio?.name ?? '—'}</h1>
          <div className="flex items-center gap-3 mt-1">
            {portfolio && <RiskBadge profile={portfolio.risk_profile} />}
            <span className="text-sm text-[#666]">{portfolio?.currency}</span>
            {analytics?.cached && <span className="text-xs text-[#FF9500] bg-[#FF9500]/10 px-2 py-0.5 rounded-full">Кэш</span>}
          </div>
        </div>
        <button
          onClick={() => { qc.removeQueries({ queryKey: ['analytics', portfolioId] }); refetch(); }}
          className="p-2 rounded-[12px] bg-white/40 hover:bg-white/60 transition-colors"
          title="Обновить"
        >
          <RefreshCw size={18} className="text-[#666]" />
        </button>
        <button onClick={() => setAddPosOpen(true)} className="flex items-center gap-2 px-5 py-2.5 bg-[#007AFF] text-white rounded-[14px] text-sm font-semibold hover:bg-[#0066DD] transition-colors">
          <Plus size={18} /> Позиция
        </button>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <GlassCard noHover>
          <div className="flex items-center gap-3 mb-2"><Wallet size={20} className="text-[#007AFF]" /><p className="text-sm text-[#666]">Стоимость портфеля</p></div>
          <p className="text-2xl font-bold text-[#1A1A1A]">{analytics ? formatRub(analytics.total_value) : '—'}</p>
          <p className="text-xs text-[#666] mt-1">{analytics?.positions.length ?? 0} позиций</p>
        </GlassCard>
        <GlassCard noHover>
          <div className="flex items-center gap-3 mb-2">
            {(analytics?.total_pnl ?? 0) >= 0 ? <TrendingUp size={20} className="text-[#34C759]" /> : <TrendingDown size={20} className="text-[#FF3B30]" />}
            <p className="text-sm text-[#666]">P&amp;L</p>
          </div>
          {analytics && (
            <>
              <p className="text-2xl font-bold"><PnlCell value={analytics.total_pnl} /></p>
              <p className="text-sm mt-0.5"><PnlCell value={analytics.total_pnl_percent} isPercent /></p>
            </>
          )}
        </GlassCard>
        <GlassCard noHover>
          <div className="flex items-center gap-3 mb-2"><BarChart2 size={20} className="text-[#FF9500]" /><p className="text-sm text-[#666]">Себестоимость</p></div>
          <p className="text-2xl font-bold text-[#1A1A1A]">{analytics ? formatRub(analytics.total_cost) : '—'}</p>
        </GlassCard>
      </div>

      {/* Strategy description */}
      {(portfolio?.description || editStrategy) && (
        <GlassCard noHover>
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-sm font-semibold text-[#666]">Стратегия</h3>
            {!editStrategy && (
              <button
                onClick={() => { setStrategyText(portfolio?.description ?? ''); setEditStrategy(true); }}
                className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF]"
              >
                <Pencil size={14} />
              </button>
            )}
          </div>
          {editStrategy ? (
            <div className="space-y-3">
              <textarea
                className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm resize-none"
                rows={4}
                value={strategyText}
                onChange={(e) => setStrategyText(e.target.value)}
                autoFocus
              />
              <div className="flex gap-2 justify-end">
                <button
                  onClick={() => setEditStrategy(false)}
                  className="px-3 py-1.5 text-sm rounded-xl bg-[#666]/10 text-[#666]"
                >
                  Отмена
                </button>
                <button
                  onClick={() => updatePortfolioMutation.mutate(strategyText || null)}
                  disabled={updatePortfolioMutation.isPending}
                  className="px-4 py-1.5 text-sm rounded-xl bg-[#007AFF] text-white font-medium disabled:opacity-60"
                >
                  Сохранить
                </button>
              </div>
            </div>
          ) : (
            <p className="text-sm text-[#666] leading-relaxed">{portfolio?.description}</p>
          )}
        </GlassCard>
      )}
      {!portfolio?.description && !editStrategy && (
        <button
          onClick={() => { setStrategyText(''); setEditStrategy(true); }}
          className="text-sm text-[#007AFF] hover:opacity-70 transition-opacity flex items-center gap-1"
        >
          <Pencil size={14} /> Добавить стратегию
        </button>
      )}

      {/* Positions table */}
      <GlassCard noHover padding="p-0">
        <div className="px-5 py-4 flex items-center justify-between border-b border-white/30">
          <h2 className="text-lg font-semibold text-[#1A1A1A]">Позиции</h2>
          <div className="flex items-center gap-3">
            <div className="relative">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#999]" />
              <input className="glass-input pl-8 pr-3 py-2 rounded-[10px] text-sm w-44" placeholder="Поиск..." value={filter} onChange={(e) => setFilter(e.target.value)} />
            </div>
            <button onClick={exportCsv} className="flex items-center gap-1.5 px-3 py-2 glass-button rounded-[10px] text-sm font-medium">
              <Download size={14} /> CSV
            </button>
          </div>
        </div>

        {sortedPositions.length === 0 ? (
          <div className="px-5 py-12 text-center text-[#666] text-sm">
            {filter ? 'Нет позиций по фильтру.' : 'Позиций нет. Добавьте первую позицию.'}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-white/20">
                  <ColHeader label="Тикер" field="ticker" {...colProps} />
                  <ColHeader label="Название" field="name" {...colProps} />
                  <ColHeader label="Кол-во" field="quantity" {...colProps} />
                  <ColHeader label="Ср.цена" field="avg_cost" {...colProps} />
                  <ColHeader label="Тек.цена" field="current_price" {...colProps} />
                  <ColHeader label="Стоимость" field="position_value" {...colProps} />
                  <ColHeader label="P&L ₽" field="pnl" {...colProps} />
                  <ColHeader label="P&L %" field="pnl_percent" {...colProps} />
                  <ColHeader label="Вес" field="weight" {...colProps} />
                  <th className="px-4 py-3 w-10" />
                </tr>
              </thead>
              <tbody>
                {sortedPositions.map((p) => (
                  <tr key={p.instrument_uid} className="border-b border-white/10 hover:bg-white/20 transition-colors group">
                    <td className="px-4 py-3 text-sm font-semibold">
                      <button
                        onClick={() => navigate(`/instruments?q=${encodeURIComponent(p.ticker || p.instrument_uid)}`)}
                        className="text-[#007AFF] hover:underline"
                      >
                        {p.ticker || '—'}
                      </button>
                    </td>
                    <td className="px-4 py-3 text-sm text-[#1A1A1A] max-w-[150px] truncate" title={p.name}>{p.name}</td>
                    <td className="px-4 py-3 text-sm text-[#666]">{p.quantity}</td>
                    <td className="px-4 py-3 text-sm text-[#666]">{formatRub(p.avg_cost)}</td>
                    <td className="px-4 py-3 text-sm font-medium text-[#1A1A1A]">{formatRub(p.current_price)}</td>
                    <td className="px-4 py-3 text-sm font-medium text-[#1A1A1A]">{formatRub(p.position_value)}</td>
                    <td className="px-4 py-3"><PnlCell value={p.pnl} /></td>
                    <td className="px-4 py-3"><PnlCell value={p.pnl_percent} isPercent /></td>
                    <td className="px-4 py-3 text-sm text-[#666]">{p.weight.toFixed(1)}%</td>
                    <td className="px-4 py-3">
                      <button onClick={() => setDeletePos(p)} className="opacity-0 group-hover:opacity-100 p-1 rounded-lg hover:bg-[#FF3B30]/10 text-[#FF3B30] transition-all">
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="border-t border-white/30 bg-white/10">
                  <td colSpan={5} className="px-4 py-3 text-sm font-semibold text-[#666]">Итого</td>
                  <td className="px-4 py-3 text-sm font-bold text-[#1A1A1A]">{analytics && formatRub(analytics.total_value)}</td>
                  <td className="px-4 py-3">{analytics && <PnlCell value={analytics.total_pnl} />}</td>
                  <td className="px-4 py-3">{analytics && <PnlCell value={analytics.total_pnl_percent} isPercent />}</td>
                  <td className="px-4 py-3 text-sm text-[#666]">100%</td>
                  <td />
                </tr>
              </tfoot>
            </table>
          </div>
        )}
      </GlassCard>

      {/* Allocation charts */}
      {(byTypeData.length > 0 || bySectorData.length > 0) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {byTypeData.length > 0 && (
            <GlassCard noHover>
              <h3 className="text-base font-semibold text-[#1A1A1A] mb-4">По типу инструментов</h3>
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie data={byTypeData} cx="50%" cy="50%" outerRadius={75} dataKey="value">
                    {byTypeData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Pie>
                  <RCTooltip formatter={(v: number) => [`${v}%`, '']} contentStyle={{ background: 'rgba(255,255,255,0.9)', borderRadius: 12, border: '1px solid rgba(0,0,0,0.08)' }} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </GlassCard>
          )}
          {bySectorData.length > 0 && (
            <GlassCard noHover>
              <h3 className="text-base font-semibold text-[#1A1A1A] mb-4">По секторам</h3>
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie data={bySectorData} cx="50%" cy="50%" outerRadius={75} dataKey="value">
                    {bySectorData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Pie>
                  <RCTooltip formatter={(v: number) => [`${v}%`, '']} contentStyle={{ background: 'rgba(255,255,255,0.9)', borderRadius: 12, border: '1px solid rgba(0,0,0,0.08)' }} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </GlassCard>
          )}
        </div>
      )}

      {/* AI Analysis */}
      <GlassCard noHover>
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-[#1A1A1A]">AI Анализ портфеля</h3>
            <p className="text-sm text-[#666] mt-0.5">Откроет новую сессию в AI агенте с анализом этого портфеля</p>
          </div>
          <button
            onClick={runAi}
            disabled={aiLoading}
            className="flex items-center gap-2 px-4 py-2.5 bg-[#007AFF] text-white rounded-[12px] text-sm font-semibold hover:bg-[#0066DD] transition-colors disabled:opacity-60"
          >
            <Bot size={16} />
            {aiLoading ? 'Создаю сессию...' : 'Анализировать'}
          </button>
        </div>
      </GlassCard>

      {/* Modals */}
      <AddPositionModal
        isOpen={addPosOpen}
        onClose={() => setAddPosOpen(false)}
        onSubmit={(d) => addMutation.mutate(d)}
        isLoading={addMutation.isPending}
      />
      <ConfirmDialog
        isOpen={!!deletePos}
        onClose={() => setDeletePos(null)}
        onConfirm={() => {
          if (!deletePos) return;
          const pid = findPosId(deletePos.instrument_uid);
          if (pid) deleteMutation.mutate(pid);
        }}
        title="Удалить позицию"
        message={`Удалить позицию "${deletePos?.ticker || deletePos?.name}"?`}
        confirmLabel="Удалить"
        danger
        isLoading={deleteMutation.isPending}
      />
    </div>
  );
};
