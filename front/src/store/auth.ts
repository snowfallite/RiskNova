import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { AuthState, User } from '../types';
import { apiClient } from '../api/client';

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      isAuthenticated: false,
      isLoading: true,

      login: async (token: string) => {
        set({ accessToken: token });
        try {
          const { data } = await apiClient.get('/auth/me');
          set({ user: data.data, isAuthenticated: true, isLoading: false });
        } catch {
          set({ accessToken: null, isAuthenticated: false, isLoading: false });
        }
      },

      logout: () => {
        set({ accessToken: null, user: null, isAuthenticated: false, isLoading: false });
        apiClient.post('/auth/logout').catch(() => {});
      },

      initialize: async () => {
        const token = get().accessToken;
        if (!token) {
          set({ isLoading: false });
          return;
        }
        try {
          const { data } = await apiClient.get('/auth/me');
          set({ user: data.data, isAuthenticated: true, isLoading: false });
        } catch {
          try {
            const { data } = await apiClient.post('/auth/refresh');
            const newToken = data.data.access_token;
            set({ accessToken: newToken });
            const meRes = await apiClient.get('/auth/me');
            set({ user: meRes.data.data, isAuthenticated: true, isLoading: false });
          } catch {
            set({ accessToken: null, user: null, isAuthenticated: false, isLoading: false });
          }
        }
      },
    }),
    {
      name: 'risknova-auth',
      partialize: (state) => ({ accessToken: state.accessToken }),
    }
  )
);
