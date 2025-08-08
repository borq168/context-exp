"""
配置管理模块
"""
import os
from typing import Optional, List
from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用程序配置类"""
    
    # Application Settings
    app_name: str = "智能审计分析系统"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # Database Settings
    database_url: str = "sqlite:///./audit_system.db"
    
    # Milvus Vector Database
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_user: Optional[str] = None
    milvus_password: Optional[str] = None
    
    # MinIO File Storage
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_secure: bool = False
    minio_bucket_name: str = "audit-files"
    
    # OpenAI API Settings
    openai_api_key: str = "sk-test-key"  # 临时默认值
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-3.5-turbo"
    
    # LangChain Settings
    langchain_tracing_v2: bool = True
    langchain_api_key: Optional[str] = None
    
    # Security
    secret_key: str = "your-secret-key-here-please-change-in-production"  # 临时默认值
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # File Upload Settings
    max_file_size: str = "50MB"
    allowed_extensions: str = "pdf,docx,xlsx,png,jpg,jpeg"
    
    # OCR Settings
    ocr_lang: str = "ch,en"
    use_gpu: bool = False  # 设置为True需要安装paddlepaddle-gpu
    ocr_max_workers: int = 2  # OCR并发处理限制
    ocr_timeout: int = 30  # OCR处理超时时间（秒）
    
    @field_validator("max_file_size")
    @classmethod
    def parse_file_size(cls, v):
        """解析文件大小"""
        if isinstance(v, str):
            if v.endswith("MB"):
                return int(v[:-2]) * 1024 * 1024
            elif v.endswith("KB"):
                return int(v[:-2]) * 1024
            elif v.endswith("GB"):
                return int(v[:-2]) * 1024 * 1024 * 1024
        return int(v)
    
    @field_validator("ocr_lang")
    @classmethod
    def parse_ocr_lang(cls, v):
        """解析OCR语言设置"""
        if isinstance(v, str):
            return v.split(",")
        return v
    
    @field_validator("allowed_extensions")
    @classmethod
    def parse_allowed_extensions(cls, v):
        """解析允许的文件扩展名"""
        if isinstance(v, str):
            return v.split(",")
        return v
    
    model_config = {
        "env_file": "../.env",
        "env_file_encoding": "utf-8"
    }


# 全局配置实例
settings = Settings()