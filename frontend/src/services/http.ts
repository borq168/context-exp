import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import { message } from 'antd';
import { ApiResponse, ApiError } from '@/types';

// 创建axios实例
const http: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
http.interceptors.request.use(
  (config: AxiosRequestConfig) => {
    // 添加认证token
    const token = localStorage.getItem('auth_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    // 添加请求时间戳
    if (config.method === 'get' && config.params) {
      config.params._t = Date.now();
    }
    
    return config;
  },
  (error) => {
    console.error('Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
http.interceptors.response.use(
  (response: AxiosResponse<any>) => {
    const { data } = response;
    
    // 对于认证和文件相关的API，直接返回原始响应
    if (response.config.url?.includes('/auth/') || response.config.url?.includes('/files/')) {
      return response;
    }
    
    // 检查是否是标准的ApiResponse格式
    if (data && typeof data === 'object' && 'success' in data) {
      if (data.success) {
        return response;
      } else {
        // 业务错误处理
        const error: ApiError = {
          code: data.code?.toString() || 'UNKNOWN_ERROR',
          message: data.message || '请求失败',
        };
        
        message.error(data.message || '请求失败');
        return Promise.reject(error);
      }
    }
    
    // 对于其他格式的响应，直接返回
    return response;
  },
  (error) => {
    // HTTP错误处理
    if (error.response) {
      const { status, data } = error.response;
      
      switch (status) {
        case 401:
          message.error('未授权，请重新登录');
          localStorage.removeItem('auth_token');
          window.location.href = '/login';
          break;
        case 403:
          message.error('权限不足');
          break;
        case 404:
          message.error('请求的资源不存在');
          break;
        case 500:
          message.error('服务器内部错误');
          break;
        default:
          message.error(data?.message || `请求失败 (${status})`);
      }
    } else if (error.request) {
      message.error('网络连接失败，请检查网络');
    } else {
      message.error('请求配置错误');
    }
    
    return Promise.reject(error);
  }
);

// 封装常用请求方法
export const httpClient = {
  get: <T = any>(url: string, config?: AxiosRequestConfig): Promise<ApiResponse<T>> => {
    // 对于认证和文件API，返回原始数据而不是包装的ApiResponse格式
    if (url.includes('/auth/') || url.includes('/files/')) {
      return http.get(url, config).then(res => ({
        data: res.data,
        success: true,
        code: 200,
        message: 'Success'
      }));
    }
    return http.get(url, config).then(res => res.data);
  },
    
  post: <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<ApiResponse<T>> => {
    // 对于认证和文件API，返回原始数据而不是包装的ApiResponse格式
    if (url.includes('/auth/') || url.includes('/files/')) {
      return http.post(url, data, config).then(res => ({
        data: res.data,
        success: true,
        code: 200,
        message: 'Success'
      }));
    }
    return http.post(url, data, config).then(res => res.data);
  },
    
  put: <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<ApiResponse<T>> =>
    http.put(url, data, config).then(res => res.data),
    
  delete: <T = any>(url: string, config?: AxiosRequestConfig): Promise<ApiResponse<T>> => {
    // 对于文件API，返回原始数据而不是包装的ApiResponse格式
    if (url.includes('/files/')) {
      return http.delete(url, config).then(res => ({
        data: res.data,
        success: true,
        code: 200,
        message: 'Success'
      }));
    }
    return http.delete(url, config).then(res => res.data);
  },
    
  patch: <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<ApiResponse<T>> =>
    http.patch(url, data, config).then(res => res.data),
    
  upload: <T = any>(url: string, formData: FormData, onUploadProgress?: (progressEvent: any) => void): Promise<ApiResponse<T>> => {
    // 对于文件上传API，返回包装的ApiResponse格式
    if (url.includes('/files/')) {
      return http.post(url, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress,
      }).then(res => ({
        data: res.data,
        success: true,
        code: 200,
        message: 'Success'
      }));
    }
    return http.post(url, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress,
    }).then(res => res.data);
  },
};

export default http;