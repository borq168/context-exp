import React, { useEffect } from 'react';
import { ConfigProvider, App as AntdApp, theme as antdTheme } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import enUS from 'antd/locale/en_US';
import { QueryClient, QueryClientProvider } from 'react-query';
import { ReactQueryDevtools } from 'react-query/devtools';
import { AppRouter } from '@/router';
import { useAppStore, useAuthStore } from '@/stores';
import { ErrorBoundary, Loading } from '@/components';
import './assets/styles/global.less';

// 创建 React Query 客户端
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 2,
      staleTime: 5 * 60 * 1000, // 5分钟
      cacheTime: 10 * 60 * 1000, // 10分钟
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: 1,
    },
  },
});

const App: React.FC = () => {
  const { language, theme, globalLoading } = useAppStore();
  const { getCurrentUser, isAuthenticated } = useAuthStore();

  // 应用初始化
  useEffect(() => {
    const initializeApp = async () => {
      try {
        // 如果有token，尝试获取用户信息
        const token = localStorage.getItem('auth_token');
        if (token && !isAuthenticated) {
          await getCurrentUser();
        }
      } catch (error) {
        console.error('App initialization error:', error);
      }
    };

    initializeApp();
  }, [getCurrentUser, isAuthenticated]);

  // 主题配置
  const themeConfig = {
    token: {
      colorPrimary: '#1890ff',
      borderRadius: 6,
      colorBgContainer: theme === 'dark' ? '#1f1f1f' : '#ffffff',
      colorBgElevated: theme === 'dark' ? '#262626' : '#ffffff',
      colorBgLayout: theme === 'dark' ? '#141414' : '#f5f5f5',
      colorText: theme === 'dark' ? 'rgba(255, 255, 255, 0.85)' : 'rgba(0, 0, 0, 0.85)',
      colorTextSecondary: theme === 'dark' ? 'rgba(255, 255, 255, 0.65)' : 'rgba(0, 0, 0, 0.65)',
      colorBorder: theme === 'dark' ? '#303030' : '#d9d9d9',
    },
    algorithm: theme === 'dark' ? antdTheme.darkAlgorithm : antdTheme.defaultAlgorithm,
  };

  // 语言配置
  const locale = language === 'zh-CN' ? zhCN : enUS;

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ConfigProvider
          locale={locale}
          theme={themeConfig}
        >
          <AntdApp>
            {globalLoading && <Loading fullscreen />}
            <AppRouter />
          </AntdApp>
        </ConfigProvider>
        
        {/* React Query 开发工具 */}
        {process.env.NODE_ENV === 'development' && <ReactQueryDevtools initialIsOpen={false} />}
      </QueryClientProvider>
    </ErrorBoundary>
  );
};

export default App;