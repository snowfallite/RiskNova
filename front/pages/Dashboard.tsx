import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import {
  Wallet, Users, Briefcase, TrendingUp, TrendingDown, BarChart3,
  ArrowUpRight, RefreshCw,
} from 'lucide-react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import { GlassCard } from '../components/GlassCard';
import { FullPageSpinner } from '../components/ui/Spinner';
import { RiskBadge } from '../components/ui/Badge';
import { clientsApi } from '../api/clients.api';
import { portfoliosApi } from '../api/portfolios.api';
import { useAuthStore } from '../store/auth.store';
import { formatRub, formatPercent } from '../utils/formatters';

const MOCK_CHART = [
  { date: 'Янв', value: 4200000 },
  { date: 'Фев', value: 4800000 },
  { date: 'Мар', value: 4500000 },
  { date: 'Апр', value: 5200000 },
  { date: 'Май', value: 5900000 },
  { date: 'Июн', value: 6100000 },
  { date: 'Июл', value: 7300000 },
  { date: 'Авг', value: 6900000 },
  { date: 'Сен', value: 7800000 },
  { date: 'Окт', value: 8200000 },
  { date: 'Ноя', value: 8700000 },
  { date: 'Дек', value: 9400000 },
];

interface StatCardProps {
  title: string;
  value: string;
  change?: string;
  positive?: boolean;
  icon: React.ElementType;
  color: string;
  onClick?: () => void;
}

const StatCard: React.FC<StatCardProps> = ({
  title, value, change, positive, icon: Icon, color, onClick,
}) => (
  <GlassCard noHover={!onClick} onClick={onClick} className="relative overflow-hidden">
    <div className="flex justify-between items-start">
      <div>
        <p className="text-sm text-[#666666] font-medium mb-1">{title}</p>
        <h3 className="text-2xl font-bold text-[#1A1A1A]">{value}</h3>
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

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuthStore();

  const { data: clientsData, isLoading: clientsLoading } = useQuery({
    queryKey: ['clients', 'summary'],
    queryFn: () => clientsApi.list(1, 5),
    staleTime: 60_000,
  });

  const { data: portfoliosData, isLoading: portfoliosLoading } = useQuery({
    queryKey: ['portfolios', 'summary'],
    queryFn: () => portfoliosApi.list(undefined, 1, 100),
    staleTime: 60_000,
  });

  const isLoading = clientsLoading || portfoliosLoading;
  if (isLoading) return <FullPageSpinner />;

  const clientCount = clientsData?.total ?? 0;
  const portfolioCount = portfoliosData?.total ?? 0;
  const recentPortfolios = portfoliosData?.items.slice(0, 5) ?? [];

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
          value={String(clientCount)}
          icon={Users}
          color="#007AFF"
          onClick={() => navigate('/clients')}
        />
        <StatCard
          title="Портфели"
          value={String(portfolioCount)}
          icon={Briefcase}
          color="#34C759"
          onClick={() => navigate('/portfolios')}
        />
        <StatCard
          title="Активов под управлением"
          value="—"
          icon={Wallet}
          color="#FF9500"
        />
        <StatCard
          title="AI Сессий"
          value="—"
          icon={BarChart3}
          color="#5856D6"
          onClick={() => navigate('/ai')}
        />
      </div>

      {/* Chart */}
      <GlassCard noHover>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-[#1A1A1A]">Динамика AUM (демо)</h2>
          <RefreshCw size={16} className="text-[#666]" />
        </div>
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={MOCK_CHART} margin={{ top: 5, right: 10, bottom: 5, left: 10 }}>
            <defs>
              <linearGradient id="aum" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#007AFF" stopOpacity={0.2} />
                <stop offset="95%" stopColor="#007AFF" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.06)" />
            <XAxis dataKey="date" tick={{ fontSize: 12, fill: '#666' }} axisLine={false} tickLine={false} />
            <YAxis
              tick={{ fontSize: 11, fill: '#666' }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => `₽${(v / 1_000_000).toFixed(0)}M`}
            />
            <Tooltip
              formatter={(value: number) => [formatRub(value), 'AUM']}
              contentStyle={{ background: 'rgba(255,255,255,0.9)', border: '1px solid rgba(0,0,0,0.08)', borderRadius: 12 }}
            />
            <Area
              type="monotone"
              dataKey="value"
              stroke="#007AFF"
              strokeWidth={2}
              fill="url(#aum)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </GlassCard>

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
