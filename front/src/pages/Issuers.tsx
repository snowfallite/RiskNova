import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { Issuer, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';
import { Link } from 'react-router-dom';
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
      cell: ({ row }) => <div className="font-medium">{row.original.full_name}</div>,
    },
    {
      accessorKey: 'ticker',
      header: 'Ticker',
      cell: ({ row }) => <span className="px-2 py-1 bg-white/10 rounded text-xs">{row.original.ticker}</span>,
    },
    {
      accessorKey: 'sector',
      header: 'Sector',
    },
    {
      accessorKey: 'country',
      header: 'Country',
    },
    {
      id: 'actions',
      cell: ({ row }) => (
        <Link to={`/issuers/${row.original.id}`}>
          <GlassButton variant="ghost" className="text-xs px-3 py-1">Open</GlassButton>
        </Link>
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
