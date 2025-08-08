"""
文件相关Pydantic模型
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel
from app.models.file import FileType


class FileCreate(BaseModel):
    """文件创建模型"""
    original_name: str
    file_size: int
    file_type: FileType
    mime_type: Optional[str] = None


class FileUpdate(BaseModel):
    """文件更新模型"""
    is_processed: Optional[bool] = None
    ocr_processed: Optional[bool] = None
    vector_indexed: Optional[bool] = None
    extracted_text: Optional[str] = None
    ocr_text: Optional[str] = None
    structured_data: Optional[Dict[str, Any]] = None


class FileResponse(BaseModel):
    """文件响应模型"""
    id: int
    original_name: str
    file_name: str
    file_size: int
    file_type: FileType
    mime_type: Optional[str]
    is_processed: bool
    ocr_processed: bool
    vector_indexed: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FileUploadResponse(BaseModel):
    """文件上传响应模型"""
    file_id: int
    message: str
    is_duplicate: bool = False


class FileContentResponse(BaseModel):
    """文件内容响应模型"""
    file_id: int
    original_name: str
    extracted_text: Optional[str]
    ocr_text: Optional[str]
    structured_data: Optional[Dict[str, Any]]
    is_processed: bool
    ocr_processed: bool