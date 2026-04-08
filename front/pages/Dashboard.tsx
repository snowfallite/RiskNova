import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import {
  Wallet, Users, Briefcase, TrendingUp, TrendingDown,
  ArrowUpRight, RefreshCw, Bot,
} from 'lucide-react';
import {
  AreaChart, Area, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import { GlassCard } from '../components/GlassCard';
import { Spinner } from '../components/ui/Spinner';
import { RiskBadge } from '../components/ui/Badge';
import { portfoliosApi } from '../api/portfolios.api';
import { dashboardApi } from '../api/dashboard.api';
import type { MarketSymbol } from '../api/dashboard.api';
import { useAuthStore } from '../store/auth.store';
import { formatRub, fmtTs } from '../utils/formatters';

interface StatCardProps {
  title: string;
  value: string;
  change?: string;
  positive?: boolean;
  icon: React.ElementType;
  color: string;
  onClick?: () => void;
  loading?: boolean;
}

const StatCard: React.FC<StatCardProps> = ({
  title, value, change, positive, icon: Icon, color, onClick, loading,
}) => (
  <GlassCard noHover={!onClick} onClick={onClick} className="relative overflow-hidden">
    <div className="flex justify-between items-start">
      <div>
        <p className="text-sm text-[#666666] font-medium mb-1">{title}</p>
        {loading ? (
          <div className="h-8 flex items-center"><Spinner size="sm" /></div>
        ) : (
          <h3 className="text-2xl font-bold text-[#1A1A1A]">{value}</h3>
        )}
        {change !== undefined && (
          <p className={`flex items-center gap-1 text-sm mt-1 font-medium ${positive ? 'text-[#34C759]' : 'text-[#FF3B30]'}`}>
            {positive ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
            {change}
          </p>
        )}
      </div>
      <div className="w-11 h-11 rounded-[14px] flex items-center justify-center" style={{ background: `${color}20` }}>
        <Icon size={22} style={{ color }} />
      </div>
    </div>
  </GlassCard>
);

// Custom tooltip for charts
const ChartTooltip: React.FC<{ active?: boolean; payload?: any[]; label?: string; formatter?: (v: number) => string }> = ({
  active, payload, label, formatter,
}) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white/95 border border-white/30 rounded-[12px] px-3 py-2 shadow-lg text-sm">
      <p className="text-[#666] text-xs mb-1">{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }} className="font-semibold">
          {formatter ? formatter(p.value) : p.value}
        </p>
      ))}
    </div>
  );
};


type Period = 30 | 90 | 180 | 365;
type ImoexPeriod = Period;

const PERIOD_LABELS: Record<Period, string> = { 30: '1м', 90: '3м', 180: '6м', 365: '1г' };

const MARKET_SYMBOLS: Array<{
  symbol: MarketSymbol;
  color: string;
  unit?: string;
}> = [
  { symbol: 'RGBI',       color: '#5856D6' },
  { symbol: 'GLDRUB_TOM', color: '#FF9500', unit: '₽' },
  { symbol: 'BRENT',      color: '#34C759', unit: '$' },
  { symbol: 'NG',         color: '#FF3B30', unit: '$' },
];

// ── Reusable market line chart ───────────────────────────────────────────────
const MarketChart: React.FC<{ symbol: MarketSymbol; color: string; unit?: string; onFetch?: () => void }> = ({
  symbol, color, unit = '', onFetch,
}) => {
  const [days, setDays] = useState<Period>(90);

  const { data, isLoading, isFetching, refetch } = useQuery({
    queryKey: ['dashboard-market', symbol, days],
    queryFn: () => dashboardApi.getMarket(symbol, days),
    staleTime: 300_000,
    retry: 1,
  });

  React.useEffect(() => {
    if (data) onFetch?.();
  }, [data]);

  const candles = data?.candles ?? [];
  const first = candles[0]?.close ?? null;
  const last = candles[candles.length - 1]?.close ?? null;
  const change = first && last ? ((last - first) / first) * 100 : null;
  const positive = change === null || change >= 0;
  const lineColor = positive ? color : '#FF3B30';

  const fmtVal = (v: number) =>
    unit === '₽'
      ? `₽${v.toLocaleString('ru-RU', { maximumFractionDigits: 2 })}`
      : unit === '$'
      ? `$${v.toLocaleString('en-US', { maximumFractionDigits: 2 })}`
      : v.toLocaleString('ru-RU', { maximumFractionDigits: 2 });

  return (
    <GlassCard noHover>
      <div className="flex items-center justify-between mb-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-[#1A1A1A]">{data?.label ?? symbol}</h2>
            {change !== null && (
              <span className={`text-xs font-semibold px-1.5 py-0.5 rounded-md ${positive ? 'bg-[#34C759]/15 text-[#34C759]' : 'bg-[#FF3B30]/15 text-[#FF3B30]'}`}>
                {positive ? '+' : ''}{change.toFixed(2)}%
              </span>
            )}
          </div>
          <p className="text-xs text-[#999] mt-0.5">{data?.desc ?? ''}</p>
        </div>
        <div className="flex items-center gap-1">
          {([30, 90, 180, 365] as Period[]).map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`text-xs px-2 py-1 rounded-lg transition-colors ${days === d ? 'bg-[#007AFF] text-white' : 'text-[#666] hover:bg-black/5'}`}
            >
              {PERIOD_LABELS[d]}
            </button>
          ))}
          <button
            onClick={() => refetch()}
            className="p-1.5 rounded-lg hover:bg-black/5 transition-colors ml-0.5"
            title="Обновить"
          >
            <RefreshCw size={13} className={`text-[#666] ${isFetching ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      <div className="flex items-baseline gap-3 mb-2">
        {last !== null && (
          <p className="text-xl font-bold text-[#1A1A1A]">{fmtVal(last)}</p>
        )}
      </div>

      {isLoading ? (
        <div className="h-[150px] flex items-center justify-center"><Spinner size="sm" /></div>
      ) : candles.length === 0 ? (
        <div className="h-[150px] flex items-center justify-center text-xs text-[#999]">Нет данных</div>
      ) : (
        <ResponsiveContainer width="100%" height={150}>
          <LineChart data={candles} margin={{ top: 4, right: 4, bottom: 4, left: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.05)" />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 9, fill: '#999' }}
              axisLine={false}
              tickLine={false}
              interval={Math.floor(candles.length / 4)}
              tickFormatter={(v: string) => {
                const d = new Date(v);
                return `${d.getDate()}.${String(d.getMonth() + 1).padStart(2, '0')}`;
              }}
            />
            <YAxis
              tick={{ fontSize: 9, fill: '#999' }}
              axisLine={false}
              tickLine={false}
              domain={['auto', 'auto']}
              width={52}
              tickFormatter={(v: number) => fmtVal(v)}
            />
            <Tooltip
              content={({ active, payload, label }) => {
                if (!active || !payload?.length) return null;
                const raw = payload[0]?.payload;
                return (
                  <div className="bg-white/95 border border-white/30 rounded-[10px] px-3 py-2 shadow-lg text-xs">
                    <p className="text-[#999] mb-0.5">{label}</p>
                    <p className="font-bold text-[#1A1A1A]">{fmtVal(payload[0].value as number)}</p>
                    {raw?.change_pct != null && (
                      <p className={raw.change_pct >= 0 ? 'text-[#34C759]' : 'text-[#FF3B30]'}>
                        {raw.change_pct >= 0 ? '+' : ''}{raw.change_pct}%
                      </p>
                    )}
                  </div>
                );
              }}
            />
            <Line
              type="monotone"
              dataKey="close"
              stroke={lineColor}
              strokeWidth={1.8}
              dot={false}
              activeDot={{ r: 3, strokeWidth: 0 }}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </GlassCard>
  );
};

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const [imoexDays, setImoexDays] = useState<ImoexPeriod>(90);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const touch = () => setLastUpdated(new Date());

  // Dashboard stats
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: () => dashboardApi.getStats(),
    staleTime: 60_000,
  });
  useEffect(() => { if (stats) touch(); }, [stats]);

  // AUM history
  const { data: aumData, isLoading: aumLoading, isFetching: aumFetching, refetch: refetchAum } = useQuery({
    queryKey: ['dashboard-aum-history'],
    queryFn: () => dashboardApi.getAumHistory(),
    staleTime: 60_000,
  });
  useEffect(() => { if (aumData) touch(); }, [aumData]);

  // IMOEX candles
  const { data: imoexData, isLoading: imoexLoading, isFetching: imoexFetching, refetch: refetchImoex } = useQuery({
    queryKey: ['dashboard-imoex', imoexDays],
    queryFn: () => dashboardApi.getImoex(imoexDays),
    staleTime: 300_000,
  });
  useEffect(() => { if (imoexData) touch(); }, [imoexData]);

  // Recent portfolios
  const { data: portfoliosData } = useQuery({
    queryKey: ['portfolios', 'summary'],
    queryFn: () => portfoliosApi.list(undefined, 1, 5),
    staleTime: 60_000,
  });

  const recentPortfolios = portfoliosData?.items ?? [];
  const aumHistory = aumData?.history ?? [];
  const imoexCandles = imoexData?.candles ?? [];

  // IMOEX change stats
  const imoexFirst = imoexCandles[0]?.close ?? null;
  const imoexLast = imoexCandles[imoexCandles.length - 1]?.close ?? null;
  const imoexChange = imoexFirst && imoexLast
    ? ((imoexLast - imoexFirst) / imoexFirst) * 100
    : null;
  const imoexPositive = imoexChange !== null ? imoexChange >= 0 : true;

  return (
    <div className="p-8 space-y-6 animate-fade-in">
      <header className="mb-2">
        <h1 className="text-3xl font-bold text-[#1A1A1A]">
          Добрый день, {user?.full_name?.split(' ')[0] ?? 'аналитик'}
        </h1>
        <p className="text-[#666666] mt-1">Обзор аналитической платформы RiskNova</p>
      </header>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard
          title="Клиенты"
          value={String(stats?.clients ?? '—')}
          icon={Users}
          color="#007AFF"
          loading={statsLoading}
          onClick={() => navigate('/clients')}
        />
        <StatCard
          title="Портфели"
          value={String(stats?.portfolios ?? '—')}
          icon={Briefcase}
          color="#34C759"
          loading={statsLoading}
          onClick={() => navigate('/portfolios')}
        />
        <StatCard
          title="Активов под управлением"
          value={stats ? formatRub(stats.aum) : '—'}
          icon={Wallet}
          color="#FF9500"
          loading={statsLoading}
        />
        <StatCard
          title="ИИ Сессий"
          value={String(stats?.ai_sessions ?? '—')}
          icon={Bot}
          color="#5856D6"
          loading={statsLoading}
          onClick={() => navigate('/ai')}
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* AUM History */}
        <GlassCard noHover>
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-lg font-semibold text-[#1A1A1A]">Динамика AUM</h2>
              <p className="text-xs text-[#999] mt-0.5">По цене входа, накопленным итогом</p>
            </div>
            <button
              onClick={() => refetchAum()}
              className="p-1.5 rounded-lg hover:bg-black/5 transition-colors"
              title="Обновить"
            >
              <RefreshCw size={15} className={`text-[#666] ${aumFetching ? 'animate-spin' : ''}`} />
            </button>
          </div>

          {aumLoading ? (
            <div className="h-[200px] flex items-center justify-center"><Spinner size="md" /></div>
          ) : aumHistory.length === 0 ? (
            <div className="h-[200px] flex items-center justify-center text-sm text-[#999]">
              Нет данных (добавьте портфели)
            </div>
          ) : aumHistory.length === 1 ? (
            <div className="h-[200px] flex flex-col items-center justify-center gap-2">
              <p className="text-2xl font-bold text-[#1A1A1A]">{formatRub(aumHistory[0].aum)}</p>
              <p className="text-xs text-[#999]">{aumHistory[0].label} · история появится по мере добавления портфелей за разные месяцы</p>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={aumHistory} margin={{ top: 5, right: 5, bottom: 5, left: 10 }}>
                <defs>
                  <linearGradient id="aumGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#007AFF" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#007AFF" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.06)" />
                <XAxis
                  dataKey="label"
                  tick={{ fontSize: 11, fill: '#666' }}
                  axisLine={false}
                  tickLine={false}
                  interval="preserveStartEnd"
                />
                <YAxis
                  tick={{ fontSize: 10, fill: '#666' }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => v >= 1_000_000 ? `₽${(v / 1_000_000).toFixed(1)}M` : `₽${(v / 1_000).toFixed(0)}K`}
                  width={60}
                />
                <Tooltip
                  content={<ChartTooltip formatter={(v) => formatRub(v)} />}
                />
                <Area
                  type="monotone"
                  dataKey="aum"
                  stroke="#007AFF"
                  strokeWidth={2}
                  fill="url(#aumGrad)"
                  dot={aumHistory.length <= 2 ? { r: 5, fill: '#007AFF', strokeWidth: 0 } : false}
                  activeDot={{ r: 5 }}
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </GlassCard>

        {/* IMOEX */}
        <GlassCard noHover>
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-lg font-semibold text-[#1A1A1A]">
                IMOEX
                {imoexChange !== null && (
                  <span className={`ml-2 text-sm font-medium ${imoexPositive ? 'text-[#34C759]' : 'text-[#FF3B30]'}`}>
                    {imoexPositive ? '+' : ''}{imoexChange.toFixed(2)}%
                  </span>
                )}
              </h2>
              <p className="text-xs text-[#999] mt-0.5">Индекс Московской Биржи</p>
            </div>
            <div className="flex items-center gap-2">
              {([30, 90, 180, 365] as ImoexPeriod[]).map((d) => (
                <button
                  key={d}
                  onClick={() => setImoexDays(d)}
                  className={`text-xs px-2 py-1 rounded-lg transition-colors ${
                    imoexDays === d
                      ? 'bg-[#007AFF] text-white'
                      : 'text-[#666] hover:bg-black/5'
                  }`}
                >
                  {d === 365 ? '1г' : d === 180 ? '6м' : d === 90 ? '3м' : '1м'}
                </button>
              ))}
              <button
                onClick={() => refetchImoex()}
                className="p-1.5 rounded-lg hover:bg-black/5 transition-colors"
                title="Обновить"
              >
                <RefreshCw size={15} className={`text-[#666] ${imoexFetching ? 'animate-spin' : ''}`} />
              </button>
            </div>
          </div>

          {imoexLoading ? (
            <div className="h-[200px] flex items-center justify-center"><Spinner size="md" /></div>
          ) : imoexCandles.length === 0 ? (
            <div className="h-[200px] flex items-center justify-center text-sm text-[#999]">
              Нет данных от MOEX ISS
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={imoexCandles} margin={{ top: 5, right: 5, bottom: 5, left: 10 }}>
                <defs>
                  <linearGradient id="imoexGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={imoexPositive ? '#34C759' : '#FF3B30'} stopOpacity={0.15} />
                    <stop offset="95%" stopColor={imoexPositive ? '#34C759' : '#FF3B30'} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.06)" />
                <XAxis
                  dataKey="date"
                  tick={{ fontSize: 10, fill: '#666' }}
                  axisLine={false}
                  tickLine={false}
                  interval={Math.floor(imoexCandles.length / 5)}
                  tickFormatter={(v: string) => {
                    const d = new Date(v);
                    return `${d.getDate()}.${String(d.getMonth() + 1).padStart(2, '0')}`;
                  }}
                />
                <YAxis
                  tick={{ fontSize: 10, fill: '#666' }}
                  axisLine={false}
                  tickLine={false}
                  domain={['auto', 'auto']}
                  tickFormatter={(v) => v.toLocaleString('ru-RU')}
                  width={60}
                />
                <Tooltip
                  content={({ active, payload, label }) => {
                    if (!active || !payload?.length) return null;
                    const d = payload[0];
                    const raw = payload[0]?.payload;
                    return (
                      <div className="bg-white/95 border border-white/30 rounded-[12px] px-3 py-2 shadow-lg text-sm">
                        <p className="text-[#666] text-xs mb-1">{label}</p>
                        <p className="font-bold text-[#1A1A1A]">{d.value?.toLocaleString('ru-RU', { maximumFractionDigits: 2 })}</p>
                        {raw?.change_pct !== null && raw?.change_pct !== undefined && (
                          <p className={`text-xs font-medium ${raw.change_pct >= 0 ? 'text-[#34C759]' : 'text-[#FF3B30]'}`}>
                            {raw.change_pct >= 0 ? '+' : ''}{raw.change_pct}%
                          </p>
                        )}
                      </div>
                    );
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="close"
                  stroke={imoexPositive ? '#34C759' : '#FF3B30'}
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4, strokeWidth: 0 }}
                />
              </LineChart>
            </ResponsiveContainer>
          )}

          {imoexLast && (
            <div className="mt-3 text-xs text-[#666]">
              Последнее: <strong className="text-[#1A1A1A]">{imoexLast.toLocaleString('ru-RU', { maximumFractionDigits: 2 })}</strong>
            </div>
          )}
        </GlassCard>
      </div>

      {/* Market Indicators */}
      <div>
        <h2 className="text-lg font-semibold text-[#1A1A1A] mb-3">Рыночные индикаторы</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {MARKET_SYMBOLS.map(({ symbol, color, unit }) => (
            <MarketChart key={symbol} symbol={symbol} color={color} unit={unit} onFetch={touch} />
          ))}
        </div>
      </div>

      {/* Global freshness badge */}
      {lastUpdated && (
        <div className="fixed bottom-6 right-6 z-30 pointer-events-none">
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white/70 backdrop-blur-md border border-white/40 shadow-sm">
            <span className="w-1.5 h-1.5 rounded-full bg-[#34C759] flex-shrink-0" />
            <span className="text-[11px] text-[#555] font-medium whitespace-nowrap">
              актуально на {fmtTs(lastUpdated)}
            </span>
          </div>
        </div>
      )}

      {/* Recent Portfolios */}
      {recentPortfolios.length > 0 && (
        <GlassCard noHover>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-[#1A1A1A]">Последние портфели</h2>
            <button
              onClick={() => navigate('/portfolios')}
              className="text-sm text-[#007AFF] font-medium flex items-center gap-1 hover:opacity-70 transition-opacity"
            >
              Все портфели <ArrowUpRight size={14} />
            </button>
          </div>
          <div className="space-y-3">
            {recentPortfolios.map((p) => (
              <div
                key={p.id}
                onClick={() => navigate(`/portfolios/${p.id}`)}
                className="flex items-center justify-between p-3 bg-white/40 rounded-[14px] hover:bg-white/60 transition-colors cursor-pointer"
              >
                <div>
                  <p className="text-sm font-medium text-[#1A1A1A]">{p.name}</p>
                  <p className="text-xs text-[#666]">{p.currency}</p>
                </div>
                <RiskBadge profile={p.risk_profile} />
              </div>
            ))}
          </div>
        </GlassCard>
      )}
    </div>
  );
};
