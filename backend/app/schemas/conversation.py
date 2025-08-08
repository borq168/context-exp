"""
对话相关Pydantic模型
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel
from app.models.conversation import MessageRole, ConversationStatus


class ConversationCreate(BaseModel):
    """对话创建模型"""
    title: str
    context_id: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class ConversationUpdate(BaseModel):
    """对话更新模型"""
    title: Optional[str] = None
    status: Optional[ConversationStatus] = None
    summary: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ConversationResponse(BaseModel):
    """对话响应模型"""
    id: int
    title: str
    status: ConversationStatus
    metadata: Optional[Dict[str, Any]]
    summary: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    """消息创建模型"""
    content: str
    role: MessageRole
    metadata: Optional[Dict[str, Any]] = None
    agent_type: Optional[str] = None
    tool_calls: Optional[Dict[str, Any]] = None


class MessageResponse(BaseModel):
    """消息响应模型"""
    id: int
    content: str
    role: MessageRole
    metadata: Optional[Dict[str, Any]]
    token_count: Optional[int]
    is_edited: bool
    agent_type: Optional[str]
    tool_calls: Optional[Dict[str, Any]]
    execution_time: Optional[float]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str
    conversation_id: Optional[int] = None
    context_id: Optional[int] = None
    agent_type: Optional[str] = "planner"


class ChatResponse(BaseModel):
    """聊天响应模型"""
    conversation_id: int
    message_id: int
    response: str
    agent_type: str
    execution_time: Optional[float] = None
    tool_calls: Optional[Dict[str, Any]] = None