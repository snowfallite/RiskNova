import { apiClient } from './client';
import type { Client, ClientCreate, ClientUpdate, PaginatedResponse } from '../types';

export class ClientsApi {
  async list(page = 1, pageSize = 20): Promise<PaginatedResponse<Client>> {
    return apiClient.get<PaginatedResponse<Client>>('/admin/clients', {
      params: { page, page_size: pageSize },
    });
  }

  async get(id: number): Promise<Client> {
    return apiClient.get<Client>(`/admin/clients/${id}`);
  }

  async create(data: ClientCreate): Promise<Client> {
    return apiClient.post<Client>('/admin/clients', data);
  }

  async update(id: number, data: ClientUpdate): Promise<Client> {
    return apiClient.put<Client>(`/admin/clients/${id}`, data);
  }

  async remove(id: number): Promise<void> {
    return apiClient.delete(`/admin/clients/${id}`);
  }
}

export const clientsApi = new ClientsApi();
