"""
文件管理相关API端点
"""
import os
import hashlib
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, BackgroundTasks
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.file import File as FileModel, FileType
from app.schemas.file import FileResponse, FileUploadResponse
from app.services.file import FileService
from app.tools.ocr import get_ocr_processor
from config.settings import settings

router = APIRouter()


def get_file_type(filename: str) -> FileType:
    """根据文件名获取文件类型"""
    ext = filename.lower().split('.')[-1]
    if ext == 'pdf':
        return FileType.PDF
    elif ext == 'docx':
        return FileType.DOCX
    elif ext == 'xlsx':
        return FileType.XLSX
    elif ext in ['png', 'jpg', 'jpeg', 'bmp', 'tiff']:
        return FileType.IMAGE
    else:
        return FileType.OTHER


def calculate_file_hash(file_content: bytes) -> str:
    """计算文件哈希值"""
    return hashlib.md5(file_content).hexdigest()


async def process_file_background(
    file_id: int,
    file_path: str,
    file_type: FileType,
    db: Session
):
    """后台处理文件任务"""
    try:
        file_service = FileService(db)
        ocr_processor = get_ocr_processor()  # 使用全局单例
        
        # 根据文件类型进行处理
        if file_type in [FileType.PDF, FileType.DOCX, FileType.IMAGE]:
            # 进行OCR处理
            extracted_text = await ocr_processor.process_file(file_path, file_type)
            
            # 更新文件记录
            file_record = db.query(FileModel).filter(FileModel.id == file_id).first()
            if file_record:
                file_record.ocr_text = extracted_text
                file_record.ocr_processed = True
                file_record.is_processed = True
                db.commit()
                
        logger.info(f"文件 {file_id} 后台处理完成")
        
    except Exception as e:
        logger.error(f"文件 {file_id} 处理失败: {e}")
        # 更新错误状态
        file_record = db.query(FileModel).filter(FileModel.id == file_id).first()
        if file_record:
            file_record.is_processed = False
            db.commit()


@router.post("/upload", response_model=FileUploadResponse, summary="上传文件")
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    workspace_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """上传文件接口"""
    # 验证文件类型
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件名不能为空"
        )
    
    file_ext = file.filename.split('.')[-1].lower()
    if file_ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型: {file_ext}"
        )
    
    # 读取文件内容
    file_content = await file.read()
    
    # 验证文件大小
    if len(file_content) > settings.max_file_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件大小超过限制"
        )
    
    # 计算文件哈希
    file_hash = calculate_file_hash(file_content)
    
    # 检查文件是否已存在
    existing_file = db.query(FileModel).filter(FileModel.file_hash == file_hash).first()
    if existing_file:
        return FileUploadResponse(
            file_id=existing_file.id,
            message="文件已存在",
            is_duplicate=True
        )
    
    # 生成唯一文件名
    import uuid
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join("uploads", unique_filename)
    
    # 确保上传目录存在
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    # 保存文件
    with open(file_path, "wb") as f:
        f.write(file_content)
    
    # 创建文件记录
    file_type = get_file_type(file.filename)
    file_record = FileModel(
        original_name=file.filename,
        file_name=unique_filename,
        file_path=file_path,
        file_size=len(file_content),
        file_type=file_type,
        mime_type=file.content_type,
        file_hash=file_hash,
        owner_id=current_user.id,
        workspace_id=workspace_id,
        is_processed=False,
        ocr_processed=False,
        vector_indexed=False
    )
    
    db.add(file_record)
    db.commit()
    db.refresh(file_record)
    
    # 添加后台处理任务
    background_tasks.add_task(
        process_file_background,
        file_record.id,
        file_path,
        file_type,
        db
    )
    
    logger.info(f"用户 {current_user.username} 上传文件: {file.filename}")
    
    return FileUploadResponse(
        file_id=file_record.id,
        message="文件上传成功，正在后台处理",
        is_duplicate=False
    )


@router.get("/", response_model=List[FileResponse], summary="获取文件列表")
async def get_files(
    skip: int = 0,
    limit: int = 20,
    workspace_id: Optional[int] = None,
    file_type: Optional[FileType] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取文件列表"""
    query = db.query(FileModel).filter(FileModel.owner_id == current_user.id)
    
    if workspace_id:
        query = query.filter(FileModel.workspace_id == workspace_id)
    
    if file_type:
        query = query.filter(FileModel.file_type == file_type)
    
    files = query.offset(skip).limit(limit).all()
    return files


@router.get("/{file_id}", response_model=FileResponse, summary="获取文件详情")
async def get_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取文件详情"""
    file_record = db.query(FileModel).filter(
        FileModel.id == file_id,
        FileModel.owner_id == current_user.id
    ).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    return file_record


@router.delete("/{file_id}", summary="删除文件")
async def delete_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除文件"""
    file_record = db.query(FileModel).filter(
        FileModel.id == file_id,
        FileModel.owner_id == current_user.id
    ).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    # 删除物理文件
    try:
        if os.path.exists(file_record.file_path):
            os.remove(file_record.file_path)
    except Exception as e:
        logger.warning(f"删除物理文件失败: {e}")
    
    # 删除数据库记录
    db.delete(file_record)
    db.commit()
    
    logger.info(f"用户 {current_user.username} 删除文件: {file_record.original_name}")
    
    return {"message": "文件删除成功"}


@router.get("/{file_id}/content", summary="获取文件提取的内容")
async def get_file_content(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取文件提取的文本内容"""
    file_record = db.query(FileModel).filter(
        FileModel.id == file_id,
        FileModel.owner_id == current_user.id
    ).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    return {
        "file_id": file_id,
        "original_name": file_record.original_name,
        "extracted_text": file_record.extracted_text,
        "ocr_text": file_record.ocr_text,
        "structured_data": file_record.structured_data,
        "is_processed": file_record.is_processed,
        "ocr_processed": file_record.ocr_processed
    }


@router.get("/{file_id}/download", summary="下载文件")
async def download_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """下载指定的文件"""
    from fastapi.responses import FileResponse
    import mimetypes
    
    file_record = db.query(FileModel).filter(
        FileModel.id == file_id,
        FileModel.owner_id == current_user.id
    ).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    # 检查物理文件是否存在
    if not os.path.exists(file_record.file_path):
        logger.error(f"物理文件不存在: {file_record.file_path}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件数据不存在"
        )
    
    # 获取文件的MIME类型
    mime_type, _ = mimetypes.guess_type(file_record.original_name)
    if not mime_type:
        mime_type = "application/octet-stream"
    
    logger.info(f"用户 {current_user.username} 下载文件: {file_record.original_name}")
    
    return FileResponse(
        path=file_record.file_path,
        filename=file_record.original_name,
        media_type=mime_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{file_record.original_name}",
            "Content-Length": str(file_record.file_size)
        }
    )