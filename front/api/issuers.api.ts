import { apiClient } from './client';
import type { Issuer, IssuerDetail } from '../types';

export interface IssuerCreate {
  name: string;
  sector?: string | null;
  country?: string | null;
  description?: string | null;
}

export type IssuerUpdate = Partial<IssuerCreate>;

export class IssuersApi {
  async list(skip = 0, limit = 100): Promise<Issuer[]> {
    return apiClient.get<Issuer[]>('/issuers', { params: { skip, limit } });
  }

  async get(id: number): Promise<IssuerDetail> {
    return apiClient.get<IssuerDetail>(`/issuers/${id}`);
  }

  async create(data: IssuerCreate): Promise<Issuer> {
    return apiClient.post<Issuer>('/issuers', data);
  }

  async update(id: number, data: IssuerUpdate): Promise<Issuer> {
    return apiClient.put<Issuer>(`/issuers/${id}`, data);
  }

  async remove(id: number): Promise<void> {
    return apiClient.delete(`/issuers/${id}`);
  }
}

export const issuersApi = new IssuersApi();
