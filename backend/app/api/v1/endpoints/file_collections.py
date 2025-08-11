"""
文件集管理相关API端点
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from loguru import logger

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.file_collection import FileCollection, FileCollectionItem
from app.models.file import File as FileModel
from app.schemas.file_collection import (
    FileCollectionCreate,
    FileCollectionUpdate,
    FileCollectionResponse,
    FileCollectionDetailResponse,
    BatchAddFilesRequest,
    BatchRemoveFilesRequest
)
from app.schemas.file import FileResponse

router = APIRouter()


@router.post("/", response_model=FileCollectionResponse, summary="创建文件集")
async def create_file_collection(
    collection_data: FileCollectionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新的文件集"""
    # 检查同名文件集是否存在
    existing = db.query(FileCollection).filter(
        FileCollection.name == collection_data.name,
        FileCollection.owner_id == current_user.id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件集名称已存在"
        )
    
    # 创建文件集
    collection = FileCollection(
        name=collection_data.name,
        description=collection_data.description,
        owner_id=current_user.id,
        workspace_id=collection_data.workspace_id
    )
    
    db.add(collection)
    db.commit()
    db.refresh(collection)
    
    logger.info(f"用户 {current_user.username} 创建文件集: {collection.name}")
    
    # 添加文件计数
    collection.file_count = 0
    collection.files = []
    
    return collection


@router.get("/", response_model=List[FileCollectionResponse], summary="获取文件集列表")
async def get_file_collections(
    skip: int = 0,
    limit: int = 20,
    workspace_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的文件集列表"""
    query = db.query(FileCollection).filter(FileCollection.owner_id == current_user.id)
    
    if workspace_id:
        query = query.filter(FileCollection.workspace_id == workspace_id)
    
    collections = query.offset(skip).limit(limit).all()
    
    # 为每个文件集添加文件计数和文件列表
    result = []
    for collection in collections:
        # 获取文件计数
        file_count = db.query(FileCollectionItem).filter(
            FileCollectionItem.collection_id == collection.id
        ).count()
        
        # 获取文件列表（限制前5个用于预览）
        files_query = db.query(FileModel).join(
            FileCollectionItem,
            FileCollectionItem.file_id == FileModel.id
        ).filter(
            FileCollectionItem.collection_id == collection.id
        ).limit(5)
        
        files = files_query.all()
        
        collection.file_count = file_count
        collection.files = [FileResponse.from_orm(f) for f in files]
        result.append(collection)
    
    return result


@router.get("/{collection_id}", response_model=FileCollectionDetailResponse, summary="获取文件集详情")
async def get_file_collection(
    collection_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取文件集详情"""
    collection = db.query(FileCollection).options(
        joinedload(FileCollection.items).joinedload(FileCollectionItem.file)
    ).filter(
        FileCollection.id == collection_id,
        FileCollection.owner_id == current_user.id
    ).first()
    
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件集不存在"
        )
    
    # 设置文件计数
    collection.file_count = len(collection.items)
    collection.files = [FileResponse.from_orm(item.file) for item in collection.items if item.file]
    
    return collection


@router.put("/{collection_id}", response_model=FileCollectionResponse, summary="更新文件集")
async def update_file_collection(
    collection_id: int,
    collection_data: FileCollectionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """更新文件集信息"""
    collection = db.query(FileCollection).filter(
        FileCollection.id == collection_id,
        FileCollection.owner_id == current_user.id
    ).first()
    
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件集不存在"
        )
    
    # 检查同名文件集
    if collection_data.name and collection_data.name != collection.name:
        existing = db.query(FileCollection).filter(
            FileCollection.name == collection_data.name,
            FileCollection.owner_id == current_user.id,
            FileCollection.id != collection_id
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件集名称已存在"
            )
    
    # 更新字段
    update_data = collection_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(collection, field, value)
    
    db.commit()
    db.refresh(collection)
    
    logger.info(f"用户 {current_user.username} 更新文件集: {collection.name}")
    
    # 添加文件计数
    file_count = db.query(FileCollectionItem).filter(
        FileCollectionItem.collection_id == collection.id
    ).count()
    collection.file_count = file_count
    collection.files = []
    
    return collection


@router.delete("/{collection_id}", summary="删除文件集")
async def delete_file_collection(
    collection_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除文件集"""
    collection = db.query(FileCollection).filter(
        FileCollection.id == collection_id,
        FileCollection.owner_id == current_user.id
    ).first()
    
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件集不存在"
        )
    
    collection_name = collection.name
    db.delete(collection)  # 会级联删除相关的 FileCollectionItem
    db.commit()
    
    logger.info(f"用户 {current_user.username} 删除文件集: {collection_name}")
    
    return {"message": "文件集删除成功"}


@router.post("/{collection_id}/files", summary="批量添加文件到文件集")
async def add_files_to_collection(
    collection_id: int,
    request: BatchAddFilesRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """批量添加文件到文件集"""
    # 检查文件集是否存在
    collection = db.query(FileCollection).filter(
        FileCollection.id == collection_id,
        FileCollection.owner_id == current_user.id
    ).first()
    
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件集不存在"
        )
    
    # 检查文件是否都属于当前用户
    files = db.query(FileModel).filter(
        FileModel.id.in_(request.file_ids),
        FileModel.owner_id == current_user.id
    ).all()
    
    if len(files) != len(request.file_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="部分文件不存在或无权访问"
        )
    
    # 获取已存在的文件关联
    existing_items = db.query(FileCollectionItem).filter(
        FileCollectionItem.collection_id == collection_id,
        FileCollectionItem.file_id.in_(request.file_ids)
    ).all()
    existing_file_ids = {item.file_id for item in existing_items}
    
    # 添加新的文件关联
    new_items = []
    for file_id in request.file_ids:
        if file_id not in existing_file_ids:
            item = FileCollectionItem(
                collection_id=collection_id,
                file_id=file_id
            )
            new_items.append(item)
    
    if new_items:
        db.add_all(new_items)
        db.commit()
        
        logger.info(f"用户 {current_user.username} 向文件集 {collection.name} 添加 {len(new_items)} 个文件")
    
    return {
        "message": f"成功添加 {len(new_items)} 个文件到文件集",
        "added_count": len(new_items),
        "skipped_count": len(request.file_ids) - len(new_items)
    }


@router.delete("/{collection_id}/files", summary="批量从文件集移除文件")
async def remove_files_from_collection(
    collection_id: int,
    request: BatchRemoveFilesRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """批量从文件集移除文件"""
    # 检查文件集是否存在
    collection = db.query(FileCollection).filter(
        FileCollection.id == collection_id,
        FileCollection.owner_id == current_user.id
    ).first()
    
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件集不存在"
        )
    
    # 删除文件关联
    deleted_count = db.query(FileCollectionItem).filter(
        FileCollectionItem.collection_id == collection_id,
        FileCollectionItem.file_id.in_(request.file_ids)
    ).delete(synchronize_session=False)
    
    db.commit()
    
    logger.info(f"用户 {current_user.username} 从文件集 {collection.name} 移除 {deleted_count} 个文件")
    
    return {
        "message": f"成功从文件集移除 {deleted_count} 个文件",
        "removed_count": deleted_count
    }


@router.get("/{collection_id}/files", response_model=List[FileResponse], summary="获取文件集中的文件")
async def get_collection_files(
    collection_id: int,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取文件集中的文件列表"""
    # 检查文件集是否存在
    collection = db.query(FileCollection).filter(
        FileCollection.id == collection_id,
        FileCollection.owner_id == current_user.id
    ).first()
    
    if not collection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件集不存在"
        )
    
    # 获取文件列表
    files = db.query(FileModel).join(
        FileCollectionItem,
        FileCollectionItem.file_id == FileModel.id
    ).filter(
        FileCollectionItem.collection_id == collection_id
    ).offset(skip).limit(limit).all()
    
    return [FileResponse.from_orm(f) for f in files]