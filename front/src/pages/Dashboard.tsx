import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { GlassCard, DisplayText, BodyText, TrendBadge } from '../components/GlassComponents';
import { AreaChart, Area, ResponsiveContainer, Tooltip } from 'recharts';
import { Activity, Users, PieChart, CheckCircle, XCircle, AlertCircle } from 'lucide-react';

export const Dashboard: React.FC = () => {
  const { data: clientsData } = useQuery({
    queryKey: ['clients', 'dashboard'],
    queryFn: () => apiClient.get('/clients?per_page=1').then(res => res.data),
  });

  const { data: instrumentsData } = useQuery({
    queryKey: ['instruments', 'dashboard'],
    queryFn: () => apiClient.get('/instruments?per_page=1').then(res => res.data),
  });

  const { data: status } = useQuery({
    queryKey: ['market', 'status'],
    queryFn: () => apiClient.get('/market/status').then(res => res.data),
  });

  const { data: topInstruments } = useQuery({
    queryKey: ['instruments', 'top'],
    queryFn: () => apiClient.get('/instruments?per_page=5').then(res => res.data),
  });

  const marketData = status?.data;

  return (
    <div className="space-y-6">
      <PageHeader title="Dashboard" />
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <GlassCard className="p-6 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <BodyText className="text-sm text-white/50">Portfolios</BodyText>
            <div className="p-2 bg-white/5 rounded-lg text-white/70"><Activity size={20} /></div>
          </div>
          <div>
            <DisplayText className="text-3xl text-white mb-2">---</DisplayText>
            <div className="text-xs text-white/40">Total value</div>
          </div>
        </GlassCard>

        <GlassCard className="p-6 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <BodyText className="text-sm text-white/50">Clients</BodyText>
            <div className="p-2 bg-white/5 rounded-lg text-white/70"><Users size={20} /></div>
          </div>
          <div>
            <DisplayText className="text-3xl text-white mb-2">
              {clientsData?.meta?.total ?? '---'}
            </DisplayText>
            <div className="text-xs text-white/40">Registered</div>
          </div>
        </GlassCard>

        <GlassCard className="p-6 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <BodyText className="text-sm text-white/50">Instruments</BodyText>
            <div className="p-2 bg-white/5 rounded-lg text-white/70"><PieChart size={20} /></div>
          </div>
          <div>
            <DisplayText className="text-3xl text-white mb-2">
              {instrumentsData?.meta?.total ?? '---'}
            </DisplayText>
            <div className="text-xs text-white/40">Active listings</div>
          </div>
        </GlassCard>

        <GlassCard className="p-6 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <BodyText className="text-sm text-white/50">T-Invest API</BodyText>
            <div className="p-2 bg-white/5 rounded-lg text-white/70">
              {marketData?.available ? (
                <CheckCircle size={20} className="text-green-400" />
              ) : marketData ? (
                <XCircle size={20} className="text-red-400" />
              ) : (
                <AlertCircle size={20} className="text-yellow-400" />
              )}
            </div>
          </div>
          <div>
            <DisplayText className="text-3xl text-white mb-2 capitalize">
              {marketData?.available ? 'Online' : marketData ? 'Offline' : 'Loading'}
            </DisplayText>
            <div className="text-xs text-white/40">
              {marketData?.mode ? `Mode: ${marketData.mode}` : 'System status'}
            </div>
          </div>
        </GlassCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <GlassCard className="lg:col-span-2 p-6 min-h-[400px] flex flex-col">
          <div className="mb-6 flex justify-between items-start">
            <div>
              <BodyText className="text-xs uppercase tracking-widest mb-1">Portfolio Performance</BodyText>
              <DisplayText className="text-2xl text-white">YTD Growth</DisplayText>
            </div>
          </div>
          <div className="flex-1 w-full -ml-4">
             <ResponsiveContainer width="100%" height="100%">
               <AreaChart data={[{v:4000},{v:3000},{v:5000},{v:4500},{v:6000},{v:5800},{v:6500}]}>
                  <defs>
                    <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#D4FF00" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#D4FF00" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <Tooltip 
                    contentStyle={{ backgroundColor: 'rgba(10,10,10,0.8)', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
                    itemStyle={{ color: '#fff' }}
                  />
                  <Area type="monotone" dataKey="v" stroke="#D4FF00" strokeWidth={3} fillOpacity={1} fill="url(#colorValue)" />
               </AreaChart>
             </ResponsiveContainer>
          </div>
        </GlassCard>
        
        <GlassCard className="p-6">
          <div className="mb-4 flex justify-between items-center">
            <DisplayText className="text-lg">Instruments</DisplayText>
          </div>
          <div className="space-y-3">
            {(topInstruments?.data || []).slice(0, 5).map((item: any) => (
              <div key={item.id} className="flex items-center justify-between p-3 rounded-xl bg-white/5 border border-white/5 hover:bg-white/10 transition-colors cursor-pointer">
                <div className="flex items-center gap-3">
                  {item.isin && (
                    <img 
                      src={`https://invest-brands.cdn-tinkoff.ru/${item.isin}x640.png`} 
                      className="w-8 h-8 rounded-full bg-white/10"
                      onError={(e) => {e.currentTarget.style.display = 'none'}}
                      alt={item.name}
                    />
                  )}
                  <div>
                     <div className="text-sm font-medium text-white">{item.name}</div>
                     <div className="text-[10px] text-white/40">{item.type_name || item.currency}</div>
                  </div>
                </div>
                <div className="text-right">
                   <div className="text-xs text-white/50">{item.currency}</div>
                </div>
              </div>
            ))}
            {(!topInstruments?.data || topInstruments.data.length === 0) && (
              <div className="text-white/30 text-sm text-center py-4">No instruments yet</div>
            )}
          </div>
        </GlassCard>
      </div>
    </div>
  );
};
