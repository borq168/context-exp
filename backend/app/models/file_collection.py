"""
文件集数据模型
"""
from typing import Optional, List
from sqlalchemy import String, Integer, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from .base import Base


class FileCollection(Base):
    """文件集模型"""
    __tablename__ = "filecollection"
    
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    # 外键关系
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False)
    workspace_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workspace.id"))
    
    # 关联关系
    owner = relationship("User", back_populates="file_collections")
    workspace = relationship("Workspace", back_populates="file_collections")
    items = relationship("FileCollectionItem", back_populates="collection", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<FileCollection(name='{self.name}')>"


class FileCollectionItem(Base):
    """文件集项目模型 - 文件与文件集的关联关系"""
    
    collection_id: Mapped[int] = mapped_column(Integer, ForeignKey("filecollection.id"), nullable=False)
    file_id: Mapped[int] = mapped_column(Integer, ForeignKey("file.id"), nullable=False)
    added_at: Mapped[DateTime] = mapped_column(DateTime, default=func.now())
    
    # 关联关系
    collection = relationship("FileCollection", back_populates="items")
    file = relationship("File", back_populates="collection_items")
    
    def __repr__(self):
        return f"<FileCollectionItem(collection_id={self.collection_id}, file_id={self.file_id})>"