import React, { Suspense } from 'react';
import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom';
import { MainLayout, Loading, ErrorBoundary } from '@/components';
import { useAuthStore } from '@/stores/authStore';
import {
  Dashboard,
  FileManager,
  AuditConfig,
  Chat,
  AuditResults,
  Settings,
  Login,
} from '@/pages';

// 路由守卫组件
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated } = useAuthStore();
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  return <>{children}</>;
};

// 懒加载包装组件
const LazyWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <ErrorBoundary>
    <Suspense fallback={<Loading />}>
      {children}
    </Suspense>
  </ErrorBoundary>
);

// 路由配置
const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <ProtectedRoute>
        <MainLayout />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: (
          <LazyWrapper>
            <Dashboard />
          </LazyWrapper>
        ),
      },
      {
        path: 'files',
        element: (
          <LazyWrapper>
            <FileManager />
          </LazyWrapper>
        ),
      },
      {
        path: 'audit',
        children: [
          {
            path: 'config',
            element: (
              <LazyWrapper>
                <AuditConfig />
              </LazyWrapper>
            ),
          },
          {
            path: 'results',
            element: (
              <LazyWrapper>
                <AuditResults />
              </LazyWrapper>
            ),
          },
        ],
      },
      {
        path: 'chat',
        element: (
          <LazyWrapper>
            <Chat />
          </LazyWrapper>
        ),
      },
      {
        path: 'reports',
        element: (
          <LazyWrapper>
            <AuditResults />
          </LazyWrapper>
        ),
      },
      {
        path: 'settings',
        element: (
          <LazyWrapper>
            <Settings />
          </LazyWrapper>
        ),
      },
    ],
  },
  {
    path: '/login',
    element: (
      <LazyWrapper>
        <Login />
      </LazyWrapper>
    ),
  },
  {
    path: '*',
    element: <Navigate to="/" replace />,
  },
]);

// 路由提供者组件
export const AppRouter: React.FC = () => {
  return <RouterProvider router={router} />;
};

export default AppRouter;