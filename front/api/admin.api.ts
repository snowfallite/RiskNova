import { apiClient } from './client';
import type { Employee, EmployeeCreate, EmployeeUpdate, SystemSetting } from '../types';

export class AdminApi {
  // Users
  async listUsers(): Promise<Employee[]> {
    return apiClient.get<Employee[]>('/admin/users');
  }

  async createUser(data: EmployeeCreate): Promise<Employee> {
    return apiClient.post<Employee>('/admin/users', data);
  }

  async updateUser(id: number, data: EmployeeUpdate): Promise<Employee> {
    return apiClient.put<Employee>(`/admin/users/${id}`, data);
  }

  async deleteUser(id: number): Promise<void> {
    return apiClient.delete(`/admin/users/${id}`);
  }

  // Settings
  async listSettings(): Promise<SystemSetting[]> {
    return apiClient.get<SystemSetting[]>('/admin/settings');
  }

  async updateSetting(key: string, value: string): Promise<SystemSetting> {
    return apiClient.put<SystemSetting>(`/admin/settings/${key}`, { value });
  }
}

export const adminApi = new AdminApi();
