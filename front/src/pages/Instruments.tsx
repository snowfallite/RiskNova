import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { Instrument, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';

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
          {row.original.isin && (
            <img 
              src={`https://invest-brands.cdn-tinkoff.ru/${row.original.isin}x640.png`} 
              className="w-6 h-6 rounded-full bg-white/10"
              onError={(e) => {e.currentTarget.style.display = 'none'}}
              alt=""
            />
          )}
          <span className="font-medium">{row.original.name}</span>
        </div>
      ),
    },
    {
      accessorKey: 'figi',
      header: 'FIGI',
      cell: ({ row }) => <span className="text-xs font-mono text-white/60">{row.original.figi || '—'}</span>,
    },
    {
      accessorKey: 'type_name',
      header: 'Type',
      cell: ({ row }) => <span className="capitalize text-white/70">{row.original.type_name || '—'}</span>,
    },
    {
      accessorKey: 'currency',
      header: 'Currency',
      cell: ({ row }) => <span className="px-2 py-1 bg-white/10 rounded text-xs">{row.original.currency}</span>,
    },
    {
      accessorKey: 'lot_size',
      header: 'Lot Size',
      cell: ({ row }) => <span className="text-white/70">{row.original.lot_size}</span>,
    },
    {
      accessorKey: 'exchange',
      header: 'Exchange',
      cell: ({ row }) => <span className="text-white/50 text-xs">{row.original.exchange || '—'}</span>,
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
