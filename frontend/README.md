# 智能审计系统前端

基于React 18 + TypeScript + Vite构建的现代化前端应用，专为智能审计系统设计。

## 技术栈

- **框架**: React 18 + TypeScript
- **构建工具**: Vite
- **UI框架**: Ant Design 5
- **状态管理**: Zustand
- **路由**: React Router v6
- **HTTP客户端**: Axios
- **样式**: Less + CSS-in-JS
- **数据获取**: React Query

## 功能特性

- 📁 **文件管理** - 支持多种格式文件上传和管理
- ⚙️ **审计配置** - 灵活的审计规则配置和管理
- 🤖 **智能对话** - 与AI助手实时对话和问答
- 📊 **结果分析** - 审计结果查看和数据分析
- 🎛️ **系统设置** - 全面的系统配置选项
- 📱 **响应式设计** - 支持桌面和移动端

## 目录结构

```
src/
├── assets/          # 静态资源
│   ├── images/      # 图片资源
│   └── styles/      # 全局样式
├── components/      # 组件库
│   ├── common/      # 通用组件
│   └── layout/      # 布局组件
├── pages/           # 页面组件
├── hooks/           # 自定义Hooks
├── services/        # API服务
├── stores/          # 状态管理
├── types/           # 类型定义
├── utils/           # 工具函数
├── constants/       # 常量配置
├── router/          # 路由配置
└── main.tsx         # 入口文件
```

## 开发指南

### 环境要求

- Node.js >= 16.0.0
- npm >= 8.0.0

### 安装依赖

```bash
npm install
```

### 启动开发服务器

```bash
npm run dev
```

应用将在 http://localhost:3000 启动

### 构建生产版本

```bash
npm run build
```

### 代码检查

```bash
npm run lint
```

### 类型检查

```bash
npm run type-check
```

## 开发规范

### 组件开发

- 优先使用函数组件和Hooks
- 组件名使用PascalCase
- 文件名与组件名保持一致
- 每个组件都应有对应的类型定义

### 状态管理

- 使用Zustand进行全局状态管理
- 按功能模块划分Store
- 使用immer中间件简化状态更新

### 样式规范

- 使用Less预处理器
- 采用BEM命名规范
- 优先使用Ant Design组件样式
- 自定义样式使用CSS Module或styled-components

### API调用

- 统一使用services层封装API
- 使用React Query管理服务器状态
- 错误处理统一在HTTP拦截器中处理

## 部署说明

### 环境变量

生产环境需要配置以下环境变量：

- `VITE_API_BASE_URL`: API服务器地址
- `VITE_APP_TITLE`: 应用标题
- `VITE_APP_VERSION`: 应用版本

### 构建部署

```bash
# 安装依赖
npm install

# 构建生产版本
npm run build

# 部署dist目录到Web服务器
```

## 浏览器支持

- Chrome >= 87
- Firefox >= 78
- Safari >= 14
- Edge >= 88

## 开发团队

本项目采用现代化的React开发最佳实践，注重代码质量、性能优化和用户体验。

## 许可证

本项目仅供学习和参考使用。