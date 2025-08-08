"""
用户数据模型
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Boolean, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class User(Base):
    """用户模型"""
    
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(100), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(255))
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime)
    settings: Mapped[Optional[str]] = mapped_column(Text)  # JSON格式存储用户设置
    
    # 关联关系
    files = relationship("File", back_populates="owner")
    file_collections = relationship("FileCollection", back_populates="owner")
    workspaces = relationship("Workspace", back_populates="owner")
    audit_tasks = relationship("AuditTask", back_populates="creator")
    conversations = relationship("Conversation", back_populates="user")
    
    def __repr__(self):
        return f"<User(username='{self.username}', email='{self.email}')>"