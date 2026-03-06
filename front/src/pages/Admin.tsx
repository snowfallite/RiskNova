import React from 'react';
import { PageHeader } from '../components/ui/PageHeader';
import { GlassCard } from '../components/GlassComponents';
import { ShieldAlert } from 'lucide-react';

export const Admin: React.FC = () => {
  return (
    <div className="space-y-6">
      <PageHeader title="Admin Panel" />
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <GlassCard className="p-6 cursor-pointer hover:bg-white/10 transition-colors">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 bg-blue-500/20 text-blue-400 rounded-xl">
              <ShieldAlert size={24} />
            </div>
            <h3 className="text-xl font-medium text-white">Users</h3>
          </div>
          <p className="text-white/50 text-sm">Manage user accounts, roles, and permissions.</p>
        </GlassCard>

        <GlassCard className="p-6 cursor-pointer hover:bg-white/10 transition-colors">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 bg-purple-500/20 text-purple-400 rounded-xl">
              <ShieldAlert size={24} />
            </div>
            <h3 className="text-xl font-medium text-white">Platform Data</h3>
          </div>
          <p className="text-white/50 text-sm">Manage issuers, clients, portfolios, and reports.</p>
        </GlassCard>

        <GlassCard className="p-6 cursor-pointer hover:bg-white/10 transition-colors">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 bg-green-500/20 text-green-400 rounded-xl">
              <ShieldAlert size={24} />
            </div>
            <h3 className="text-xl font-medium text-white">T-Invest API</h3>
          </div>
          <p className="text-white/50 text-sm">Configure Tinkoff Investments API connection.</p>
        </GlassCard>

        <GlassCard className="p-6 cursor-pointer hover:bg-white/10 transition-colors">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 bg-orange-500/20 text-orange-400 rounded-xl">
              <ShieldAlert size={24} />
            </div>
            <h3 className="text-xl font-medium text-white">AI Agent Settings</h3>
          </div>
          <p className="text-white/50 text-sm">Configure AI models, prompts, and search integrations.</p>
        </GlassCard>
      </div>
    </div>
  );
};
