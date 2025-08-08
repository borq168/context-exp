# 智能审计分析系统

一个基于AI的全栈智能审计分析系统，支持多种文档格式的上传、OCR识别、智能提取和审计分析。

## 🎯 系统特性

- **🤖 多Agent智能协作**: Planner + Executor Agents协同工作
- **📄 多格式文档支持**: PDF、Word、Excel、图片等
- **🔍 智能OCR识别**: PaddleOCR + 多模态大模型
- **💬 智能对话系统**: 基于LangChain的对话式审计
- **📊 可视化界面**: React + Ant Design现代化UI
- **🐳 容器化部署**: Docker一键部署，开箱即用

## 📁 项目结构

```
context-exp/
├── backend/                 # FastAPI后端服务
│   ├── app/                # 应用代码
│   │   ├── agents/         # AI代理系统
│   │   ├── api/            # RESTful API
│   │   ├── models/         # 数据模型
│   │   ├── services/       # 业务逻辑
│   │   └── tools/          # 工具集成
│   ├── tests/              # 后端测试
│   └── requirements.txt    # Python依赖
├── frontend/               # React前端应用
│   ├── src/
│   │   ├── components/     # React组件
│   │   ├── pages/          # 页面组件
│   │   ├── stores/         # 状态管理
│   │   └── services/       # API服务
│   └── package.json        # Node.js依赖
├── infrastructure/         # 基础设施配置
│   └── docker/            # Docker配置
├── shared/                # 共享资源
└── docs/                  # 项目文档
```

## 🛠️ 技术栈

### 后端技术
- **框架**: FastAPI + Uvicorn
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **向量数据库**: Milvus 2.3+
- **文件存储**: MinIO
- **AI框架**: LangChain + OpenAI API
- **OCR引擎**: PaddleOCR
- **认证**: JWT Token

### 前端技术
- **框架**: React 18 + TypeScript
- **构建工具**: Vite
- **UI库**: Ant Design
- **状态管理**: Zustand
- **HTTP客户端**: Axios
- **路由**: React Router v6

### 基础设施
- **容器化**: Docker + Docker Compose
- **反向代理**: Nginx
- **监控**: Prometheus (可选)
- **缓存**: Redis (可选)

## 🚀 快速开始

### 前置要求

- Docker 20.0+
- Docker Compose 2.0+
- OpenAI API Key

### 一键部署

```bash
# 1. 克隆项目
git clone <repository-url>
cd context-exp

# 2. 运行部署脚本
./deploy.sh
```

部署脚本会自动：
- 检查环境依赖
- 创建环境配置文件
- 构建和启动所有服务
- 执行健康检查

### 服务访问

部署完成后，可以访问：

- **前端应用**: http://localhost:3000
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **MinIO控制台**: http://localhost:9001 (minioadmin/minioadmin)

## 🏗️ 开发环境

### 后端开发

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 前端开发

```bash
cd frontend
npm install
npm run dev
```

### 数据库迁移

```bash
cd backend
alembic upgrade head
```

## 📋 主要功能

### 1. 文件管理
- 支持拖拽上传多种格式文件
- 自动OCR文字识别
- 文件预览和管理

### 2. 审计配置
- 可视化定义审计规则
- 支持多种提取模式
- 规则版本管理

### 3. 智能对话
- 实时AI对话
- 上下文感知
- 历史会话管理

### 4. 数据提取
- 智能数据提取
- 结构化输出
- 批量处理

### 5. 结果分析
- 数据可视化
- 报告生成
- 结果导出

## 🧪 测试

### 后端测试
```bash
cd backend
python test_setup.py
pytest tests/
```

### 前端测试  
```bash
cd frontend
npm run test
```

## 📊 API文档

启动服务后，访问以下地址查看API文档：
- Swagger UI: http://localhost:8000/docs  
- ReDoc: http://localhost:8000/redoc

## 🔧 配置说明

主要配置文件：
- `.env` - 环境变量配置
- `docker-compose.yml` - 服务编排配置
- `backend/config/settings.py` - 后端应用配置
- `frontend/vite.config.ts` - 前端构建配置

## 🐛 故障排除

### 常见问题

1. **端口冲突**
   ```bash
   # 检查端口占用
   lsof -i :8000
   lsof -i :3000
   ```

2. **服务启动失败**
   ```bash
   # 查看服务日志
   docker-compose logs audit-api
   docker-compose logs milvus-standalone
   ```

3. **向量数据库连接失败**
   ```bash
   # 重启Milvus服务
   docker-compose restart milvus-standalone etcd minio
   ```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 支持

如有问题或建议，请提交 Issue 或联系开发团队。