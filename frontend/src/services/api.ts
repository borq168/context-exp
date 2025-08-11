import { httpClient } from './http';
import type {
  LoginRequest,
  LoginResponse,
  User,
  FileInfo,
  UploadResponse,
  FileCollection,
  FileCollectionCreate,
  FileCollectionUpdate,
  BatchAddFilesRequest,
  BatchRemoveFilesRequest,
  AuditConfig,
  AuditResult,
  AuditReport,
  ChatSession,
  ChatMessage,
  SystemSettings,
  PaginationParams,
  PaginationResponse,
  GuidelineImportResponse,
} from '@/types';

// 认证相关API
export const authApi = {
  login: (data: LoginRequest) => {
    // 使用 form-data 格式，匹配后端的 OAuth2PasswordRequestForm
    const formData = new URLSearchParams();
    formData.append('username', data.username);
    formData.append('password', data.password);
    
    return httpClient.post<LoginResponse>('/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
  },
    
  logout: () => 
    httpClient.post('/auth/logout'),
    
  getCurrentUser: () => 
    httpClient.get<User>('/auth/me'),
    
  refreshToken: () => 
    httpClient.post<{ token: string }>('/auth/refresh'),
};

// 文件相关API
export const fileApi = {
  upload: (file: File, onProgress?: (progress: number) => void) => {
    const formData = new FormData();
    formData.append('file', file);
    
    return httpClient.upload<UploadResponse>('/files/upload', formData, (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(progress);
      }
    });
  },
  
  getFiles: (params: PaginationParams & { type?: string }) => {
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize, ...otherParams } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize,
      ...otherParams
    };
    return httpClient.get<PaginationResponse<FileInfo>>('/files', { params: apiParams });
  },
    
  getFileById: (id: string) => 
    httpClient.get<FileInfo>(`/files/${id}`),
    
  deleteFile: (id: string) => 
    httpClient.delete(`/files/${id}`),
    
  downloadFile: (id: string) => 
    httpClient.get(`/files/${id}/download`, { responseType: 'blob' }),
};

// 文件集相关API
export const fileCollectionApi = {
  getCollections: (params: PaginationParams & { workspace_id?: number }) => {
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize, ...otherParams } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize,
      ...otherParams
    };
    return httpClient.get<FileCollection[]>('/file-collections', { params: apiParams });
  },
  
  getCollectionById: (id: number) => 
    httpClient.get<FileCollection>(`/file-collections/${id}`),
    
  createCollection: (data: FileCollectionCreate) => 
    httpClient.post<FileCollection>('/file-collections', data),
    
  updateCollection: (id: number, data: FileCollectionUpdate) => 
    httpClient.put<FileCollection>(`/file-collections/${id}`, data),
    
  deleteCollection: (id: number) => 
    httpClient.delete(`/file-collections/${id}`),
    
  addFilesToCollection: (collectionId: number, data: BatchAddFilesRequest) => 
    httpClient.post(`/file-collections/${collectionId}/files`, data),
    
  removeFilesFromCollection: (collectionId: number, data: BatchRemoveFilesRequest) => 
    httpClient.delete(`/file-collections/${collectionId}/files`, { data }),
    
  getCollectionFiles: (collectionId: number, params?: PaginationParams) => {
    if (!params) {
      return httpClient.get<FileInfo[]>(`/file-collections/${collectionId}/files`);
    }
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize
    };
    return httpClient.get<FileInfo[]>(`/file-collections/${collectionId}/files`, { params: apiParams });
  },
};

// 审计配置相关API
export const auditConfigApi = {
  getConfigs: (params?: PaginationParams) => {
    if (!params) {
      return httpClient.get<PaginationResponse<AuditConfig>>('/audit/configs');
    }
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize, ...otherParams } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize,
      ...otherParams
    };
    return httpClient.get<PaginationResponse<AuditConfig>>('/audit/configs', { params: apiParams });
  },
    
  getConfigById: (id: string) => 
    httpClient.get<AuditConfig>(`/audit/configs/${id}`),
    
  createConfig: (data: Omit<AuditConfig, 'id' | 'createdAt' | 'updatedAt'>) => 
    httpClient.post<AuditConfig>('/audit/configs', data),
    
  updateConfig: (id: string, data: Partial<AuditConfig>) => 
    httpClient.put<AuditConfig>(`/audit/configs/${id}`, data),
    
  deleteConfig: (id: string) => 
    httpClient.delete(`/audit/configs/${id}`),
    
  activateConfig: (id: string) => 
    httpClient.post(`/audit/configs/${id}/activate`),

  // 指引导入（Excel）
  importGuideline: (options: { file: File; createRules?: boolean; defaultDirection?: string; workspace_id?: number }) => {
    const form = new FormData();
    form.append('file', options.file);
    if (options.createRules !== undefined) form.append('createRules', String(options.createRules));
    if (options.defaultDirection) form.append('defaultDirection', options.defaultDirection);
    if (options.workspace_id !== undefined) form.append('workspace_id', String(options.workspace_id));
    return httpClient.upload<GuidelineImportResponse>('/audit/rules/import-guideline', form);
  },
};

// 审计执行相关API
export const auditApi = {
  startAudit: (data: { fileIds: number[]; configId: number; executeNow?: boolean }) => 
    httpClient.post<{ taskId: string }>('/audit/start', data),

  executeTask: (taskId: number) =>
    httpClient.post<{ taskId: string; scheduled: boolean }>(`/audit/tasks/${taskId}/execute`),

  executeBatch: (data: { taskIds: number[]; maxConcurrent?: number }) =>
    httpClient.post<{ scheduled: boolean; count: number; taskIds: string[] }>(`/audit/tasks/execute-batch`, data),

  retryTask: (taskId: number, executeNow: boolean = true) =>
    httpClient.post<{ taskId: string; scheduled: boolean }>(`/audit/tasks/${taskId}/retry`, undefined, { params: { executeNow } }),

  getTaskStatus: (taskId: number) =>
    httpClient.get<{ id: string; status: string; progress: number; errorMessage?: string; startedAt?: string; completedAt?: string }>(`/audit/tasks/${taskId}/status`),

  cancelTask: (taskId: number) =>
    httpClient.post<{ taskId: string; cancelled: boolean }>(`/audit/tasks/${taskId}/cancel`),

  deleteTask: (taskId: number) =>
    httpClient.delete<{ taskId: string; deleted: boolean }>(`/audit/tasks/${taskId}`),
    
  getResults: (params?: PaginationParams & { status?: string; configId?: string }) => {
    if (!params) {
      return httpClient.get<PaginationResponse<AuditResult>>('/audit/results');
    }
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize, ...otherParams } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize,
      ...otherParams
    };
    return httpClient.get<PaginationResponse<AuditResult>>('/audit/results', { params: apiParams });
  },
    
  getResultById: (id: string) => 
    httpClient.get<AuditResult>(`/audit/results/${id}`),
    
  getReports: (params?: PaginationParams) => {
    if (!params) {
      return httpClient.get<PaginationResponse<AuditReport>>('/audit/reports');
    }
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize, ...otherParams } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize,
      ...otherParams
    };
    return httpClient.get<PaginationResponse<AuditReport>>('/audit/reports', { params: apiParams });
  },
    
  generateReport: (data: { resultIds: string[]; title: string }) => 
    httpClient.post<AuditReport>('/audit/reports', data),
    
  exportReport: (reportId: string, format: 'excel' | 'pdf') => 
    httpClient.get(`/audit/reports/${reportId}/export`, {
      params: { format },
      responseType: 'blob',
    }),
};

// 智能对话相关API
export const chatApi = {
  getSessions: (params?: PaginationParams) => {
    if (!params) {
      return httpClient.get<PaginationResponse<ChatSession>>('/chat/sessions');
    }
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize, ...otherParams } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize,
      ...otherParams
    };
    return httpClient.get<PaginationResponse<ChatSession>>('/chat/sessions', { params: apiParams });
  },
    
  getSessionById: (id: string) => 
    httpClient.get<ChatSession>(`/chat/sessions/${id}`),
    
  createSession: (title: string) => 
    httpClient.post<ChatSession>('/chat/sessions', { title }),
    
  deleteSession: (id: string) => 
    httpClient.delete(`/chat/sessions/${id}`),
    
  sendMessage: (sessionId: string, content: string) => 
    httpClient.post<ChatMessage>(`/chat/sessions/${sessionId}/messages`, { content }),
    
  getMessages: (sessionId: string, params?: PaginationParams) => {
    if (!params) {
      return httpClient.get<PaginationResponse<ChatMessage>>(`/chat/sessions/${sessionId}/messages`);
    }
    // 转换分页参数：page,pageSize -> skip,limit
    const { page, pageSize, ...otherParams } = params;
    const apiParams = {
      skip: (page - 1) * pageSize,
      limit: pageSize,
      ...otherParams
    };
    return httpClient.get<PaginationResponse<ChatMessage>>(`/chat/sessions/${sessionId}/messages`, { params: apiParams });
  },
};

// 系统设置相关API
export const settingsApi = {
  getSettings: () => 
    httpClient.get<SystemSettings>('/settings'),
    
  updateSettings: (data: Partial<SystemSettings>) => 
    httpClient.put<SystemSettings>('/settings', data),
    
  resetSettings: () => 
    httpClient.post('/settings/reset'),
};

// 统计数据相关API
export const statsApi = {
  getDashboardStats: () => 
    httpClient.get<{
      totalFiles: number;
      totalConfigs: number;
      totalResults: number;
      todayUploads: number;
      recentActivity: Array<{
        id: string;
        type: string;
        description: string;
        timestamp: string;
      }>;
    }>('/stats/dashboard'),
    
  getUsageStats: (params: { startDate: string; endDate: string }) => 
    httpClient.get('/stats/usage', { params }),
};