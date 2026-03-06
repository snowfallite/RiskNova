import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { Portfolio, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';
import { Link } from 'react-router-dom';
import { GlassButton } from '../components/GlassComponents';
import { Plus } from 'lucide-react';

export const Portfolios: React.FC = () => {
  const { data, isLoading } = useQuery<PaginatedResponse<Portfolio>>({
    queryKey: ['portfolios'],
    queryFn: () => apiClient.get('/portfolios').then(res => res.data),
  });

  const columns: ColumnDef<Portfolio>[] = [
    {
      accessorKey: 'name',
      header: 'Name',
      cell: ({ row }) => <div className="font-medium">{row.original.name}</div>,
    },
    {
      accessorKey: 'client_id',
      header: 'Client',
      cell: ({ row }) => (
        <Link to={`/clients/${row.original.client_id}`} className="text-blue-400 hover:underline text-xs font-mono">
          {row.original.client_id.slice(0, 8)}...
        </Link>
      ),
    },
    {
      accessorKey: 'currency',
      header: 'Currency',
      cell: ({ row }) => <span className="px-2 py-1 bg-white/10 rounded text-xs">{row.original.currency}</span>,
    },
    {
      accessorKey: 'position_count',
      header: 'Positions',
      cell: ({ row }) => (
        <span className="px-2 py-1 bg-white/10 rounded text-xs font-mono">{row.original.position_count}</span>
      ),
    },
    {
      id: 'actions',
      cell: ({ row }) => (
        <Link to={`/portfolios/${row.original.id}`}>
          <GlassButton variant="ghost" className="text-xs px-3 py-1">Open</GlassButton>
        </Link>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Portfolios" 
        actions={
          <GlassButton variant="primary" className="bg-[#D4FF00] text-black hover:bg-[#b8e600] border-none">
            <Plus size={16} className="mr-2" />
            Create Portfolio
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
