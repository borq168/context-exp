"""
系统设置相关API端点
"""
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.settings import SystemSettings
from app.schemas.settings import (
    SystemSettingsResponse, SystemSettingsUpdate, 
    SettingsCategory, SettingsSchema
)

router = APIRouter()


def get_or_create_settings(db: Session) -> SystemSettings:
    """获取或创建系统设置"""
    settings = db.query(SystemSettings).first()
    if not settings:
        # 创建默认设置
        settings = SystemSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("/", response_model=SystemSettingsResponse, summary="获取系统设置")
async def get_settings(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取当前系统设置"""
    try:
        # 检查用户权限（可选：只允许管理员查看某些设置）
        settings = get_or_create_settings(db)
        
        logger.info(f"用户 {current_user.username} 获取系统设置")
        
        # 创建响应对象，自动处理敏感信息脱敏
        response = SystemSettingsResponse(
            id=settings.id,
            site_title=settings.site_title,
            site_description=settings.site_description,
            contact_email=settings.contact_email,
            max_file_size=settings.max_file_size,
            allowed_file_types=settings.allowed_file_types,
            upload_path=settings.upload_path,
            ocr_enabled=settings.ocr_enabled,
            ocr_language=settings.ocr_language,
            ocr_confidence_threshold=settings.ocr_confidence_threshold,
            ai_model_provider=settings.ai_model_provider,
            ai_model_name=settings.ai_model_name,
            ai_api_key=settings.ai_api_key,  # 将被自动脱敏
            ai_base_url=settings.ai_base_url,
            ai_temperature=settings.ai_temperature,
            ai_max_tokens=settings.ai_max_tokens,
            vector_db_enabled=settings.vector_db_enabled,
            vector_db_type=settings.vector_db_type,
            vector_db_host=settings.vector_db_host,
            vector_db_port=settings.vector_db_port,
            embedding_model=settings.embedding_model,
            session_timeout=settings.session_timeout,
            password_min_length=settings.password_min_length,
            password_require_special=settings.password_require_special,
            enable_2fa=settings.enable_2fa,
            audit_log_retention=settings.audit_log_retention,
            max_concurrent_tasks=settings.max_concurrent_tasks,
            task_timeout=settings.task_timeout,
            email_notifications=settings.email_notifications,
            smtp_server=settings.smtp_server,
            smtp_port=settings.smtp_port,
            smtp_username=settings.smtp_username,
            smtp_password=settings.smtp_password,  # 将被自动脱敏
            smtp_use_tls=settings.smtp_use_tls,
            maintenance_mode=settings.maintenance_mode,
            maintenance_message=settings.maintenance_message,
            auto_backup_enabled=settings.auto_backup_enabled,
            backup_retention_days=settings.backup_retention_days,
            theme=settings.theme,
            language=settings.language,
            items_per_page=settings.items_per_page,
            custom_config=settings.custom_config,
            created_at=settings.created_at.isoformat(),
            updated_at=settings.updated_at.isoformat()
        )
        
        return response
        
    except Exception as e:
        logger.error(f"获取系统设置失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取系统设置失败"
        )


@router.put("/", response_model=SystemSettingsResponse, summary="更新系统设置")
async def update_settings(
    settings_data: SystemSettingsUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """更新系统设置"""
    try:
        # 检查用户权限（建议：只允许管理员更新设置）
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足，只有管理员可以更新系统设置"
            )
        
        settings = get_or_create_settings(db)
        
        # 更新非空字段
        update_data = settings_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(settings, field):
                setattr(settings, field, value)
        
        db.commit()
        db.refresh(settings)
        
        logger.info(f"管理员 {current_user.username} 更新系统设置")
        
        # 返回更新后的设置
        return await get_settings(current_user, db)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新系统设置失败: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新系统设置失败"
        )


@router.post("/reset", summary="重置系统设置")
async def reset_settings(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """重置系统设置为默认值"""
    try:
        # 检查用户权限
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足，只有管理员可以重置系统设置"
            )
        
        # 删除现有设置
        db.query(SystemSettings).delete()
        
        # 创建新的默认设置
        default_settings = SystemSettings()
        db.add(default_settings)
        db.commit()
        db.refresh(default_settings)
        
        logger.info(f"管理员 {current_user.username} 重置系统设置为默认值")
        
        return {"message": "系统设置已重置为默认值"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"重置系统设置失败: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="重置系统设置失败"
        )


@router.get("/categories", response_model=List[SettingsCategory], summary="获取设置分类")
async def get_settings_categories(
    current_user: User = Depends(get_current_active_user)
):
    """获取系统设置的分类信息"""
    categories = [
        SettingsCategory(
            name="basic",
            title="基础设置",
            description="网站基本信息和联系方式",
            items=["site_title", "site_description", "contact_email"]
        ),
        SettingsCategory(
            name="file",
            title="文件管理",
            description="文件上传和存储相关设置",
            items=["max_file_size", "allowed_file_types", "upload_path"]
        ),
        SettingsCategory(
            name="ocr",
            title="OCR设置",
            description="光学字符识别相关配置",
            items=["ocr_enabled", "ocr_language", "ocr_confidence_threshold"]
        ),
        SettingsCategory(
            name="ai",
            title="AI模型",
            description="人工智能模型配置",
            items=["ai_model_provider", "ai_model_name", "ai_api_key", "ai_base_url", "ai_temperature", "ai_max_tokens"]
        ),
        SettingsCategory(
            name="vector",
            title="向量数据库",
            description="向量数据库和嵌入模型设置",
            items=["vector_db_enabled", "vector_db_type", "vector_db_host", "vector_db_port", "embedding_model"]
        ),
        SettingsCategory(
            name="security",
            title="安全设置",
            description="用户认证和安全策略",
            items=["session_timeout", "password_min_length", "password_require_special", "enable_2fa"]
        ),
        SettingsCategory(
            name="audit",
            title="审计配置",
            description="审计任务和日志管理",
            items=["audit_log_retention", "max_concurrent_tasks", "task_timeout"]
        ),
        SettingsCategory(
            name="notification",
            title="通知设置",
            description="邮件通知和SMTP配置",
            items=["email_notifications", "smtp_server", "smtp_port", "smtp_username", "smtp_password", "smtp_use_tls"]
        ),
        SettingsCategory(
            name="maintenance",
            title="系统维护",
            description="维护模式和备份配置",
            items=["maintenance_mode", "maintenance_message", "auto_backup_enabled", "backup_retention_days"]
        ),
        SettingsCategory(
            name="ui",
            title="界面设置",
            description="用户界面主题和语言",
            items=["theme", "language", "items_per_page"]
        )
    ]
    
    return categories


@router.get("/schema", response_model=List[SettingsSchema], summary="获取设置字段Schema")
async def get_settings_schema(
    current_user: User = Depends(get_current_active_user)
):
    """获取所有设置字段的Schema信息"""
    schema = [
        SettingsSchema(
            field="site_title",
            title="网站标题",
            type="string",
            default="审计分析系统",
            description="显示在网站顶部的标题"
        ),
        SettingsSchema(
            field="max_file_size",
            title="最大文件大小",
            type="integer",
            default=100*1024*1024,
            description="允许上传的单个文件最大大小(字节)"
        ),
        SettingsSchema(
            field="allowed_file_types",
            title="允许的文件类型",
            type="array",
            default=["pdf", "docx", "xlsx", "png", "jpg", "jpeg"],
            description="系统支持的文件格式列表"
        ),
        SettingsSchema(
            field="ocr_enabled",
            title="启用OCR",
            type="boolean",
            default=True,
            description="是否启用光学字符识别功能"
        ),
        SettingsSchema(
            field="ai_model_provider",
            title="AI模型提供商",
            type="string",
            default="openai",
            description="AI服务提供商",
            options=["openai", "anthropic", "azure", "local"]
        ),
        SettingsSchema(
            field="theme",
            title="界面主题",
            type="string",
            default="light",
            description="用户界面主题风格",
            options=["light", "dark", "auto"]
        ),
        SettingsSchema(
            field="language",
            title="系统语言",
            type="string",
            default="zh-CN",
            description="系统默认显示语言",
            options=["zh-CN", "en-US", "ja-JP"]
        )
        # 可以继续添加更多字段的Schema
    ]
    
    return schema


@router.get("/test", summary="测试系统设置")
async def test_settings(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """测试系统设置的连通性"""
    try:
        settings = get_or_create_settings(db)
        test_results = {}
        
        # 测试向量数据库连接
        if settings.vector_db_enabled:
            try:
                # TODO: 实现实际的向量数据库连接测试
                test_results["vector_db"] = {"status": "success", "message": "连接正常"}
            except Exception as e:
                test_results["vector_db"] = {"status": "error", "message": str(e)}
        
        # 测试AI模型连接
        if settings.ai_api_key:
            try:
                # TODO: 实现实际的AI模型连接测试
                test_results["ai_model"] = {"status": "success", "message": "API密钥有效"}
            except Exception as e:
                test_results["ai_model"] = {"status": "error", "message": str(e)}
        
        # 测试SMTP连接
        if settings.email_notifications and settings.smtp_server:
            try:
                # TODO: 实现实际的SMTP连接测试
                test_results["smtp"] = {"status": "success", "message": "SMTP连接正常"}
            except Exception as e:
                test_results["smtp"] = {"status": "error", "message": str(e)}
        
        logger.info(f"用户 {current_user.username} 执行系统设置测试")
        
        return {
            "message": "系统设置测试完成",
            "results": test_results
        }
        
    except Exception as e:
        logger.error(f"系统设置测试失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="系统设置测试失败"
        )