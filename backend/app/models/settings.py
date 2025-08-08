"""
系统设置数据模型
"""
from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, JSON
from sqlalchemy.sql import func
from .base import Base


class SystemSettings(Base):
    """系统设置模型"""
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 基础设置
    site_title = Column(String(255), default="审计分析系统", comment="网站标题")
    site_description = Column(Text, comment="网站描述")
    contact_email = Column(String(255), comment="联系邮箱")
    
    # 文件上传设置
    max_file_size = Column(Integer, default=100*1024*1024, comment="最大文件大小(字节)")
    allowed_file_types = Column(JSON, default=["pdf", "docx", "xlsx", "png", "jpg", "jpeg"], comment="允许的文件类型")
    upload_path = Column(String(500), default="uploads/", comment="上传路径")
    
    # OCR设置
    ocr_enabled = Column(Boolean, default=True, comment="启用OCR")
    ocr_language = Column(String(50), default="chi_sim", comment="OCR识别语言")
    ocr_confidence_threshold = Column(Integer, default=60, comment="OCR置信度阈值")
    
    # AI模型设置
    ai_model_provider = Column(String(100), default="openai", comment="AI模型提供商")
    ai_model_name = Column(String(100), default="gpt-3.5-turbo", comment="AI模型名称")
    ai_api_key = Column(String(500), comment="AI API密钥")
    ai_base_url = Column(String(500), comment="AI API基础URL")
    ai_temperature = Column(String(10), default="0.7", comment="AI温度参数")
    ai_max_tokens = Column(Integer, default=2000, comment="AI最大token数")
    
    # 向量数据库设置
    vector_db_enabled = Column(Boolean, default=True, comment="启用向量数据库")
    vector_db_type = Column(String(50), default="milvus", comment="向量数据库类型")
    vector_db_host = Column(String(255), default="localhost", comment="向量数据库主机")
    vector_db_port = Column(Integer, default=19530, comment="向量数据库端口")
    embedding_model = Column(String(100), default="text-embedding-ada-002", comment="嵌入模型")
    
    # 安全设置
    session_timeout = Column(Integer, default=3600, comment="会话超时时间(秒)")
    password_min_length = Column(Integer, default=8, comment="密码最小长度")
    password_require_special = Column(Boolean, default=True, comment="密码要求特殊字符")
    enable_2fa = Column(Boolean, default=False, comment="启用双因子认证")
    
    # 审计设置
    audit_log_retention = Column(Integer, default=90, comment="审计日志保留天数")
    max_concurrent_tasks = Column(Integer, default=10, comment="最大并发任务数")
    task_timeout = Column(Integer, default=1800, comment="任务超时时间(秒)")
    
    # 通知设置
    email_notifications = Column(Boolean, default=True, comment="启用邮件通知")
    smtp_server = Column(String(255), comment="SMTP服务器")
    smtp_port = Column(Integer, default=587, comment="SMTP端口")
    smtp_username = Column(String(255), comment="SMTP用户名")
    smtp_password = Column(String(500), comment="SMTP密码")
    smtp_use_tls = Column(Boolean, default=True, comment="SMTP使用TLS")
    
    # 系统维护
    maintenance_mode = Column(Boolean, default=False, comment="维护模式")
    maintenance_message = Column(Text, comment="维护提示信息")
    auto_backup_enabled = Column(Boolean, default=True, comment="启用自动备份")
    backup_retention_days = Column(Integer, default=30, comment="备份保留天数")
    
    # 界面设置
    theme = Column(String(50), default="light", comment="界面主题")
    language = Column(String(10), default="zh-CN", comment="系统语言")
    items_per_page = Column(Integer, default=20, comment="每页显示项目数")
    
    # 扩展配置
    custom_config = Column(JSON, comment="自定义配置JSON")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    def __repr__(self):
        return f"<SystemSettings(id={self.id}, site_title='{self.site_title}')>"