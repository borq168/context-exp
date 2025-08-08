// 通用UI组件类型
export interface Option {
  label: string;
  value: string | number;
  disabled?: boolean;
}

export interface TreeNode {
  key: string;
  title: string;
  children?: TreeNode[];
  disabled?: boolean;
  isLeaf?: boolean;
}

// 表格相关类型
export interface TableColumn<T = any> {
  key: string;
  title: string;
  dataIndex?: keyof T;
  render?: (value: any, record: T, index: number) => React.ReactNode;
  sorter?: boolean;
  width?: number;
  align?: 'left' | 'center' | 'right';
  fixed?: boolean | 'left' | 'right';
}

export interface SortInfo {
  columnKey: string;
  order: 'ascend' | 'descend';
}

export interface FilterInfo {
  [key: string]: (string | number)[] | null;
}

// 表单相关类型
export interface FormField {
  name: string;
  label: string;
  type: 'input' | 'textarea' | 'select' | 'checkbox' | 'radio' | 'date' | 'number';
  required?: boolean;
  options?: Option[];
  placeholder?: string;
  validation?: {
    pattern?: RegExp;
    message?: string;
    min?: number;
    max?: number;
  };
}

// 应用状态类型
export interface LoadingState {
  [key: string]: boolean;
}

export interface ErrorState {
  [key: string]: string | null;
}

// 路由相关类型
export interface RouteConfig {
  path: string;
  element: React.ComponentType;
  title: string;
  icon?: string;
  children?: RouteConfig[];
  hidden?: boolean;
  requireAuth?: boolean;
}

// 主题相关类型
export interface ThemeConfig {
  primaryColor: string;
  borderRadius: number;
  colorBgBase: string;
  colorTextBase: string;
}

// 通用工具类型
export type Nullable<T> = T | null;
export type Optional<T> = T | undefined;
export type ValueOf<T> = T[keyof T];
export type DeepPartial<T> = {
  [P in keyof T]?: T[P] extends object ? DeepPartial<T[P]> : T[P];
};

// 事件处理类型
export type EventHandler<T = any> = (data: T) => void;
export type AsyncEventHandler<T = any> = (data: T) => Promise<void>;

// 状态更新类型
export type StateUpdater<T> = (prevState: T) => T;
export type StateSetter<T> = (newState: T | StateUpdater<T>) => void;