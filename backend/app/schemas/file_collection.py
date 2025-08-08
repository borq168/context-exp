"""
文件集相关数据传输对象
"""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from .file import FileResponse


class FileCollectionItemBase(BaseModel):
    """文件集项目基础模型"""
    file_id: int


class FileCollectionItemCreate(FileCollectionItemBase):
    """创建文件集项目请求"""
    pass


class FileCollectionItemResponse(FileCollectionItemBase):
    """文件集项目响应"""
    id: int
    collection_id: int
    added_at: datetime
    file: Optional[FileResponse] = None

    class Config:
        from_attributes = True


class FileCollectionBase(BaseModel):
    """文件集基础模型"""
    name: str = Field(..., min_length=1, max_length=100, description="文件集名称")
    description: Optional[str] = Field(None, max_length=1000, description="文件集描述")


class FileCollectionCreate(FileCollectionBase):
    """创建文件集请求"""
    workspace_id: Optional[int] = None


class FileCollectionUpdate(BaseModel):
    """更新文件集请求"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)


class FileCollectionResponse(FileCollectionBase):
    """文件集响应"""
    id: int
    owner_id: int
    workspace_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    file_count: int = 0
    files: List[FileResponse] = []

    class Config:
        from_attributes = True


class FileCollectionDetailResponse(FileCollectionResponse):
    """文件集详情响应"""
    items: List[FileCollectionItemResponse] = []


class BatchAddFilesRequest(BaseModel):
    """批量添加文件到文件集请求"""
    file_ids: List[int] = Field(..., min_items=1, description="文件ID列表")


class BatchRemoveFilesRequest(BaseModel):
    """批量从文件集移除文件请求"""
    file_ids: List[int] = Field(..., min_items=1, description="文件ID列表")