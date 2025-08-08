"""
文件服务模块
"""
import os
import hashlib
from typing import Optional
from sqlalchemy.orm import Session
from loguru import logger

from app.models.file import File, FileType
from app.models.user import User


class FileService:
    """文件服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def calculate_file_hash(self, file_content: bytes) -> str:
        """计算文件MD5哈希值"""
        return hashlib.md5(file_content).hexdigest()
    
    def get_file_type(self, filename: str) -> FileType:
        """根据文件扩展名判断文件类型"""
        ext = filename.lower().split('.')[-1]
        type_mapping = {
            'pdf': FileType.PDF,
            'docx': FileType.DOCX,
            'xlsx': FileType.XLSX,
            'png': FileType.IMAGE,
            'jpg': FileType.IMAGE,
            'jpeg': FileType.IMAGE,
            'bmp': FileType.IMAGE,
            'tiff': FileType.IMAGE,
        }
        return type_mapping.get(ext, FileType.OTHER)
    
    def save_file(
        self,
        file_content: bytes,
        original_filename: str,
        owner: User,
        workspace_id: Optional[int] = None
    ) -> File:
        """保存文件到本地并创建数据库记录"""
        # 计算文件哈希
        file_hash = self.calculate_file_hash(file_content)
        
        # 检查文件是否已存在
        existing_file = self.db.query(File).filter(File.file_hash == file_hash).first()
        if existing_file:
            logger.info(f"文件已存在: {original_filename}")
            return existing_file
        
        # 生成唯一文件名
        import uuid
        unique_filename = f"{uuid.uuid4()}_{original_filename}"
        file_path = os.path.join("uploads", unique_filename)
        
        # 确保上传目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # 保存文件
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        # 创建数据库记录
        file_record = File(
            original_name=original_filename,
            file_name=unique_filename,
            file_path=file_path,
            file_size=len(file_content),
            file_type=self.get_file_type(original_filename),
            file_hash=file_hash,
            owner_id=owner.id,
            workspace_id=workspace_id
        )
        
        self.db.add(file_record)
        self.db.commit()
        self.db.refresh(file_record)
        
        logger.info(f"文件保存成功: {original_filename} -> {unique_filename}")
        return file_record
    
    def delete_file(self, file_id: int, owner_id: int) -> bool:
        """删除文件"""
        file_record = self.db.query(File).filter(
            File.id == file_id,
            File.owner_id == owner_id
        ).first()
        
        if not file_record:
            return False
        
        # 删除物理文件
        try:
            if os.path.exists(file_record.file_path):
                os.remove(file_record.file_path)
        except Exception as e:
            logger.warning(f"删除物理文件失败: {e}")
        
        # 删除数据库记录
        self.db.delete(file_record)
        self.db.commit()
        
        logger.info(f"文件删除成功: {file_record.original_name}")
        return True
    
    def get_file_by_id(self, file_id: int, owner_id: int) -> Optional[File]:
        """根据ID获取文件"""
        return self.db.query(File).filter(
            File.id == file_id,
            File.owner_id == owner_id
        ).first()
    
    def update_file_processing_status(
        self,
        file_id: int,
        is_processed: bool = False,
        ocr_processed: bool = False,
        vector_indexed: bool = False,
        extracted_text: Optional[str] = None,
        ocr_text: Optional[str] = None,
        structured_data: Optional[str] = None
    ) -> bool:
        """更新文件处理状态"""
        file_record = self.db.query(File).filter(File.id == file_id).first()
        if not file_record:
            return False
        
        if is_processed is not None:
            file_record.is_processed = is_processed
        if ocr_processed is not None:
            file_record.ocr_processed = ocr_processed
        if vector_indexed is not None:
            file_record.vector_indexed = vector_indexed
        if extracted_text is not None:
            file_record.extracted_text = extracted_text
        if ocr_text is not None:
            file_record.ocr_text = ocr_text
        if structured_data is not None:
            file_record.structured_data = structured_data
        
        self.db.commit()
        return True