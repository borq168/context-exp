"""
审计相关数据模型
"""
import enum
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import String, Text, Integer, ForeignKey, Enum, JSON, Float, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class AuditRuleType(enum.Enum):
    """审计规则类型枚举"""
    FINANCIAL = "financial"  # 财务审计
    COMPLIANCE = "compliance"  # 合规审计
    OPERATIONAL = "operational"  # 运营审计
    CUSTOM = "custom"  # 自定义


class TaskStatus(enum.Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AuditRule(Base):
    """审计规则模型"""
    
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    rule_type: Mapped[AuditRuleType] = mapped_column(Enum(AuditRuleType), nullable=False)
    
    # 规则定义
    rule_definition: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)  # 规则的具体定义
    extraction_rules: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 数据提取规则
    validation_rules: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 数据验证规则
    
    # 规则配置
    priority: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[str] = mapped_column(String(20), default="1.0")
    
    # 外键关系
    workspace_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workspace.id"))
    creator_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("user.id"))
    
    # 关联关系
    workspace = relationship("Workspace", back_populates="audit_rules")
    creator = relationship("User")
    audit_tasks = relationship("AuditTask", back_populates="audit_rule")
    
    def __repr__(self):
        return f"<AuditRule(name='{self.name}', type='{self.rule_type}')>"


class AuditTask(Base):
    """审计任务模型"""
    
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[TaskStatus] = mapped_column(Enum(TaskStatus), default=TaskStatus.PENDING)
    
    # 任务配置
    task_config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 任务配置参数
    
    # 执行信息
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    progress: Mapped[float] = mapped_column(Float, default=0.0)  # 进度百分比
    
    # 外键关系
    audit_rule_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("auditrule.id"))
    creator_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("user.id"))
    
    # 关联关系
    audit_rule = relationship("AuditRule", back_populates="audit_tasks")
    creator = relationship("User", back_populates="audit_tasks")
    audit_results = relationship("AuditResult", back_populates="audit_task")
    
    def __repr__(self):
        return f"<AuditTask(name='{self.name}', status='{self.status}')>"


class AuditResult(Base):
    """审计结果模型"""
    
    result_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 结果类型
    
    # 结果数据
    extracted_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 提取的数据
    analysis_result: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 分析结果
    findings: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 发现的问题
    recommendations: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)  # 建议
    
    # 结果指标
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)  # 置信度分数
    risk_level: Mapped[Optional[str]] = mapped_column(String(20))  # 风险等级
    
    # 外键关系
    audit_task_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("audittask.id"))
    source_file_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("file.id"))
    
    # 关联关系
    audit_task = relationship("AuditTask", back_populates="audit_results")
    source_file = relationship("File", back_populates="audit_results")
    
    def __repr__(self):
        return f"<AuditResult(type='{self.result_type}', confidence={self.confidence_score})>"