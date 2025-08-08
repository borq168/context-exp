关键技术决策问题：

  1. 后端框架偏好：希望使用FastAPI、Flask还是其他Python框架？
  2. LLM集成：使用哪个LLM服务（OpenAI、Claude、本地模型）？
  3. 向量数据库：倾向于使用Chroma、Pinecone、Weaviate还是其他？
  4. 数据库：用户数据和对话历史使用PostgreSQL、MongoDB还是其他？
  5. 文件存储：PDF/Excel/Word文件存储在本地文件系统、S3还是其他？

  功能细节问题：

  6. OCR需求：需要集成哪种OCR服务（Tesseract、云服务API）？
  7. 审计规则：规则是用户通过UI定义还是配置文件？支持哪些规则类型？
  8. 外部工具：需要集成哪些具体的审计工具API？
  9. 并发处理：系统需要支持多用户并发还是单用户？
  10. 部署方式：计划如何部署（Docker、云服务、本地）？

回答：
    1. 后端使用 FastAPI；
    2. LLM只考虑OpenAI兼容的API，langchain有相关的包装实现；
    3. 向量数据库使用 Milvus；
    4. 数据库使用 sqlite；
    5. 文件存储使用 MinIO；
    6. OCR使用 PaddlePaddle或者多模态大模型；
    7. 审计规则用户通过 UI 定义；
    8. 外部工具暂无，先不考虑；
    9. 并发处理的优先级低；
    10. 部署方式考虑 Docker 部署。