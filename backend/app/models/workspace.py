"""
工作空间管理数据模型
"""
import enum
from typing import Optional, List, Dict, Any
from sqlalchemy import String, Text, Integer, ForeignKey, Enum, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class WorkspaceType(enum.Enum):
    """工作空间类型枚举"""
    MATERIAL_LIBRARY = "material_library"  # 材料库
    CONVERSATION_HISTORY = "conversation_history"  # 对话历史
    AUDIT_RULES = "audit_rules"  # 审计规则
    PROJECT = "project"  # 项目工作空间


class Workspace(Base):
    """工作空间模型"""
    
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    workspace_type: Mapped[WorkspaceType] = mapped_column(Enum(WorkspaceType), nullable=False)
    
    # 工作空间配置
    config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 存储工作空间相关配置
    
    # 状态信息
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[str] = mapped_column(String(20), default="1.0")
    
    # 外键关系
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False)
    parent_workspace_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workspace.id"))
    
    # 关联关系
    owner = relationship("User", back_populates="workspaces")
    parent_workspace = relationship("Workspace", remote_side="Workspace.id")
    files = relationship("File", back_populates="workspace")
    file_collections = relationship("FileCollection", back_populates="workspace")
    audit_rules = relationship("AuditRule", back_populates="workspace")
    conversations = relationship("Conversation", back_populates="workspace")
    
    def __repr__(self):
        return f"<Workspace(name='{self.name}', type='{self.workspace_type}')>"