import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { CurrentUser } from '../types';
import { authApi } from '../api/auth.api';
import { ApiClient } from '../api/client';

interface AuthState {
  user: CurrentUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (login: string, password: string) => Promise<void>;
  logout: () => void;
  hydrate: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      isLoading: false,
      isAuthenticated: ApiClient.isAuthenticated(),

      login: async (login, password) => {
        set({ isLoading: true });
        try {
          await authApi.login({ login, password });
          const user = await authApi.me();
          set({ user, isAuthenticated: true, isLoading: false });
        } catch (err) {
          set({ isLoading: false });
          throw err;
        }
      },

      logout: () => {
        authApi.logout();
        set({ user: null, isAuthenticated: false });
      },

      hydrate: async () => {
        if (!ApiClient.isAuthenticated()) return;
        try {
          const user = await authApi.me();
          set({ user, isAuthenticated: true });
        } catch {
          ApiClient.clearTokens();
          set({ user: null, isAuthenticated: false });
        }
      },
    }),
    {
      name: 'rn-auth',
      partialize: (state) => ({ user: state.user }),
    },
  ),
);
