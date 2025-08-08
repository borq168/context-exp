# 智能审计系统 - 全栈项目结构

## 建议的项目结构

```
context-exp/
├── README.md                 # 项目说明文档
├── docker-compose.yml        # 多服务编排
├── .env.example             # 环境变量模板
├── .gitignore               # Git忽略文件
│
├── backend/                 # 后端服务
│   ├── app/                 # FastAPI应用
│   │   ├── __init__.py
│   │   ├── main.py          # 应用入口
│   │   ├── api/             # API路由
│   │   │   ├── v1/
│   │   │   └── deps.py      # 依赖注入
│   │   ├── core/            # 核心配置
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── security.py
│   │   ├── models/          # 数据模型
│   │   ├── schemas/         # Pydantic模式
│   │   ├── services/        # 业务逻辑
│   │   ├── agents/          # AI代理
│   │   │   ├── planner/     # 规划代理
│   │   │   └── executor/    # 执行代理
│   │   ├── tools/           # 工具集
│   │   │   ├── ocr/
│   │   │   ├── vector/
│   │   │   └── data_processor/
│   │   └── utils/           # 工具函数
│   ├── tests/               # 后端测试
│   ├── requirements.txt     # Python依赖
│   ├── Dockerfile          # 后端Docker镜像
│   └── alembic/            # 数据库迁移
│
├── frontend/               # 前端应用
│   ├── public/             # 静态资源
│   ├── src/                # 源代码
│   │   ├── components/     # 组件
│   │   │   ├── common/     # 通用组件
│   │   │   ├── audit/      # 审计相关
│   │   │   ├── chat/       # 对话组件
│   │   │   └── upload/     # 文件上传
│   │   ├── pages/          # 页面
│   │   │   ├── Home/
│   │   │   ├── Audit/
│   │   │   ├── Chat/
│   │   │   └── Settings/
│   │   ├── hooks/          # React Hooks
│   │   ├── services/       # API服务
│   │   ├── store/          # 状态管理
│   │   ├── types/          # TypeScript类型
│   │   ├── utils/          # 工具函数
│   │   └── App.tsx         # 应用入口
│   ├── package.json        # Node.js依赖
│   ├── tsconfig.json       # TypeScript配置
│   ├── vite.config.ts      # Vite配置
│   ├── Dockerfile          # 前端Docker镜像
│   └── nginx.conf          # Nginx配置
│
├── shared/                 # 共享资源
│   ├── types/              # 共享类型定义
│   └── constants/          # 常量定义
│
├── infrastructure/         # 基础设施
│   ├── docker/             # Docker配置
│   │   ├── milvus/
│   │   ├── minio/
│   │   └── nginx/
│   ├── scripts/            # 部署脚本
│   └── monitoring/         # 监控配置
│
└── docs/                   # 项目文档
    ├── api/                # API文档
    ├── deployment/         # 部署文档
    └── development/        # 开发文档
```

## 技术栈选择

### 后端 (已实现)
- **框架**: FastAPI
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **向量数据库**: Milvus
- **文件存储**: MinIO
- **AI框架**: LangChain + OpenAI
- **OCR**: PaddleOCR

### 前端 (建议)
- **框架**: React 18 + TypeScript
- **构建工具**: Vite
- **UI库**: Ant Design / Material-UI
- **状态管理**: Zustand / Redux Toolkit
- **HTTP客户端**: Axios
- **路由**: React Router v6

### 开发环境
- **容器化**: Docker + Docker Compose
- **代理服务器**: Nginx
- **包管理**: pnpm (前端) + uv/pip (后端)
- **代码格式化**: Prettier (前端) + Black (后端)

## 迁移步骤

1. **重组后端结构**
   - 将当前 `app/` 移动到 `backend/app/`
   - 更新所有导入路径
   - 调整Docker配置

2. **创建前端项目**
   - 初始化React + TypeScript项目
   - 配置开发环境
   - 实现基础组件和页面

3. **配置开发环境**
   - 更新docker-compose.yml
   - 配置Nginx反向代理
   - 设置热重载开发环境

4. **API集成**
   - 生成TypeScript类型定义
   - 实现API客户端
   - 配置跨域处理

## 优势

- **清晰的分层架构**: 前后端完全分离
- **独立开发部署**: 前后端可独立开发和部署
- **技术栈灵活性**: 前后端可选择最适合的技术
- **团队协作友好**: 前后端团队可并行开发
- **生产环境就绪**: 支持容器化部署和负载均衡