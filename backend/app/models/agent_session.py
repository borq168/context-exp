"""
Agent会话上下文数据模型
"""
import enum
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy import String, Text, Integer, ForeignKey, Enum, JSON, Boolean, DateTime, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class SessionStatus(enum.Enum):
    """会话状态枚举"""
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ContextType(enum.Enum):
    """上下文类型枚举"""
    CHAT = "chat"  # 对话上下文
    TASK = "task"  # 任务执行上下文
    ANALYSIS = "analysis"  # 分析上下文
    PLANNING = "planning"  # 规划上下文


class AgentSession(Base):
    """Agent会话模型 - 管理Agent的整个会话生命周期"""
    
    session_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)  # 会话唯一标识
    session_type: Mapped[ContextType] = mapped_column(Enum(ContextType), nullable=False)
    status: Mapped[SessionStatus] = mapped_column(Enum(SessionStatus), default=SessionStatus.ACTIVE)
    
    # 会话基本信息
    title: Mapped[Optional[str]] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    # 会话配置
    config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 会话配置参数
    
    # 执行信息
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_activity_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)
    timeout_at: Mapped[Optional[datetime]] = mapped_column(DateTime)  # 会话超时时间
    
    # 外键关系
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False)
    workspace_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workspace.id"))
    
    # 关联关系
    user = relationship("User")
    workspace = relationship("Workspace")
    contexts = relationship("SessionContext", back_populates="session", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<AgentSession(id='{self.session_id}', type='{self.session_type}', status='{self.status}')>"


class SessionContext(Base):
    """会话上下文模型 - 存储会话中的具体上下文数据"""
    
    context_key: Mapped[str] = mapped_column(String(100), nullable=False)  # 上下文键
    context_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 上下文数据
    
    # 上下文元数据
    context_type: Mapped[Optional[str]] = mapped_column(String(50))  # 数据类型标识
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)  # 过期时间
    is_persistent: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否持久化
    
    # 版本和更新信息
    version: Mapped[int] = mapped_column(Integer, default=1)
    last_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)
    
    # 外键关系
    session_id: Mapped[int] = mapped_column(Integer, ForeignKey("agentsession.id"), nullable=False)
    
    # 关联关系
    session = relationship("AgentSession", back_populates="contexts")
    
    def __repr__(self):
        return f"<SessionContext(key='{self.context_key}', type='{self.context_type}')>"


class ConversationTurn(Base):
    """对话轮次模型 - 记录Agent对话的每个回合"""
    
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)  # 轮次编号
    
    # 输入信息
    user_input: Mapped[Optional[str]] = mapped_column(Text)
    user_intent: Mapped[Optional[str]] = mapped_column(String(100))  # 用户意图
    
    # Agent响应
    agent_type: Mapped[Optional[str]] = mapped_column(String(50))  # 响应的Agent类型
    agent_response: Mapped[Optional[str]] = mapped_column(Text)
    reasoning_steps: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 推理步骤
    
    # 工具调用
    tool_calls: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 工具调用记录
    tool_results: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 工具调用结果
    
    # 性能指标
    response_time: Mapped[Optional[float]] = mapped_column(Float)  # 响应时间(秒)
    token_usage: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # Token使用情况
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)  # 置信度分数
    
    # 状态信息
    is_completed: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    
    # 时间戳
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # 外键关系
    session_id: Mapped[int] = mapped_column(Integer, ForeignKey("agentsession.id"), nullable=False)
    
    # 关联关系
    session = relationship("AgentSession")
    
    def __repr__(self):
        return f"<ConversationTurn(turn={self.turn_number}, agent='{self.agent_type}')>"


class TaskExecution(Base):
    """任务执行模型 - 记录Agent执行的具体任务"""
    
    task_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    task_name: Mapped[str] = mapped_column(String(200), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    
    # 任务参数
    input_parameters: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    expected_output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # 执行状态
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, running, completed, failed
    progress: Mapped[float] = mapped_column(Float, default=0.0)  # 进度百分比
    
    # 执行结果
    output_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    error_details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # 执行Agent信息
    primary_agent: Mapped[Optional[str]] = mapped_column(String(50))  # 主要执行Agent
    supporting_agents: Mapped[Optional[List[str]]] = mapped_column(JSON)  # 辅助Agent列表
    
    # 性能指标
    execution_time: Mapped[Optional[float]] = mapped_column(Float)
    resource_usage: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # 时间戳
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # 外键关系
    session_id: Mapped[int] = mapped_column(Integer, ForeignKey("agentsession.id"), nullable=False)
    
    # 关联关系
    session = relationship("AgentSession")
    
    def __repr__(self):
        return f"<TaskExecution(id='{self.task_id}', name='{self.task_name}', status='{self.status}')>"