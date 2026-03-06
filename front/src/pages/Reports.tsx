import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { StatusBadge } from '../components/ui/StatusBadge';
import { Report, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';
import { Link } from 'react-router-dom';
import { GlassButton } from '../components/GlassComponents';
import { Plus, Download, Eye, Trash2 } from 'lucide-react';
import { format } from 'date-fns';

export const Reports: React.FC = () => {
  const { data, isLoading } = useQuery<PaginatedResponse<Report>>({
    queryKey: ['reports'],
    queryFn: () => apiClient.get('/reports').then(res => res.data),
    refetchInterval: (data) => {
      // Refetch every 3s if any report is pending or processing
      const hasActive = data?.data.some(r => r.status === 'pending' || r.status === 'processing');
      return hasActive ? 3000 : false;
    }
  });

  const columns: ColumnDef<Report>[] = [
    {
      accessorKey: 'title',
      header: 'Title',
      cell: ({ row }) => <div className="font-medium">{row.original.title}</div>,
    },
    {
      accessorKey: 'portfolio_id',
      header: 'Portfolio',
      cell: ({ row }) => <Link to={`/portfolios/${row.original.portfolio_id}`} className="text-blue-400 hover:underline">{row.original.portfolio_id}</Link>,
    },
    {
      accessorKey: 'report_type',
      header: 'Type',
      cell: ({ row }) => <span className="capitalize text-white/70">{row.original.report_type}</span>,
    },
    {
      accessorKey: 'period',
      header: 'Period',
      cell: ({ row }) => <span className="text-xs text-white/50">{row.original.period_from} - {row.original.period_to}</span>,
    },
    {
      accessorKey: 'format',
      header: 'Format',
      cell: ({ row }) => <span className="uppercase px-2 py-1 bg-white/10 rounded text-xs font-mono">{row.original.format}</span>,
    },
    {
      accessorKey: 'status',
      header: 'Status',
      cell: ({ row }) => <StatusBadge status={row.original.status} />,
    },
    {
      accessorKey: 'created_at',
      header: 'Created',
      cell: ({ row }) => <span className="text-xs text-white/50">{format(new Date(row.original.created_at), 'dd MMM yyyy HH:mm')}</span>,
    },
    {
      id: 'actions',
      cell: ({ row }) => (
        <div className="flex gap-2">
          {row.original.status === 'done' && row.original.format !== 'web' && (
            <GlassButton variant="ghost" className="text-xs p-2"><Download size={14} /></GlassButton>
          )}
          {row.original.format === 'web' && (
            <GlassButton variant="ghost" className="text-xs p-2"><Eye size={14} /></GlassButton>
          )}
          <GlassButton variant="ghost" className="text-xs p-2 text-red-400 hover:bg-red-500/10"><Trash2 size={14} /></GlassButton>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Reports" 
        actions={
          <GlassButton variant="primary" className="bg-[#D4FF00] text-black hover:bg-[#b8e600] border-none">
            <Plus size={16} className="mr-2" />
            Create Report
          </GlassButton>
        }
      />
      {isLoading ? (
        <TableSkeleton rows={5} cols={8} />
      ) : (
        <DataTable columns={columns} data={data?.data || []} />
      )}
    </div>
  );
};
