"""
系统设置相关的Pydantic模型
"""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class SystemSettingsBase(BaseModel):
    """系统设置基础模型"""
    
    # 基础设置
    site_title: Optional[str] = Field(default="审计分析系统", description="网站标题")
    site_description: Optional[str] = Field(default=None, description="网站描述")
    contact_email: Optional[str] = Field(default=None, description="联系邮箱")
    
    # 文件上传设置
    max_file_size: Optional[int] = Field(default=100*1024*1024, description="最大文件大小(字节)")
    allowed_file_types: Optional[List[str]] = Field(default=["pdf", "docx", "xlsx", "png", "jpg", "jpeg"], description="允许的文件类型")
    upload_path: Optional[str] = Field(default="uploads/", description="上传路径")
    
    # OCR设置
    ocr_enabled: Optional[bool] = Field(default=True, description="启用OCR")
    ocr_language: Optional[str] = Field(default="chi_sim", description="OCR识别语言")
    ocr_confidence_threshold: Optional[int] = Field(default=60, description="OCR置信度阈值")
    
    # AI模型设置
    ai_model_provider: Optional[str] = Field(default="openai", description="AI模型提供商")
    ai_model_name: Optional[str] = Field(default="gpt-3.5-turbo", description="AI模型名称")
    ai_api_key: Optional[str] = Field(default=None, description="AI API密钥")
    ai_base_url: Optional[str] = Field(default=None, description="AI API基础URL")
    ai_temperature: Optional[str] = Field(default="0.7", description="AI温度参数")
    ai_max_tokens: Optional[int] = Field(default=2000, description="AI最大token数")
    
    # 向量数据库设置
    vector_db_enabled: Optional[bool] = Field(default=True, description="启用向量数据库")
    vector_db_type: Optional[str] = Field(default="milvus", description="向量数据库类型")
    vector_db_host: Optional[str] = Field(default="localhost", description="向量数据库主机")
    vector_db_port: Optional[int] = Field(default=19530, description="向量数据库端口")
    embedding_model: Optional[str] = Field(default="text-embedding-ada-002", description="嵌入模型")
    
    # 安全设置
    session_timeout: Optional[int] = Field(default=3600, description="会话超时时间(秒)")
    password_min_length: Optional[int] = Field(default=8, description="密码最小长度")
    password_require_special: Optional[bool] = Field(default=True, description="密码要求特殊字符")
    enable_2fa: Optional[bool] = Field(default=False, description="启用双因子认证")
    
    # 审计设置
    audit_log_retention: Optional[int] = Field(default=90, description="审计日志保留天数")
    max_concurrent_tasks: Optional[int] = Field(default=10, description="最大并发任务数")
    task_timeout: Optional[int] = Field(default=1800, description="任务超时时间(秒)")
    
    # 通知设置
    email_notifications: Optional[bool] = Field(default=True, description="启用邮件通知")
    smtp_server: Optional[str] = Field(default=None, description="SMTP服务器")
    smtp_port: Optional[int] = Field(default=587, description="SMTP端口")
    smtp_username: Optional[str] = Field(default=None, description="SMTP用户名")
    smtp_password: Optional[str] = Field(default=None, description="SMTP密码")
    smtp_use_tls: Optional[bool] = Field(default=True, description="SMTP使用TLS")
    
    # 系统维护
    maintenance_mode: Optional[bool] = Field(default=False, description="维护模式")
    maintenance_message: Optional[str] = Field(default=None, description="维护提示信息")
    auto_backup_enabled: Optional[bool] = Field(default=True, description="启用自动备份")
    backup_retention_days: Optional[int] = Field(default=30, description="备份保留天数")
    
    # 界面设置
    theme: Optional[str] = Field(default="light", description="界面主题")
    language: Optional[str] = Field(default="zh-CN", description="系统语言")
    items_per_page: Optional[int] = Field(default=20, description="每页显示项目数")
    
    # 扩展配置
    custom_config: Optional[Dict[str, Any]] = Field(default=None, description="自定义配置")


class SystemSettingsCreate(SystemSettingsBase):
    """创建系统设置请求模型"""
    pass


class SystemSettingsUpdate(BaseModel):
    """更新系统设置请求模型"""
    
    # 基础设置
    site_title: Optional[str] = None
    site_description: Optional[str] = None
    contact_email: Optional[str] = None
    
    # 文件上传设置
    max_file_size: Optional[int] = None
    allowed_file_types: Optional[List[str]] = None
    upload_path: Optional[str] = None
    
    # OCR设置
    ocr_enabled: Optional[bool] = None
    ocr_language: Optional[str] = None
    ocr_confidence_threshold: Optional[int] = None
    
    # AI模型设置
    ai_model_provider: Optional[str] = None
    ai_model_name: Optional[str] = None
    ai_api_key: Optional[str] = None
    ai_base_url: Optional[str] = None
    ai_temperature: Optional[str] = None
    ai_max_tokens: Optional[int] = None
    
    # 向量数据库设置
    vector_db_enabled: Optional[bool] = None
    vector_db_type: Optional[str] = None
    vector_db_host: Optional[str] = None
    vector_db_port: Optional[int] = None
    embedding_model: Optional[str] = None
    
    # 安全设置
    session_timeout: Optional[int] = None
    password_min_length: Optional[int] = None
    password_require_special: Optional[bool] = None
    enable_2fa: Optional[bool] = None
    
    # 审计设置
    audit_log_retention: Optional[int] = None
    max_concurrent_tasks: Optional[int] = None
    task_timeout: Optional[int] = None
    
    # 通知设置
    email_notifications: Optional[bool] = None
    smtp_server: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_use_tls: Optional[bool] = None
    
    # 系统维护
    maintenance_mode: Optional[bool] = None
    maintenance_message: Optional[str] = None
    auto_backup_enabled: Optional[bool] = None
    backup_retention_days: Optional[int] = None
    
    # 界面设置
    theme: Optional[str] = None
    language: Optional[str] = None
    items_per_page: Optional[int] = None
    
    # 扩展配置
    custom_config: Optional[Dict[str, Any]] = None


class SystemSettingsResponse(SystemSettingsBase):
    """系统设置响应模型"""
    id: int
    created_at: str
    updated_at: str
    
    # 脱敏处理敏感字段
    ai_api_key: Optional[str] = Field(default=None, description="AI API密钥(已脱敏)")
    smtp_password: Optional[str] = Field(default=None, description="SMTP密码(已脱敏)")
    
    class Config:
        from_attributes = True

    def dict(self, **kwargs):
        """重写dict方法，脱敏处理敏感信息"""
        data = super().dict(**kwargs)
        
        # 脱敏处理
        if data.get('ai_api_key'):
            data['ai_api_key'] = self._mask_secret(data['ai_api_key'])
        
        if data.get('smtp_password'):
            data['smtp_password'] = self._mask_secret(data['smtp_password'])
        
        return data
    
    @staticmethod
    def _mask_secret(value: str) -> str:
        """脱敏处理敏感信息"""
        if not value:
            return ""
        if len(value) <= 8:
            return "*" * len(value)
        return value[:4] + "*" * (len(value) - 8) + value[-4:]


class SettingsCategory(BaseModel):
    """设置分类模型"""
    name: str
    title: str
    description: str
    items: List[str]


class SettingsSchema(BaseModel):
    """设置字段Schema"""
    field: str
    title: str
    type: str  # string, integer, boolean, array, object
    default: Any
    description: str
    required: bool = False
    options: Optional[List[Any]] = None  # 可选值列表