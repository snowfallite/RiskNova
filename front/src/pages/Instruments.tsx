import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { Instrument, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';
import { Link } from 'react-router-dom';
import { GlassButton, TrendBadge } from '../components/GlassComponents';

export const Instruments: React.FC = () => {
  const { data, isLoading } = useQuery<PaginatedResponse<Instrument>>({
    queryKey: ['instruments'],
    queryFn: () => apiClient.get('/instruments').then(res => res.data),
  });

  const columns: ColumnDef<Instrument>[] = [
    {
      accessorKey: 'name',
      header: 'Name',
      cell: ({ row }) => (
        <div className="flex items-center gap-3">
          <img 
            src={`https://invest-brands.cdn-tinkoff.ru/${row.original.isin}x640.png`} 
            className="w-6 h-6 rounded-full bg-white/10"
            onError={(e) => {e.currentTarget.style.display = 'none'}}
            alt=""
          />
          <span className="font-medium">{row.original.name}</span>
        </div>
      ),
    },
    {
      accessorKey: 'ticker',
      header: 'Ticker',
      cell: ({ row }) => <span className="px-2 py-1 bg-white/10 rounded text-xs">{row.original.ticker}</span>,
    },
    {
      accessorKey: 'type',
      header: 'Type',
      cell: ({ row }) => <span className="capitalize text-white/70">{row.original.type}</span>,
    },
    {
      accessorKey: 'last_price',
      header: 'Last Price',
      cell: ({ row }) => <span>{row.original.last_price.toLocaleString()} {row.original.currency}</span>,
    },
    {
      accessorKey: 'change_percent',
      header: 'Change (24h)',
      cell: ({ row }) => <TrendBadge value={row.original.change_percent} />,
    },
    {
      id: 'actions',
      cell: ({ row }) => (
        <Link to={`/instruments/${row.original.figi}`}>
          <GlassButton variant="ghost" className="text-xs px-3 py-1">Open</GlassButton>
        </Link>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader title="Instruments" />
      {isLoading ? (
        <TableSkeleton rows={5} cols={6} />
      ) : (
        <DataTable columns={columns} data={data?.data || []} />
      )}
    </div>
  );
};
