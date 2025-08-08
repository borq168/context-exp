"""
对话相关数据模型
"""
import enum
from typing import Optional, Dict, Any
from sqlalchemy import String, Text, Integer, ForeignKey, Enum, JSON, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class MessageRole(enum.Enum):
    """消息角色枚举"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    PLANNER = "planner"
    EXECUTOR = "executor"


class ConversationStatus(enum.Enum):
    """对话状态枚举"""
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class Conversation(Base):
    """对话模型"""
    
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[ConversationStatus] = mapped_column(Enum(ConversationStatus), default=ConversationStatus.ACTIVE)
    
    # 对话元数据
    conversation_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 存储对话相关元数据
    summary: Mapped[Optional[str]] = mapped_column(Text)  # 对话摘要
    
    # 外键关系
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False)
    workspace_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workspace.id"))
    
    # 关联关系
    user = relationship("User", back_populates="conversations")
    workspace = relationship("Workspace", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Conversation(title='{self.title}', status='{self.status}')>"


class Message(Base):
    """消息模型"""
    
    content: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[MessageRole] = mapped_column(Enum(MessageRole), nullable=False)
    
    # 消息元数据
    message_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 存储消息相关元数据
    token_count: Mapped[Optional[int]] = mapped_column(Integer)  # Token数量
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    parent_message_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("message.id"))
    
    # Agent相关信息
    agent_type: Mapped[Optional[str]] = mapped_column(String(50))  # Agent类型
    tool_calls: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 工具调用信息
    execution_time: Mapped[Optional[float]] = mapped_column(Float)  # 执行时间
    
    # 外键关系
    conversation_id: Mapped[int] = mapped_column(Integer, ForeignKey("conversation.id"), nullable=False)
    
    # 关联关系
    conversation = relationship("Conversation", back_populates="messages")
    parent_message = relationship("Message", remote_side="Message.id")
    
    def __repr__(self):
        return f"<Message(role='{self.role}', content_preview='{self.content[:50]}...')>"