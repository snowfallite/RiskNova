import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { Issuer, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';
import { GlassButton } from '../components/GlassComponents';

export const Issuers: React.FC = () => {
  const { data, isLoading } = useQuery<PaginatedResponse<Issuer>>({
    queryKey: ['issuers'],
    queryFn: () => apiClient.get('/issuers').then(res => res.data),
  });

  const columns: ColumnDef<Issuer>[] = [
    {
      accessorKey: 'full_name',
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
          <div>
            <div className="font-medium">{row.original.full_name}</div>
            {row.original.short_name && (
              <div className="text-xs text-white/40">{row.original.short_name}</div>
            )}
          </div>
        </div>
      ),
    },
    {
      accessorKey: 'ticker',
      header: 'Ticker',
      cell: ({ row }) => row.original.ticker ? <span className="px-2 py-1 bg-white/10 rounded text-xs">{row.original.ticker}</span> : <span className="text-white/30">—</span>,
    },
    {
      accessorKey: 'sector_name',
      header: 'Sector',
      cell: ({ row }) => <span className="text-white/70">{row.original.sector_name || '—'}</span>,
    },
    {
      accessorKey: 'country',
      header: 'Country',
    },
    {
      accessorKey: 'instrument_count',
      header: 'Instruments',
      cell: ({ row }) => (
        <span className="px-2 py-1 bg-white/10 rounded text-xs font-mono">{row.original.instrument_count}</span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader title="Issuers" />
      {isLoading ? (
        <TableSkeleton rows={5} cols={5} />
      ) : (
        <DataTable columns={columns} data={data?.data || []} />
      )}
    </div>
  );
};
