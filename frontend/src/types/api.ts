// API响应基础类型
export interface ApiResponse<T = any> {
  code: number;
  message: string;
  data: T;
  success: boolean;
}

// 分页相关类型
export interface PaginationParams {
  page: number;
  pageSize: number;
}

export interface PaginationResponse<T = any> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

// 文件相关类型
export interface FileInfo {
  id: number;
  original_name: string;
  file_name: string;
  file_size: number;
  file_type: string;
  mime_type: string;
  is_processed: boolean;
  ocr_processed: boolean;
  vector_indexed: boolean;
  created_at: string;
  updated_at: string;
}

export interface UploadResponse {
  fileId: string;
  filename: string;
  url: string;
  size: number;
}

// 文件集相关类型
export interface FileCollection {
  id: number;
  name: string;
  description?: string;
  owner_id: number;
  workspace_id?: number;
  created_at: string;
  updated_at: string;
  file_count: number;
  files: FileInfo[];
}

export interface FileCollectionCreate {
  name: string;
  description?: string;
  workspace_id?: number;
}

export interface FileCollectionUpdate {
  name?: string;
  description?: string;
}

export interface BatchAddFilesRequest {
  file_ids: number[];
}

export interface BatchRemoveFilesRequest {
  file_ids: number[];
}

// 审计配置相关类型
export interface AuditConfig {
  id: string;
  name: string;
  description: string;
  direction: string;
  extractionRules: ExtractionRule[];
  createdAt: string;
  updatedAt: string;
  isActive: boolean;
}

export interface ExtractionRule {
  id: string;
  field: string;
  rule: string;
  type: 'text' | 'number' | 'date' | 'boolean';
  required: boolean;
  validation?: string;
}

// 对话相关类型
export interface ChatMessage {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: string;
  metadata?: Record<string, any>;
}

export interface ChatSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  createdAt: string;
  updatedAt: string;
}

// 审计结果相关类型
export interface AuditResult {
  id: string;
  fileId: string;
  configId: string;
  fileName: string;
  configName: string;
  extractedData: Record<string, any>;
  status: 'processing' | 'completed' | 'error' | 'failed' | 'cancelled' | 'running' | 'pending';
  createdAt: string;
  completedAt?: string;
  errorMessage?: string;
}

export interface AuditReport {
  id: string;
  title: string;
  summary: string;
  results: AuditResult[];
  statistics: {
    totalFiles: number;
    processedFiles: number;
    errorFiles: number;
    extractedFields: number;
  };
  createdAt: string;
}

// 指引导入响应
export interface GuidelineImportResponse {
  previewHeaders: string[];
  previewRows: string[][];
  draftRules?: Array<{
    name: string;
    description?: string;
    rule_type: string;
    rule_definition: Record<string, any>;
    priority?: number;
  }>;
  naturalSummary?: string;
  createdCount: number;
  createdRuleIds: number[];
}

// 用户和认证相关类型
export interface User {
  id: string;
  username: string;
  email: string;
  avatar?: string;
  role: 'admin' | 'user';
  createdAt: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

// 系统设置相关类型
export interface SystemSettings {
  id: string;
  maxFileSize: number;
  allowedFileTypes: string[];
  aiModel: string;
  apiBaseUrl: string;
  theme: 'light' | 'dark' | 'auto';
  language: 'zh-CN' | 'en-US';
  updatedAt: string;
}

// 错误类型
export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, any>;
}