"""
工作空间相关Pydantic模型
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel
from app.models.workspace import WorkspaceType


class WorkspaceCreate(BaseModel):
    """工作空间创建模型"""
    name: str
    description: Optional[str] = None
    workspace_type: WorkspaceType
    config: Optional[Dict[str, Any]] = None
    parent_workspace_id: Optional[int] = None


class WorkspaceUpdate(BaseModel):
    """工作空间更新模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class WorkspaceResponse(BaseModel):
    """工作空间响应模型"""
    id: int
    name: str
    description: Optional[str]
    workspace_type: WorkspaceType
    config: Optional[Dict[str, Any]]
    is_active: bool
    version: str
    parent_workspace_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True