import React, { useState, useMemo, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft, Plus, Search, Download, Bot, RefreshCw,
  TrendingUp, TrendingDown, Wallet, BarChart2, Trash2, Pencil,
  ShieldAlert, ChevronDown, ChevronUp, AlertTriangle,
} from 'lucide-react';
import {
  PieChart, Pie, Cell, Tooltip as RCTooltip, ResponsiveContainer, Legend,
  ScatterChart, Scatter, XAxis, YAxis, ZAxis, CartesianGrid,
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
import { useAuthStore } from '../store/auth.store';
import { formatRub, formatPercent, fmtTs } from '../utils/formatters';
import type { PositionAnalytics, PositionCreate, FullRiskMetrics, FrontierPoint } from '../types';

// ── Color interpolation for correlation heatmap ──────────────────────────────
function corrColor(v: number): string {
  // -1 → red, 0 → white, +1 → blue
  if (v >= 0) {
    const t = v;
    const r = Math.round(255 * (1 - t * 0.6));
    const g = Math.round(255 * (1 - t * 0.5));
    const b = 255;
    return `rgb(${r},${g},${b})`;
  } else {
    const t = -v;
    const r = 255;
    const g = Math.round(255 * (1 - t * 0.5));
    const b = Math.round(255 * (1 - t * 0.6));
    return `rgb(${r},${g},${b})`;
  }
}

// ── Metric card ───────────────────────────────────────────────────────────────
const MetricCard: React.FC<{
  label: string;
  value: string | null;
  sub?: string;
  color?: string;
  warn?: boolean;
}> = ({ label, value, sub, color, warn }) => (
  <div className="bg-white/50 rounded-[14px] p-4 flex flex-col gap-1 border border-white/40">
    <p className="text-xs text-[#666] font-medium">{label}</p>
    {value !== null ? (
      <p className={`text-xl font-bold ${warn ? 'text-[#FF9500]' : color ?? 'text-[#1A1A1A]'}`}>{value}</p>
    ) : (
      <p className="text-xl font-bold text-[#BBB]">—</p>
    )}
    {sub && <p className="text-[10px] text-[#999]">{sub}</p>}
  </div>
);

// ── Risk Analysis section ─────────────────────────────────────────────────────
const RiskAnalysisSection: React.FC<{ portfolioId: number }> = ({ portfolioId }) => {
  const qcRisk = useQueryClient();
  const [open, setOpen] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const { data, isLoading, isFetching, isError } = useQuery<FullRiskMetrics>({
    queryKey: ['risk-full', portfolioId],
    queryFn: () => portfoliosApi.getFullRisk(portfolioId),
    enabled: open,
    staleTime: 3_600_000, // 1 h client-side
  });

  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await portfoliosApi.getFullRisk(portfolioId, true); // bust server cache
      await qcRisk.invalidateQueries({ queryKey: ['risk-full', portfolioId] });
    } finally {
      setRefreshing(false);
    }
  }, [portfolioId, qcRisk]);

  const fmt = (v: number | null | undefined, decimals = 2, suffix = '') =>
    v == null ? null : `${v.toFixed(decimals)}${suffix}`;


  // Prepare frontier chart data
  const frontierData = useMemo(() => {
    if (!data?.frontier_points?.length) return [];
    return data.frontier_points.map(p => ({ x: p.risk, y: p.ret, sharpe: p.sharpe }));
  }, [data?.frontier_points]);

  const currentData = useMemo(() => {
    if (!data?.current_point) return [];
    const cp = data.current_point;
    return [{ x: cp.risk, y: cp.ret, sharpe: cp.sharpe }];
  }, [data?.current_point]);

  const bestSharpeData = useMemo(() => {
    if (!data?.best_sharpe_point) return [];
    const bp = data.best_sharpe_point;
    return [{ x: bp.risk, y: bp.ret, sharpe: bp.sharpe }];
  }, [data?.best_sharpe_point]);

  return (
    <GlassCard noHover padding="p-0">
      {/* Header — always visible */}
      <button
        onClick={() => setOpen(v => !v)}
        className="w-full flex items-center justify-between px-5 py-4 hover:bg-white/20 transition-colors rounded-[20px]"
      >
        <div className="flex items-center gap-3">
          <ShieldAlert size={20} className="text-[#FF9500]" />
          <div className="text-left">
            <p className="text-base font-semibold text-[#1A1A1A]">Риск-анализ портфеля</p>
            <p className="text-xs text-[#666]">Beta, VaR, CVaR, Sharpe, Sortino, корреляция, эффективная граница</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {data && (
            <div className="flex items-center gap-2">
              {data.cached && (
                <span className="text-xs text-[#FF9500] bg-[#FF9500]/10 px-2 py-0.5 rounded-full font-medium">КЭШ</span>
              )}
              <div className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#34C759] flex-shrink-0" />
                <span className="text-[11px] text-[#555] whitespace-nowrap">
                  актуально на {fmtTs(new Date(data.calculated_at))}
                </span>
              </div>
            </div>
          )}
          {open ? <ChevronUp size={18} className="text-[#999]" /> : <ChevronDown size={18} className="text-[#999]" />}
        </div>
      </button>

      {/* Body */}
      {open && (
        <div className="px-5 pb-5 space-y-5 border-t border-white/20">
          {(isLoading || isFetching || refreshing) && !data ? (
            <div className="py-12 flex flex-col items-center gap-3">
              <Spinner />
              <p className="text-sm text-[#888]">Загрузка исторических данных и расчёт метрик…</p>
              <p className="text-xs text-[#AAA]">Это может занять 30–60 секунд</p>
            </div>
          ) : isError ? (
            <div className="py-8 text-center text-sm text-[#FF3B30]">Ошибка загрузки риск-метрик</div>
          ) : data ? (
            <>
              {/* Refresh button */}
              <div className="flex items-center justify-between pt-2">
                <p className="text-xs text-[#999]">
                  Данные за {data.data_days} торговых дней · ставка ЦБ {((data.risk_free_rate ?? 0.21) * 100).toFixed(1)}% годовых
                </p>
                <button
                  onClick={handleRefresh}
                  disabled={refreshing}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-xs glass-button rounded-[10px] disabled:opacity-50"
                >
                  <RefreshCw size={12} className={refreshing ? 'animate-spin' : ''} />
                  Пересчитать
                </button>
              </div>

              {/* Key metrics grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <MetricCard
                  label="Beta (β)"
                  value={fmt(data.portfolio_beta, 3)}
                  sub={data.portfolio_beta == null ? undefined : data.portfolio_beta > 1.5 ? 'Высокая агрессивность' : data.portfolio_beta > 1 ? 'Выше рынка' : 'Ниже рынка'}
                  warn={data.portfolio_beta != null && data.portfolio_beta > 1.5}
                />
                <MetricCard
                  label="Sharpe Ratio"
                  value={fmt(data.sharpe_ratio, 3)}
                  sub="Доходность / риск"
                  color={data.sharpe_ratio != null ? (data.sharpe_ratio > 1 ? '#34C759' : data.sharpe_ratio > 0 ? '#FF9500' : '#FF3B30') : undefined}
                />
                <MetricCard
                  label="Sortino Ratio"
                  value={fmt(data.sortino_ratio, 3)}
                  sub="Доходность / downside риск"
                  color={data.sortino_ratio != null ? (data.sortino_ratio > 1 ? '#34C759' : data.sortino_ratio > 0 ? '#FF9500' : '#FF3B30') : undefined}
                />
                <MetricCard
                  label="Max Drawdown"
                  value={fmt(data.max_drawdown, 2, '%')}
                  sub="Макс. просадка"
                  color="#FF3B30"
                />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <MetricCard label="VaR 95% (ист.)" value={fmt(data.var_95, 2, '%')} sub="Однодневный убыток" color="#FF9500" />
                <MetricCard label="VaR 99% (ист.)" value={fmt(data.var_99, 2, '%')} sub="Однодневный убыток" color="#FF3B30" />
                <MetricCard label="VaR 95% (норм.)" value={fmt(data.var_parametric_95, 2, '%')} sub="Параметрический" color="#FF9500" />
                <MetricCard label="CVaR / ES 95%" value={fmt(data.cvar_95, 2, '%')} sub="Ожидаемый дефицит" color="#FF3B30" />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <MetricCard
                  label="Годовая доходность"
                  value={fmt(data.annual_return, 2, '%')}
                  color={data.annual_return != null ? (data.annual_return >= 0 ? '#34C759' : '#FF3B30') : undefined}
                />
                <MetricCard label="Годовая волатильность" value={fmt(data.annual_volatility, 2, '%')} color="#5856D6" />
              </div>

              {/* Concentration risk */}
              {data.concentration.length > 0 && (
                <div>
                  <h4 className="text-sm font-semibold text-[#1A1A1A] mb-2 flex items-center gap-2">
                    Концентрационный риск
                    {data.concentration.some(c => c.warning) && (
                      <span className="flex items-center gap-1 text-[10px] text-[#FF9500] bg-[#FF9500]/10 px-2 py-0.5 rounded-full">
                        <AlertTriangle size={10} /> Превышен лимит 15%
                      </span>
                    )}
                  </h4>
                  <div className="space-y-1.5">
                    {data.concentration.slice(0, 8).map((c) => (
                      <div key={c.ticker} className="flex items-center gap-3">
                        <span className={`text-xs font-semibold w-16 flex-shrink-0 ${c.warning ? 'text-[#FF9500]' : 'text-[#1A1A1A]'}`}>
                          {c.ticker}
                        </span>
                        <div className="flex-1 h-2 bg-white/40 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all ${c.warning ? 'bg-[#FF9500]' : 'bg-[#007AFF]'}`}
                            style={{ width: `${Math.min(100, c.weight)}%` }}
                          />
                        </div>
                        <span className={`text-xs w-12 text-right flex-shrink-0 ${c.warning ? 'text-[#FF9500] font-semibold' : 'text-[#666]'}`}>
                          {c.weight.toFixed(1)}%
                        </span>
                        {c.warning && <AlertTriangle size={12} className="text-[#FF9500] flex-shrink-0" />}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Correlation matrix */}
              {data.correlation && data.correlation.tickers.length >= 2 && (
                <div>
                  <h4 className="text-sm font-semibold text-[#1A1A1A] mb-2">Корреляционная матрица</h4>
                  <div className="overflow-x-auto">
                    <table className="text-xs border-collapse">
                      <thead>
                        <tr>
                          <th className="w-14" />
                          {data.correlation.tickers.map(t => (
                            <th key={t} className="px-1 py-1 text-center font-semibold text-[#666] w-14">{t}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {data.correlation.matrix.map((row, i) => (
                          <tr key={data.correlation!.tickers[i]}>
                            <td className="px-1 py-1 text-right font-semibold text-[#666] pr-2">
                              {data.correlation!.tickers[i]}
                            </td>
                            {row.map((val, j) => (
                              <td
                                key={j}
                                className="px-1 py-1 text-center w-14 h-8 rounded"
                                style={{ background: corrColor(val) }}
                                title={`${data.correlation!.tickers[i]} × ${data.correlation!.tickers[j]}: ${val}`}
                              >
                                <span className="text-[10px] font-medium" style={{ color: Math.abs(val) > 0.6 ? '#fff' : '#333' }}>
                                  {val.toFixed(2)}
                                </span>
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <p className="text-[10px] text-[#AAA] mt-1">
                    Синий = положительная корреляция, красный = отрицательная. Чем ниже корреляция — тем лучше диверсификация.
                  </p>
                </div>
              )}

              {/* Efficient Frontier */}
              {frontierData.length > 0 && (
                <div>
                  <h4 className="text-sm font-semibold text-[#1A1A1A] mb-1">Эффективная граница Марковица</h4>
                  <p className="text-xs text-[#888] mb-3">
                    500 случайных портфелей из текущих активов (Монте-Карло).
                    {' '}<span className="inline-flex items-center gap-1"><span className="inline-block w-2.5 h-2.5 rounded-full bg-[#FF9500]" /> ваш портфель</span>
                    {bestSharpeData.length > 0 && <>{' · '}<span className="inline-flex items-center gap-1"><span className="inline-block w-2.5 h-2.5 rounded-full bg-[#34C759]" /> макс. Sharpe</span></>}
                  </p>
                  <ResponsiveContainer width="100%" height={280}>
                    <ScatterChart margin={{ top: 10, right: 20, bottom: 28, left: 10 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.06)" />
                      <XAxis
                        dataKey="x"
                        type="number"
                        name="Риск"
                        unit="%"
                        tick={{ fontSize: 10, fill: '#999' }}
                        label={{ value: 'Волатильность (годовая, %)', position: 'insideBottom', offset: -14, fontSize: 10, fill: '#999' }}
                      />
                      <YAxis
                        dataKey="y"
                        type="number"
                        name="Доходность"
                        unit="%"
                        tick={{ fontSize: 10, fill: '#999' }}
                        label={{ value: 'Доходность (годовая, %)', angle: -90, position: 'insideLeft', fontSize: 10, fill: '#999' }}
                      />
                      <ZAxis range={[12, 12]} />
                      <RCTooltip
                        cursor={{ strokeDasharray: '3 3' }}
                        contentStyle={{ background: 'rgba(255,255,255,0.95)', borderRadius: 10, border: '1px solid rgba(0,0,0,0.08)', fontSize: 11 }}
                        formatter={(v: number, name: string) => [
                          `${(v as number).toFixed(2)}%`,
                          name === 'x' ? 'Волатильность' : 'Доходность',
                        ]}
                      />
                      {/* Random portfolios — grey semi-transparent */}
                      <Scatter name="Портфели" data={frontierData} fill="#8E8E93" fillOpacity={0.22} />
                      {/* Max Sharpe — green */}
                      {bestSharpeData.length > 0 && (
                        <Scatter
                          name="Макс. Sharpe"
                          data={bestSharpeData}
                          shape={(props: any) => {
                            const { cx, cy } = props;
                            return <circle cx={cx} cy={cy} r={8} fill="#34C759" stroke="#fff" strokeWidth={2} />;
                          }}
                        />
                      )}
                      {/* Current portfolio — orange */}
                      <Scatter
                        name="Текущий портфель"
                        data={currentData}
                        shape={(props: any) => {
                          const { cx, cy } = props;
                          return <circle cx={cx} cy={cy} r={10} fill="#FF9500" stroke="#fff" strokeWidth={2.5} />;
                        }}
                      />
                    </ScatterChart>
                  </ResponsiveContainer>

                  {/* Current portfolio metrics — prominent card */}
                  {data.current_point && (
                    <div className="mt-3 grid grid-cols-3 gap-3">
                      <div className="bg-white/50 rounded-[14px] p-3 border border-[#FF9500]/30 text-center">
                        <p className="text-[10px] text-[#999] mb-0.5">Доходность</p>
                        <p className={`text-lg font-bold ${data.current_point.ret >= 0 ? 'text-[#34C759]' : 'text-[#FF3B30]'}`}>
                          {data.current_point.ret >= 0 ? '+' : ''}{data.current_point.ret.toFixed(1)}%
                        </p>
                        <p className="text-[10px] text-[#BBB]">годовая</p>
                      </div>
                      <div className="bg-white/50 rounded-[14px] p-3 border border-[#FF9500]/30 text-center">
                        <p className="text-[10px] text-[#999] mb-0.5">Волатильность</p>
                        <p className="text-lg font-bold text-[#5856D6]">{data.current_point.risk.toFixed(1)}%</p>
                        <p className="text-[10px] text-[#BBB]">годовая</p>
                      </div>
                      <div className="bg-white/50 rounded-[14px] p-3 border border-[#FF9500]/30 text-center">
                        <p className="text-[10px] text-[#999] mb-0.5">Sharpe</p>
                        <p className={`text-lg font-bold ${data.current_point.sharpe > 1 ? 'text-[#34C759]' : data.current_point.sharpe > 0 ? 'text-[#FF9500]' : 'text-[#FF3B30]'}`}>
                          {data.current_point.sharpe.toFixed(2)}
                        </p>
                        <p className="text-[10px] text-[#BBB]">ваш портфель</p>
                      </div>
                    </div>
                  )}

                  {/* Best Sharpe comparison */}
                  {data.best_sharpe_point && data.current_point && (
                    <p className="text-[11px] text-[#888] mt-2">
                      <span className="text-[#34C759] font-semibold">Оптимум по Sharpe:</span>{' '}
                      доходность {data.best_sharpe_point.ret.toFixed(1)}% · волатильность {data.best_sharpe_point.risk.toFixed(1)}% · Sharpe {data.best_sharpe_point.sharpe.toFixed(2)}
                    </p>
                  )}
                </div>
              )}
            </>
          ) : null}
        </div>
      )}
    </GlassCard>
  );
};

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
  const [loadingPrice, setLoadingPrice] = useState(false);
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

  const pick = async (item: { uid: string; ticker: string; name: string }) => {
    setSelected(item);
    setResults([]);
    setLoadingPrice(true);
    try {
      const priceData = await instrumentsApi.getPrice(item.uid);
      if (priceData?.price && priceData.price > 0) {
        setCost(String(priceData.price));
      }
    } catch {
      // price fetch failed — leave field empty for manual input
    } finally {
      setLoadingPrice(false);
    }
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
    setQty(''); setCost(''); setError(''); setLoadingPrice(false);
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
            <label className="block text-sm font-medium text-[#666] mb-1.5">
              Ср. цена (₽) *
              {loadingPrice && (
                <span className="ml-2 text-[#007AFF] text-xs font-normal">загрузка цены...</span>
              )}
              {!loadingPrice && cost && selected && (
                <span className="ml-2 text-[#34C759] text-xs font-normal">рыночная</span>
              )}
            </label>
            <input
              type="number" min="0.01" step="0.01"
              className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm"
              value={cost}
              onChange={(e) => setCost(e.target.value)}
              placeholder={loadingPrice ? 'Загрузка...' : '250.50'}
              disabled={loadingPrice}
            />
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
  const { user } = useAuthStore();
  const isAdmin = user?.role === 'admin';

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

  const [refreshing, setRefreshing] = useState(false);

  const { data: analytics, isLoading: analyticsLoading, refetch } = useQuery({
    queryKey: ['analytics', portfolioId],
    queryFn: () => portfoliosApi.getAnalytics(portfolioId),
    staleTime: 120_000,
  });

  const handleForceRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await portfoliosApi.getAnalytics(portfolioId, true); // bust Redis cache
      qc.removeQueries({ queryKey: ['analytics', portfolioId] });
      await refetch();
    } finally {
      setRefreshing(false);
    }
  }, [portfolioId, qc, refetch]);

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
            {analytics && (
              <div className="flex items-center gap-2">
                {analytics.cached && (
                  <span className="text-xs text-[#FF9500] bg-[#FF9500]/10 px-2 py-0.5 rounded-full font-medium">КЭШ</span>
                )}
                {analytics.calculated_at && (
                  <div className="flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#34C759]" />
                    <span className="text-[11px] text-[#555]">актуально на {fmtTs(new Date(analytics.calculated_at))}</span>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
        <button
          onClick={handleForceRefresh}
          disabled={refreshing}
          className="p-2 rounded-[12px] bg-white/40 hover:bg-white/60 transition-colors disabled:opacity-50"
          title="Обновить (сброс кэша)"
        >
          <RefreshCw size={18} className={`text-[#666] ${refreshing ? 'animate-spin' : ''}`} />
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
            {isAdmin && !editStrategy && (
              <div className="flex items-center gap-1">
                <button
                  onClick={() => { setStrategyText(portfolio?.description ?? ''); setEditStrategy(true); }}
                  className="p-1.5 rounded-lg hover:bg-[#007AFF]/10 text-[#007AFF]"
                  title="Редактировать"
                >
                  <Pencil size={14} />
                </button>
                <button
                  onClick={() => updatePortfolioMutation.mutate(null)}
                  disabled={updatePortfolioMutation.isPending}
                  className="p-1.5 rounded-lg hover:bg-[#FF3B30]/10 text-[#FF3B30] disabled:opacity-40"
                  title="Удалить заметку"
                >
                  <Trash2 size={14} />
                </button>
              </div>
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
                  onClick={() => updatePortfolioMutation.mutate(null)}
                  disabled={updatePortfolioMutation.isPending}
                  className="px-3 py-1.5 text-sm rounded-xl bg-[#FF3B30]/10 text-[#FF3B30] font-medium disabled:opacity-60"
                >
                  Удалить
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
      {isAdmin && !portfolio?.description && !editStrategy && (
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
                  <RCTooltip formatter={(v: number, name: string) => [`${Number(v).toFixed(1)}%`, name]} contentStyle={{ background: 'rgba(255,255,255,0.95)', borderRadius: 12, border: '1px solid rgba(0,0,0,0.08)', fontSize: 12 }} />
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
                  <RCTooltip formatter={(v: number, name: string) => [`${Number(v).toFixed(1)}%`, name]} contentStyle={{ background: 'rgba(255,255,255,0.95)', borderRadius: 12, border: '1px solid rgba(0,0,0,0.08)', fontSize: 12 }} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </GlassCard>
          )}
        </div>
      )}

      {/* Risk Analysis */}
      <RiskAnalysisSection portfolioId={portfolioId} />

      {/* AI Analysis */}
      <GlassCard noHover>
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-[#1A1A1A]">ИИ Анализ портфеля</h3>
            <p className="text-sm text-[#666] mt-0.5">Откроет новую сессию в ИИ агенте с анализом этого портфеля</p>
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
