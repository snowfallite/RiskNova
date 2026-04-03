import { apiClient, ApiClient } from './client';
import type { LoginRequest, TokenResponse, CurrentUser } from '../types';

export class AuthApi {
  async login(data: LoginRequest): Promise<TokenResponse> {
    const res = await apiClient.post<TokenResponse>('/auth/login', data);
    ApiClient.setTokens(res.access_token, res.refresh_token);
    return res;
  }

  async logout(): Promise<void> {
    ApiClient.clearTokens();
  }

  async me(): Promise<CurrentUser> {
    return apiClient.get<CurrentUser>('/auth/me');
  }
}

export const authApi = new AuthApi();
