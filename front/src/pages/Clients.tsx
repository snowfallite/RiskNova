import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { PageHeader } from '../components/ui/PageHeader';
import { DataTable } from '../components/ui/DataTable';
import { TableSkeleton } from '../components/ui/TableSkeleton';
import { Client, PaginatedResponse } from '../types';
import { ColumnDef } from '@tanstack/react-table';
import { Link } from 'react-router-dom';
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
      cell: ({ row }) => <span className="text-white/70">{row.original.email}</span>,
    },
    {
      accessorKey: 'phone',
      header: 'Phone',
      cell: ({ row }) => <span className="text-white/70">{row.original.phone}</span>,
    },
    {
      accessorKey: 'risk_profile',
      header: 'Risk Profile',
      cell: ({ row }) => <span className="capitalize px-2 py-1 bg-white/10 rounded text-xs">{row.original.risk_profile}</span>,
    },
    {
      id: 'actions',
      cell: ({ row }) => (
        <div className="flex gap-2">
          <Link to={`/clients/${row.original.id}`}>
            <GlassButton variant="ghost" className="text-xs px-3 py-1">Open</GlassButton>
          </Link>
        </div>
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
