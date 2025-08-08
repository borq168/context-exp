"""
Agent相关Pydantic模型
"""
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel


class AgentStatus(str, Enum):
    """Agent状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentExecuteRequest(BaseModel):
    """Agent执行请求模型"""
    agent_type: str
    task: str
    context_id: Optional[int] = None
    parameters: Optional[Dict[str, Any]] = None
    files: Optional[list[int]] = None


class AgentExecuteResponse(BaseModel):
    """Agent执行响应模型"""
    task_id: str
    status: AgentStatus
    result: Optional[Dict[str, Any]] = None
    agent_type: str
    execution_time: float
    message: str
    tool_calls: Optional[Dict[str, Any]] = None


class ToolSearchRequest(BaseModel):
    """工具搜索请求模型"""
    query: str
    context_id: Optional[int] = None
    limit: int = 10
    similarity_threshold: float = 0.7


class ToolAnalyzeRequest(BaseModel):
    """工具分析请求模型"""
    file_ids: list[int]
    analysis_type: str
    parameters: Optional[Dict[str, Any]] = None