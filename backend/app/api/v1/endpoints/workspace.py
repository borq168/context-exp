"""
工作空间管理相关API端点
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceType
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate, WorkspaceResponse

router = APIRouter()


@router.post("/", response_model=WorkspaceResponse, summary="创建工作空间")
async def create_workspace(
    workspace_data: WorkspaceCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新的工作空间"""
    # 检查名称是否已存在
    existing_workspace = db.query(Workspace).filter(
        Workspace.name == workspace_data.name,
        Workspace.owner_id == current_user.id
    ).first()
    
    if existing_workspace:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="工作空间名称已存在"
        )
    
    # 创建新工作空间
    new_workspace = Workspace(
        name=workspace_data.name,
        description=workspace_data.description,
        workspace_type=workspace_data.workspace_type,
        config=workspace_data.config,
        owner_id=current_user.id,
        parent_workspace_id=workspace_data.parent_workspace_id,
        is_active=True,
        version="1.0"
    )
    
    db.add(new_workspace)
    db.commit()
    db.refresh(new_workspace)
    
    logger.info(f"用户 {current_user.username} 创建工作空间: {new_workspace.name}")
    
    return new_workspace


@router.get("/", response_model=List[WorkspaceResponse], summary="获取工作空间列表")
async def get_workspaces(
    skip: int = 0,
    limit: int = 20,
    workspace_type: Optional[WorkspaceType] = None,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的工作空间列表"""
    query = db.query(Workspace).filter(Workspace.owner_id == current_user.id)
    
    if workspace_type:
        query = query.filter(Workspace.workspace_type == workspace_type)
    
    if is_active is not None:
        query = query.filter(Workspace.is_active == is_active)
    
    workspaces = query.offset(skip).limit(limit).all()
    return workspaces


@router.get("/{workspace_id}", response_model=WorkspaceResponse, summary="获取工作空间详情")
async def get_workspace(
    workspace_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取指定工作空间的详细信息"""
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工作空间不存在"
        )
    
    return workspace


@router.put("/{workspace_id}", response_model=WorkspaceResponse, summary="更新工作空间")
async def update_workspace(
    workspace_id: int,
    workspace_data: WorkspaceUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """更新工作空间信息"""
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工作空间不存在"
        )
    
    # 更新字段
    update_data = workspace_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(workspace, field, value)
    
    db.commit()
    db.refresh(workspace)
    
    logger.info(f"用户 {current_user.username} 更新工作空间: {workspace.name}")
    
    return workspace


@router.delete("/{workspace_id}", summary="删除工作空间")
async def delete_workspace(
    workspace_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除工作空间"""
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工作空间不存在"
        )
    
    # 检查是否有关联的文件或子工作空间
    if workspace.files or db.query(Workspace).filter(Workspace.parent_workspace_id == workspace_id).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无法删除包含文件或子工作空间的工作空间"
        )
    
    db.delete(workspace)
    db.commit()
    
    logger.info(f"用户 {current_user.username} 删除工作空间: {workspace.name}")
    
    return {"message": "工作空间删除成功"}


@router.post("/{workspace_id}/activate", summary="激活工作空间")
async def activate_workspace(
    workspace_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """激活指定工作空间"""
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工作空间不存在"
        )
    
    workspace.is_active = True
    db.commit()
    
    logger.info(f"用户 {current_user.username} 激活工作空间: {workspace.name}")
    
    return {"message": "工作空间已激活"}


@router.post("/{workspace_id}/deactivate", summary="停用工作空间")
async def deactivate_workspace(
    workspace_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """停用指定工作空间"""
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工作空间不存在"
        )
    
    workspace.is_active = False
    db.commit()
    
    logger.info(f"用户 {current_user.username} 停用工作空间: {workspace.name}")
    
    return {"message": "工作空间已停用"}


@router.get("/{workspace_id}/files", summary="获取工作空间关联文件")
async def get_workspace_files(
    workspace_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取工作空间关联的所有文件"""
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()
    
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="工作空间不存在"
        )
    
    return {
        "workspace_id": workspace_id,
        "workspace_name": workspace.name,
        "files": [
            {
                "id": file.id,
                "original_name": file.original_name,
                "file_type": file.file_type,
                "file_size": file.file_size,
                "is_processed": file.is_processed,
                "created_at": file.created_at
            }
            for file in workspace.files
        ]
    }