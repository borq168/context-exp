"""
审计相关Pydantic模型
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel
from app.models.audit import AuditRuleType, TaskStatus


class AuditRuleCreate(BaseModel):
    """审计规则创建模型"""
    name: str
    description: Optional[str] = None
    rule_type: AuditRuleType
    rule_definition: Dict[str, Any]
    extraction_rules: Optional[Dict[str, Any]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    priority: int = 1
    workspace_id: Optional[int] = None


class AuditRuleUpdate(BaseModel):
    """审计规则更新模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    rule_definition: Optional[Dict[str, Any]] = None
    extraction_rules: Optional[Dict[str, Any]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    priority: Optional[int] = None
    is_active: Optional[bool] = None


class AuditRuleResponse(BaseModel):
    """审计规则响应模型"""
    id: int
    name: str
    description: Optional[str]
    rule_type: AuditRuleType
    rule_definition: Dict[str, Any]
    extraction_rules: Optional[Dict[str, Any]]
    validation_rules: Optional[Dict[str, Any]]
    priority: int
    is_active: bool
    version: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class AuditTaskCreate(BaseModel):
    """审计任务创建模型"""
    name: str
    description: Optional[str] = None
    audit_rule_id: int
    task_config: Optional[Dict[str, Any]] = None


class AuditTaskResponse(BaseModel):
    """审计任务响应模型"""
    id: int
    name: str
    description: Optional[str]
    status: TaskStatus
    task_config: Optional[Dict[str, Any]]
    progress: float
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class AuditResultResponse(BaseModel):
    """审计结果响应模型"""
    id: int
    result_type: str
    extracted_data: Optional[Dict[str, Any]]
    analysis_result: Optional[Dict[str, Any]]
    findings: Optional[Dict[str, Any]]
    recommendations: Optional[Dict[str, Any]]
    confidence_score: Optional[float]
    risk_level: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True