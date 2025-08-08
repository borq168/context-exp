```
flowchart TD
    subgraph User_Interaction[用户交互层]
        A1[用户上传材料] --> A2[用户定义审计方向和提取规则]
        A2 --> A3[用户提问或发起审计任务]
    end

    subgraph Context_Manager[上下文管理器]
        CM1[材料库存储 PDF Excel Word 图片 OCR结果] 
        CM2[补充说明和对话历史]
        CM3[审计方向与提取规则版本]
    end

    subgraph Agents[Agent层]
        subgraph Planner_Agent[Planner Agent - ReAct]
            P1[分析任务和上下文 - ReAct]
            P2[规划提取步骤和审计流程 - ReAct]
            P3[分配任务给执行Agent - ReAct]
        end

        subgraph Executor_Agents[执行Agent]
            EA1[Agentic RAG Agent 检索材料上下文 - ReAct]
            EA2[CodeAct Agent 编写提取脚本或调用工具 - CodeAct]
            EA3[Self-Reflection Agent 检查提取结果并优化规则 - Reflection]
        end
    end

    subgraph Tools[工具层]
        T1[OCR引擎]
        T2[向量数据库检索]
        T3[正则与规则匹配]
        T4[Pandas数据处理]
        T5[外部审计工具API]
    end

    subgraph Output[输出层]
        O1[提取数据表]
        O2[审计分析报告]
        O3[回答用户问题]
    end

    A1 --> CM1
    A2 --> CM3
    A3 --> Planner_Agent
    CM1 --> EA1
    CM2 --> P1
    CM3 --> P1
    P1 --> P2 --> P3
    P3 --> EA1
    EA1 --> T2 --> EA2
    EA2 --> T3
    EA2 --> T4
    EA2 --> T5
    T1 --> CM1
    EA2 --> EA3
    EA3 --> EA1
    EA3 --> O1
    EA3 --> O2
    EA3 --> O3
    O1 --> User_Interaction
    O2 --> User_Interaction
    O3 --> User_Interaction
    User_Interaction --> CM2
```

以下文档面向后端 / 前端工程师与 DevOps，从本地开发到 Docker Compose 上线一步到位，重点说明如何将 MinIO（容器版） 纳入文件存储链路。阅读完毕即可开工。

⸻

概览

本项目由 FastAPI + LangGraph + Milvus + SQLite + MinIO 组成。
	•	FastAPI 负责 HTTP / WebSocket 接口与 BackgroundTasks 异步处理 ￼。
	•	LangGraph 实现 Planner-Executor-Reflection 智能体流程（Plan-and-Execute 模式） ￼ ￼。
	•	Milvus Standalone 做向量检索 ￼；数据插入用 pymilvus SDK ￼。
	•	文件经 FastAPI 直传至 MinIO，再取 Presigned URL 返回前端，避免后端代理大文件 ￼ ￼。
	•	全部 Python 依赖通过 uv 锁定，保证开箱即用 ￼。
	•	本地中文 OCR 采用 PaddleOCR CPU 版 ￼。
	•	LLM 选型 Qwen3-32B，本地推理需 ≥A100 80 GB 或多卡并行，可按硬件降级到量化版 ￼。

⸻

1. 环境准备

1.1 克隆仓库并创建虚拟环境

git clone <repo> && cd <repo>
curl -LsSf https://astral.sh/uv/install.sh | sh   # 安装 uv
uv venv .venv && source .venv/bin/activate
uv pip sync                                       # 依据 uv.lock 安装依赖

uv 会在.venv内装包、生成跨平台锁文件，CI/CD 与本地一致 ￼。

1.2 Docker 依赖

确保宿主已安装 Docker ≥ 24.0 与 docker-compose-plugin。

⸻

2. Docker Compose 栈

version: "3.9"
services:
  minio:
    image: minio/minio:RELEASE.2024-07-25T17-12-01Z
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin123
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - ./data/minio:/data

  milvus:
    image: milvusdb/milvus:v2.4.0-standalone
    ports: ["19530:19530"]

  backend:
    build: ./backend
    environment:
      MINIO_ENDPOINT: "http://minio:9000"
      MINIO_ACCESS_KEY: "minioadmin"
      MINIO_SECRET_KEY: "minioadmin123"
      MILVUS_HOST: "milvus"
    volumes:
      - ./data/uploads:/data/uploads          # 临时缓存
    depends_on: [minio, milvus]

  frontend:
    build: ./frontend
    ports: ["3000:80"]
    depends_on: [backend]

MinIO 与 Milvus 均使用官方单节点镜像，免除额外中间件配置 ￼ ￼ ￼。

⸻

3. 后端实现要点

3.1 MinIO 客户端封装 (app/services/storage.py)

from minio import Minio
from datetime import timedelta
import os

_client = Minio(
    endpoint=os.getenv("MINIO_ENDPOINT").replace("http://", "").replace("https://", ""),
    access_key=os.getenv("MINIO_ACCESS_KEY"),
    secret_key=os.getenv("MINIO_SECRET_KEY"),
    secure=os.getenv("MINIO_ENDPOINT").startswith("https"),
)

BUCKET = "uploads"
if not _client.bucket_exists(BUCKET):
    _client.make_bucket(BUCKET)

def put_file(obj_name: str, fp):
    _client.put_object(BUCKET, obj_name, fp, length=-1, part_size=10*1024*1024)

def presigned_get(obj_name: str, hours=6) -> str:
    return _client.presigned_get_object(
        BUCKET, obj_name, expires=timedelta(hours=hours)
    )

示例基于 MinIO 官方 SDK，presigned_get_object 生成临时访问链接，可被前端直接加载 ￼ ￼。

3.2 文件上传路由

@router.post("/upload")
async def upload(file: UploadFile, tasks: BackgroundTasks):
    obj_name = f"{uuid4()}_{file.filename}"
    tmp_path = f"/data/uploads/{obj_name}"
    with open(tmp_path, "wb") as f:
        f.write(await file.read())

    # 异步 OCR + 向量入库
    tasks.add_task(process_file, obj_name, tmp_path)
    return {"object": obj_name,
            "url": storage.presigned_get(obj_name, hours=1)}

BackgroundTasks 保证用户立即得到可访问的预签名 URL，同时在后台完成 OCR 和嵌入 ￼。

3.3 LangGraph Plan-and-Execute

planner = create_react_agent(llm_planner)  # 生成步骤
executor = create_react_agent(llm_exec, tools=[rag_tool, code_tool])

graph = StateGraph()
graph.add_node("plan", planner)
graph.add_node("execute", executor)
graph.add_edge("plan", "execute")
audit_agent = graph.compile()

LangGraph 官方教程演示了相同思路，可直接改造为中文环境 ￼ ￼。

3.4 嵌入写入 Milvus

from pymilvus import MilvusClient

client = MilvusClient(host=os.getenv("MILVUS_HOST"), port=19530)
client.create_collection(
    collection_name="docs",
    dimension=768, metric_type="COSINE"
)

def upsert(texts: list[str]):
    embeddings = encoder.encode(texts)
    client.insert("docs", data={"embeddings": embeddings, "text": texts})

调用方式与官方 insert() 示例一致 ￼。

⸻

4. PaddleOCR 中文识别

初始化：

from paddleocr import PaddleOCR
ocr = PaddleOCR(use_angle_cls=True, lang='ch')

ocr.ocr(img_path, cls=True) 返回分段文字与置信度，可轻松解析 ￼。

⸻

5. 前端交互流程
	1.	用户通过 Ant Design Upload.Dragger 上传文件；成功后拿到 {object, url}。
	2.	前端轮询 /tasks/{id} 或通过 WebSocket 收取“审计完成”事件。
	3.	Table 组件展示提取结果，可点击“查看原文件”使用后端返回的 Presigned URL 直链下载。
使用 TanStack Query 做缓存、自动重试与分页——示例请参考官方文档 ￼。

⸻

6. LLM 部署指引（Qwen3-32B）
	•	最低规格：单张 A100 80 GB；推荐 2-4 × A100 80 GB 或 2 × H100 80 GB，推理延迟 < 1.5 s/token ￼。
	•	若显存不足，可使用 GPTQ 4-bit 量化版，显存占用降至 ≈ 25 GB；模型挂载到 vLLM 或 TGI 均可。
	•	FastAPI 通过 HTTP 调用本地推理引擎，超时时间建议 30 s。

⸻

7. SQLite 表设计（含规则历史）

CREATE TABLE rules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT,
  content TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE rules_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  rule_id INTEGER,
  content TEXT,
  version_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER trg_rules_update
AFTER UPDATE ON rules
BEGIN
  INSERT INTO rules_history (rule_id, content) VALUES (old.id, old.content);
END;

触发器自动归档旧规则，无需额外代码 ￼。

⸻

8. CI / CD
	1.	GitHub Actions
	•	Job 1: uv pip sync --strict → 单元测试 → build 后端镜像
	•	Job 2: build Vite 前端 → 推送静态产物到镜像
	2.	部署

docker compose pull && docker compose up -d


	3.	监控
	•	Milvus /metrics → Prometheus；
	•	FastAPI /healthz；
	•	MinIO 控制台 :9001 带内置指标。

⸻

9. 常见问题

场景	解决方案
MinIO URL 需自定义域名	配置 MINIO_SERVER_URL 环境变量，并在 SDK 中设置 region + client.set_app_info()；或用 presigned_get_object(..., request_params={"host": "cdn.example.com"}) 覆盖主机头 ￼。
大文件上传超时	调整 put_object 的 part_size（默认 5 MiB），并在 Nginx 反向代理层增大 client_max_body_size。
Presigned URL 过期后访问 403	前端收到 403 时自动调用 /files/{object}/renew 重新获取 URL ￼。


⸻

10. 里程碑规划

周	交付物
W1	Docker Compose 可启动 MinIO、Milvus、占位后端；上传/下载文件通路打通
W2	OCR + 向量化流水线；规则 CRUD + 触发器；前端上传页
W3	LangGraph 智能体（RAG + CodeAct + Reflection）最小可用；中文审计规则解析
W4	审计结果表格 UI、历史版本查看、CI/CD Pipeline 完成；编写运维手册


⸻

参考资料

已在全文按句引用高质量来源（FastAPI、MinIO、Milvus、LangGraph、PaddleOCR、Qwen3）。若需进一步验证某一步骤，请查阅对应来源链接中的官方示例。
