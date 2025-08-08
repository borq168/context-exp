"""
文件数据模型
"""
import enum
from typing import Optional
from sqlalchemy import String, Integer, Boolean, Text, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class FileType(enum.Enum):
    """文件类型枚举"""
    PDF = "pdf"
    DOCX = "docx" 
    XLSX = "xlsx"
    IMAGE = "image"
    OTHER = "other"


class File(Base):
    """文件模型"""
    
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_type: Mapped[FileType] = mapped_column(Enum(FileType), nullable=False)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100))
    file_hash: Mapped[Optional[str]] = mapped_column(String(64), unique=True, index=True)  # MD5或SHA256
    
    # 处理状态
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    ocr_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    vector_indexed: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # 提取的内容
    extracted_text: Mapped[Optional[str]] = mapped_column(Text)
    ocr_text: Mapped[Optional[str]] = mapped_column(Text)
    structured_data: Mapped[Optional[str]] = mapped_column(Text)  # JSON格式存储结构化数据
    
    # 元数据
    file_metadata: Mapped[Optional[str]] = mapped_column(Text)  # JSON格式存储文件元数据
    
    # 外键关系
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False)
    workspace_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workspace.id"))
    
    # 关联关系
    owner = relationship("User", back_populates="files")
    workspace = relationship("Workspace", back_populates="files")
    audit_results = relationship("AuditResult", back_populates="source_file")
    collection_items = relationship("FileCollectionItem", back_populates="file")
    
    def __repr__(self):
        return f"<File(name='{self.original_name}', type='{self.file_type}')>"