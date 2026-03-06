import React from 'react';
import { 
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area, PieChart, Pie, Cell
} from 'recharts';
import { GlassCard, DisplayText, BodyText, TrendBadge } from './GlassComponents';
import { Issuer, Instrument } from '../types';

const COLORS = ['#D4FF00', '#0A84FF', '#BF5AF2', '#FF9F0A'];

export const PortfolioPerformanceWidget = () => {
  const data = [
    { name: 'Mon', value: 4000 },
    { name: 'Tue', value: 3000 },
    { name: 'Wed', value: 5000 },
    { name: 'Thu', value: 2780 },
    { name: 'Fri', value: 1890 },
    { name: 'Sat', value: 2390 },
    { name: 'Sun', value: 3490 },
  ];

  return (
    <GlassCard className="h-full flex flex-col min-h-[300px]">
      <div className="mb-6 flex justify-between items-start">
        <div>
          <BodyText className="text-xs uppercase tracking-widest mb-1">Total Balance</BodyText>
          <DisplayText className="text-4xl text-white">$124,592.00</DisplayText>
        </div>
        <TrendBadge value={2.4} />
      </div>
      <div className="flex-1 w-full -ml-4">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data}>
            <defs>
              <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#D4FF00" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#D4FF00" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.05)" />
            <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{fill: 'rgba(255,255,255,0.4)', fontSize: 10}} />
            <YAxis axisLine={false} tickLine={false} tick={{fill: 'rgba(255,255,255,0.4)', fontSize: 10}} />
            <Tooltip 
              contentStyle={{ backgroundColor: 'rgba(10,10,10,0.8)', backdropFilter: 'blur(10px)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }}
              itemStyle={{ color: '#D4FF00' }}
            />
            <Area type="monotone" dataKey="value" stroke="#D4FF00" strokeWidth={3} fillOpacity={1} fill="url(#colorValue)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </GlassCard>
  );
};

export const AssetAllocationWidget = () => {
  const data = [
    { name: 'Stocks', value: 400 },
    { name: 'Bonds', value: 300 },
    { name: 'Crypto', value: 300 },
    { name: 'Cash', value: 200 },
  ];

  return (
    <GlassCard className="h-full min-h-[300px] flex flex-col">
       <div className="mb-4">
          <DisplayText className="text-lg">Allocation</DisplayText>
          <BodyText className="text-xs">Asset distribution across portfolios</BodyText>
       </div>
       <div className="flex-1 relative">
         <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                innerRadius={60}
                outerRadius={80}
                paddingAngle={5}
                dataKey="value"
                stroke="none"
              >
                {data.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip 
                 contentStyle={{ backgroundColor: 'rgba(10,10,10,0.8)', backdropFilter: 'blur(10px)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }}
              />
            </PieChart>
         </ResponsiveContainer>
         {/* Center Text Overlay */}
         <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="text-center">
               <div className="text-2xl font-bold text-white">4</div>
               <div className="text-[10px] text-white/50 uppercase">Asset Classes</div>
            </div>
         </div>
       </div>
       <div className="mt-4 flex flex-wrap gap-2 justify-center">
          {data.map((entry, index) => (
            <div key={index} className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full" style={{ backgroundColor: COLORS[index] }}></div>
              <span className="text-xs text-white/60">{entry.name}</span>
            </div>
          ))}
       </div>
    </GlassCard>
  );
};

export const MarketMoversWidget: React.FC<{ items: Instrument[] }> = ({ items }) => {
  return (
    <GlassCard className="h-full min-h-[300px]">
       <div className="mb-4 flex justify-between items-center">
          <DisplayText className="text-lg">Top Movers</DisplayText>
          <button className="text-[#D4FF00] text-xs hover:underline">View All</button>
       </div>
       <div className="space-y-3">
         {items.slice(0, 4).map((item) => (
           <div key={item.id} className="flex items-center justify-between p-3 rounded-xl bg-white/5 border border-white/5 hover:bg-white/10 transition-colors">
              <div className="flex items-center gap-3">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold ${item.change24h >= 0 ? 'bg-[#34C759]/20 text-[#34C759]' : 'bg-[#FF3B30]/20 text-[#FF3B30]'}`}>
                   {item.name.substring(0, 1)}
                </div>
                <div>
                   <div className="text-sm font-medium text-white">{item.name}</div>
                   <div className="text-[10px] text-white/40">{item.type}</div>
                </div>
              </div>
              <div className="text-right">
                 <div className="text-sm text-white">${item.price.toLocaleString()}</div>
                 <TrendBadge value={item.change24h} />
              </div>
           </div>
         ))}
       </div>
    </GlassCard>
  );
};
