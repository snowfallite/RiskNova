import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { Client, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';
import { GlassButton } from '../components/GlassComponents';
import { Plus } from 'lucide-react';

export const Clients: React.FC = () => {
  const { data, isLoading } = useQuery<PaginatedResponse<Client>>({
    queryKey: ['clients'],
    queryFn: () => apiClient.get('/clients').then(res => res.data),
  });

  const columns: ColumnDef<Client>[] = [
    {
      accessorKey: 'name',
      header: 'Name',
      cell: ({ row }) => <div className="font-medium">{row.original.first_name} {row.original.last_name}</div>,
    },
    {
      accessorKey: 'email',
      header: 'Email',
      cell: ({ row }) => <span className="text-white/70">{row.original.email || '—'}</span>,
    },
    {
      accessorKey: 'phone',
      header: 'Phone',
      cell: ({ row }) => <span className="text-white/70">{row.original.phone || '—'}</span>,
    },
    {
      accessorKey: 'risk_profile_name',
      header: 'Risk Profile',
      cell: ({ row }) => row.original.risk_profile_name ? (
        <span className="capitalize px-2 py-1 bg-white/10 rounded text-xs">{row.original.risk_profile_name}</span>
      ) : <span className="text-white/30">—</span>,
    },
    {
      accessorKey: 'portfolio_count',
      header: 'Portfolios',
      cell: ({ row }) => (
        <span className="px-2 py-1 bg-white/10 rounded text-xs font-mono">{row.original.portfolio_count}</span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Clients" 
        actions={
          <GlassButton variant="primary" className="bg-[#D4FF00] text-black hover:bg-[#b8e600] border-none">
            <Plus size={16} className="mr-2" />
            Add Client
          </GlassButton>
        }
      />
      {isLoading ? (
        <TableSkeleton rows={5} cols={5} />
      ) : (
        <DataTable columns={columns} data={data?.data || []} />
      )}
    </div>
  );
};
