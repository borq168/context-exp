import { create } from 'zustand';
import { immer } from 'zustand/middleware/immer';
import { SystemSettings } from '@/types';

interface AppState {
  // 全局加载状态
  globalLoading: boolean;
  
  // 侧边栏状态
  sidebarCollapsed: boolean;
  
  // 主题设置
  theme: 'light' | 'dark' | 'auto';
  
  // 语言设置
  language: 'zh-CN' | 'en-US';
  
  // 系统设置
  settings: SystemSettings | null;
  
  // 全局错误
  globalError: string | null;
  
  // 页面标题
  pageTitle: string;
  
  // 面包屑导航
  breadcrumbs: Array<{
    title: string;
    path?: string;
  }>;
}

interface AppActions {
  // 全局加载状态
  setGlobalLoading: (loading: boolean) => void;
  
  // 侧边栏控制
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  
  // 主题控制
  setTheme: (theme: 'light' | 'dark' | 'auto') => void;
  
  // 语言控制
  setLanguage: (language: 'zh-CN' | 'en-US') => void;
  
  // 系统设置
  setSettings: (settings: SystemSettings) => void;
  updateSettings: (updates: Partial<SystemSettings>) => void;
  
  // 错误处理
  setGlobalError: (error: string | null) => void;
  clearGlobalError: () => void;
  
  // 页面元信息
  setPageTitle: (title: string) => void;
  setBreadcrumbs: (breadcrumbs: Array<{ title: string; path?: string }>) => void;
}

type AppStore = AppState & AppActions;

export const useAppStore = create<AppStore>()(
  immer((set) => ({
    // 初始状态
    globalLoading: false,
    sidebarCollapsed: false,
    theme: 'light',
    language: 'zh-CN',
    settings: null,
    globalError: null,
    pageTitle: '智能审计系统',
    breadcrumbs: [],

    // 全局加载状态
    setGlobalLoading: (loading: boolean) => {
      set((state) => {
        state.globalLoading = loading;
      });
    },

    // 侧边栏控制
    toggleSidebar: () => {
      set((state) => {
        state.sidebarCollapsed = !state.sidebarCollapsed;
      });
    },

    setSidebarCollapsed: (collapsed: boolean) => {
      set((state) => {
        state.sidebarCollapsed = collapsed;
      });
    },

    // 主题控制
    setTheme: (theme: 'light' | 'dark' | 'auto') => {
      set((state) => {
        state.theme = theme;
      });
      
      // 应用主题到body
      if (theme === 'dark') {
        document.body.classList.add('dark');
        document.body.classList.remove('light');
      } else if (theme === 'light') {
        document.body.classList.add('light');
        document.body.classList.remove('dark');
      } else {
        // auto模式根据系统偏好
        const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        document.body.classList.toggle('dark', isDark);
        document.body.classList.toggle('light', !isDark);
      }
    },

    // 语言控制
    setLanguage: (language: 'zh-CN' | 'en-US') => {
      set((state) => {
        state.language = language;
      });
      
      // 设置HTML lang属性
      document.documentElement.lang = language;
    },

    // 系统设置
    setSettings: (settings: SystemSettings) => {
      set((state) => {
        state.settings = settings;
      });
    },

    updateSettings: (updates: Partial<SystemSettings>) => {
      set((state) => {
        if (state.settings) {
          Object.assign(state.settings, updates);
        }
      });
    },

    // 错误处理
    setGlobalError: (error: string | null) => {
      set((state) => {
        state.globalError = error;
      });
    },

    clearGlobalError: () => {
      set((state) => {
        state.globalError = null;
      });
    },

    // 页面元信息
    setPageTitle: (title: string) => {
      set((state) => {
        state.pageTitle = title;
      });
      
      // 更新document title
      document.title = `${title} - 智能审计系统`;
    },

    setBreadcrumbs: (breadcrumbs: Array<{ title: string; path?: string }>) => {
      set((state) => {
        state.breadcrumbs = breadcrumbs;
      });
    },
  }))
);