import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { immer } from 'zustand/middleware/immer';
import { User, LoginRequest } from '@/types';
import { authApi } from '@/services/api';

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

interface AuthActions {
  login: (credentials: LoginRequest) => Promise<void>;
  logout: () => void;
  getCurrentUser: () => Promise<void>;
  clearError: () => void;
  setLoading: (loading: boolean) => void;
}

type AuthStore = AuthState & AuthActions;

export const useAuthStore = create<AuthStore>()(
  persist(
    immer((set, get) => ({
      // 初始状态
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,

      // 登录
      login: async (credentials: LoginRequest) => {
        try {
          set((state) => {
            state.isLoading = true;
            state.error = null;
          });

          const response = await authApi.login(credentials);
          const { access_token } = response.data;

          // 保存token到localStorage
          localStorage.setItem('auth_token', access_token);

          // 获取用户信息
          const userResponse = await authApi.getCurrentUser();

          set((state) => {
            state.user = userResponse.data;
            state.token = access_token;
            state.isAuthenticated = true;
            state.isLoading = false;
          });
        } catch (error: any) {
          set((state) => {
            state.error = error.message || '登录失败';
            state.isLoading = false;
          });
          throw error;
        }
      },

      // 登出
      logout: () => {
        try {
          authApi.logout().catch(() => {
            // 忽略登出API错误，直接清理本地状态
          });
        } finally {
          localStorage.removeItem('auth_token');
          set((state) => {
            state.user = null;
            state.token = null;
            state.isAuthenticated = false;
            state.error = null;
          });
        }
      },

      // 获取当前用户信息
      getCurrentUser: async () => {
        try {
          const token = localStorage.getItem('auth_token');
          if (!token) {
            return;
          }

          set((state) => {
            state.isLoading = true;
          });

          const response = await authApi.getCurrentUser();
          
          set((state) => {
            state.user = response.data;
            state.token = token;
            state.isAuthenticated = true;
            state.isLoading = false;
          });
        } catch (error) {
          // token无效或过期，清理状态
          localStorage.removeItem('auth_token');
          set((state) => {
            state.user = null;
            state.token = null;
            state.isAuthenticated = false;
            state.isLoading = false;
          });
        }
      },

      // 清除错误
      clearError: () => {
        set((state) => {
          state.error = null;
        });
      },

      // 设置加载状态
      setLoading: (loading: boolean) => {
        set((state) => {
          state.isLoading = loading;
        });
      },
    })),
    {
      name: 'auth-store',
      partialize: (state) => ({
        user: state.user,
        token: state.token,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);