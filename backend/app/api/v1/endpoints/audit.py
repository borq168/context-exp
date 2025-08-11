"""
审计分析相关API端点
"""
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db, SessionLocal
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.audit import AuditRule, AuditTask, AuditResult, AuditRuleType, TaskStatus
from app.schemas.audit import (
    AuditRuleCreate, AuditRuleResponse,
    AuditTaskCreate, AuditTaskResponse, AuditResultResponse
)
from app.services.audit import AuditRuleService
from app.services.audit.task_service import AuditTaskService
from app.agents.modern_collaboration_manager import ModernCollaborationManager  # type: ignore
from app.services.context.session_manager import SessionManager  # type: ignore
import os
import uuid


router = APIRouter()


# ----------------------------
# 通用响应包装与映射工具
# ----------------------------
def api_response(data: Any = None, message: str = "Success", code: int = 200, success: bool = True):
    return {"code": code, "message": message, "data": data, "success": success}


def paginate(items: List[Any], total: int, skip: int, limit: int):
    page_size = max(limit, 1)
    page = skip // page_size + 1
    total_pages = (total + page_size - 1) // page_size
    return {
        "items": items,
        "total": total,
        "page": page,
        "pageSize": page_size,
        "totalPages": total_pages,
    }


def map_rule_to_config(rule: AuditRule) -> Dict[str, Any]:
    # 提取与前端期望对齐的字段
    extraction_rules = []
    try:
        if isinstance(rule.extraction_rules, list):
            extraction_rules = rule.extraction_rules
        elif isinstance(rule.extraction_rules, dict):
            # 将对象形式转换为数组的粗略映射：按键生成字段
            extraction_rules = [
                {"id": k, **(v if isinstance(v, dict) else {"field": k, "rule": str(v)})}
                for k, v in rule.extraction_rules.items()
            ]
    except Exception:
        extraction_rules = []

    return {
        "id": str(rule.id),
        "name": rule.name,
        "description": rule.description or "",
        "direction": (rule.rule_type.value if hasattr(rule.rule_type, "value") else str(rule.rule_type)) if rule.rule_type else "custom",
        "extractionRules": extraction_rules,
        "createdAt": rule.created_at.isoformat() if isinstance(rule.created_at, datetime) else str(rule.created_at),
        "updatedAt": rule.updated_at.isoformat() if isinstance(rule.updated_at, datetime) else str(rule.updated_at),
        "isActive": bool(rule.is_active),
    }


def map_direction_to_rule_type(direction: Optional[str]) -> AuditRuleType:
    if not direction:
        return AuditRuleType.CUSTOM
    lower = direction.strip().lower()
    if lower in ("financial", "finance", "财务", "财务审计"):
        return AuditRuleType.FINANCIAL
    if lower in ("compliance", "合规", "合规审计"):
        return AuditRuleType.COMPLIANCE
    if lower in ("operational", "运营", "运营审计"):
        return AuditRuleType.OPERATIONAL
    return AuditRuleType.CUSTOM


class AuditConfigCreate(BaseModel):
    name: str
    description: Optional[str] = None
    direction: Optional[str] = None
    extractionRules: Optional[List[Dict[str, Any]]] = None
    isActive: Optional[bool] = True


class AuditConfigUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    direction: Optional[str] = None
    extractionRules: Optional[List[Dict[str, Any]]] = None
    isActive: Optional[bool] = None


@router.post("/rules", response_model=AuditRuleResponse, summary="创建审计规则")
async def create_audit_rule(
    rule_data: AuditRuleCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新的审计规则"""
    # 检查规则名称是否已存在
    existing_rule = db.query(AuditRule).filter(
        AuditRule.name == rule_data.name,
        AuditRule.creator_id == current_user.id
    ).first()
    
    if existing_rule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="审计规则名称已存在"
        )
    
    # 创建新规则
    new_rule = AuditRule(
        name=rule_data.name,
        description=rule_data.description,
        rule_type=rule_data.rule_type,
        rule_definition=rule_data.rule_definition,
        extraction_rules=rule_data.extraction_rules,
        validation_rules=rule_data.validation_rules,
        priority=rule_data.priority,
        workspace_id=rule_data.workspace_id,
        creator_id=current_user.id,
        is_active=True,
        version="1.0"
    )
    
    db.add(new_rule)
    db.commit()
    db.refresh(new_rule)
    
    logger.info(f"用户 {current_user.username} 创建审计规则: {new_rule.name}")
    
    return new_rule


@router.get("/rules", response_model=List[AuditRuleResponse], summary="获取审计规则列表")
async def get_audit_rules(
    skip: int = 0,
    limit: int = 20,
    rule_type: Optional[AuditRuleType] = None,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取审计规则列表"""
    query = db.query(AuditRule).filter(AuditRule.creator_id == current_user.id)
    
    if rule_type:
        query = query.filter(AuditRule.rule_type == rule_type)
    
    if is_active is not None:
        query = query.filter(AuditRule.is_active == is_active)
    
    rules = query.offset(skip).limit(limit).all()
    return rules


# ----------------------------
# 审计配置（兼容前端）
# ----------------------------

@router.get("/configs", summary="获取审计配置列表（兼容前端）")
async def get_audit_configs(
    skip: int = 0,
    limit: int = 20,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    query = db.query(AuditRule).filter(AuditRule.creator_id == current_user.id)
    if is_active is not None:
        query = query.filter(AuditRule.is_active == is_active)
    total = query.count()
    rules = query.order_by(AuditRule.created_at.desc()).offset(skip).limit(limit).all()
    items = [map_rule_to_config(r) for r in rules]
    return api_response(paginate(items, total, skip, limit))


@router.get("/configs/{config_id}", summary="获取审计配置详情（兼容前端）")
async def get_audit_config_detail(
    config_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    rule = db.query(AuditRule).filter(
        AuditRule.id == config_id,
        AuditRule.creator_id == current_user.id,
    ).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="审计配置不存在")
    return api_response(map_rule_to_config(rule))


@router.post("/configs", summary="创建审计配置（兼容前端）")
async def create_audit_config(
    payload: AuditConfigCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    rule_type = map_direction_to_rule_type(payload.direction)
    service = AuditRuleService(db)
    # 默认规则定义模板，避免前端未提供 rule_definition 时创建失败
    rule_definition = service.get_rule_template(rule_type) or {"logic": {"conditions": [], "actions": [], "parameters": {}}}
    try:
        new_rule = service.create_rule(
            name=payload.name,
            description=payload.description or "",
            rule_type=rule_type,
            rule_definition=rule_definition,
            creator=current_user,
            extraction_rules=payload.extractionRules or [],
            validation_rules={},
            priority=1,
        )
        # 激活状态
        if payload.isActive is False:
            new_rule.is_active = False
            db.commit()
            db.refresh(new_rule)
        return api_response(map_rule_to_config(new_rule))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/configs/{config_id}", summary="更新审计配置（兼容前端）")
async def update_audit_config(
    config_id: int,
    payload: AuditConfigUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    rule = db.query(AuditRule).filter(
        AuditRule.id == config_id,
        AuditRule.creator_id == current_user.id,
    ).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="审计配置不存在")

    if payload.name is not None:
        rule.name = payload.name
    if payload.description is not None:
        rule.description = payload.description
    if payload.direction is not None:
        rule.rule_type = map_direction_to_rule_type(payload.direction)
    if payload.extractionRules is not None:
        rule.extraction_rules = payload.extractionRules
    if payload.isActive is not None:
        rule.is_active = payload.isActive

    db.commit()
    db.refresh(rule)
    return api_response(map_rule_to_config(rule))


@router.delete("/configs/{config_id}", summary="删除审计配置（兼容前端）")
async def delete_audit_config(
    config_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    service = AuditRuleService(db)
    try:
        deleted = service.delete_rule(rule_id=config_id, creator_id=current_user.id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="审计配置不存在或无法删除")
        return api_response({"id": str(config_id)})
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/configs/{config_id}/activate", summary="激活审计配置（兼容前端）")
async def activate_audit_config(
    config_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    service = AuditRuleService(db)
    ok = service.activate_rule(rule_id=config_id, creator_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="审计配置不存在")
    rule = service.get_rule(config_id, current_user.id)
    return api_response(map_rule_to_config(rule))


@router.post("/tasks", response_model=AuditTaskResponse, summary="创建审计任务")
async def create_audit_task(
    task_data: AuditTaskCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新的审计任务"""
    # 验证审计规则是否存在
    audit_rule = db.query(AuditRule).filter(
        AuditRule.id == task_data.audit_rule_id,
        AuditRule.creator_id == current_user.id
    ).first()
    
    if not audit_rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="审计规则不存在"
        )
    
    # 创建审计任务
    new_task = AuditTask(
        name=task_data.name,
        description=task_data.description,
        audit_rule_id=task_data.audit_rule_id,
        task_config=task_data.task_config,
        creator_id=current_user.id,
        status=TaskStatus.PENDING,
        progress=0.0
    )
    
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    
    # 添加后台执行任务
    # background_tasks.add_task(execute_audit_task, new_task.id, db)
    
    logger.info(f"用户 {current_user.username} 创建审计任务: {new_task.name}")
    
    return new_task


@router.get("/tasks", response_model=List[AuditTaskResponse], summary="获取审计任务列表")
async def get_audit_tasks(
    skip: int = 0,
    limit: int = 20,
    status: Optional[TaskStatus] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取审计任务列表"""
    query = db.query(AuditTask).filter(AuditTask.creator_id == current_user.id)
    
    if status:
        query = query.filter(AuditTask.status == status)
    
    tasks = query.offset(skip).limit(limit).all()
    return tasks


@router.get("/tasks/{task_id}", response_model=AuditTaskResponse, summary="获取审计任务详情")
async def get_audit_task(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取审计任务详情"""
    task = db.query(AuditTask).filter(
        AuditTask.id == task_id,
        AuditTask.creator_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="审计任务不存在"
        )
    
    return task


@router.get("/tasks/{task_id}/results", response_model=List[AuditResultResponse], summary="获取审计结果")
async def get_audit_results(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取审计任务的结果"""
    # 验证任务是否存在且属于当前用户
    task = db.query(AuditTask).filter(
        AuditTask.id == task_id,
        AuditTask.creator_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="审计任务不存在"
        )
    
    results = db.query(AuditResult).filter(AuditResult.audit_task_id == task_id).all()
    return results


@router.post("/analyze", summary="执行即时分析")
async def instant_analyze(
    file_ids: List[int],
    rule_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """对指定文件执行即时审计分析"""
    # 验证文件和规则
    from app.models.file import File
    
    files = db.query(File).filter(
        File.id.in_(file_ids),
        File.owner_id == current_user.id
    ).all()
    
    if len(files) != len(file_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="部分文件不存在或无权限访问"
        )
    
    rule = db.query(AuditRule).filter(
        AuditRule.id == rule_id,
        AuditRule.creator_id == current_user.id
    ).first()
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="审计规则不存在"
        )
    
    # TODO: 实现即时分析逻辑
    # 这里应该调用Agent进行分析
    
    return {
        "message": "分析请求已提交",
        "file_count": len(files),
        "rule_name": rule.name,
        "status": "processing"
    }


# ----------------------------
# 审计执行/结果/报告（兼容前端）
# ----------------------------

class StartAuditRequest(BaseModel):
    fileIds: List[int]
    configId: int
    executeNow: Optional[bool] = True


class ExecuteBatchRequest(BaseModel):
    taskIds: List[int]
    maxConcurrent: Optional[int] = 3


async def _execute_task_background(task_id: int, creator_id: int):
    """为后台执行创建独立会话，避免请求结束导致会话关闭。"""
    db = SessionLocal()
    try:
        service = AuditTaskService(db)
        await service.execute_task(task_id, creator_id)
    finally:
        db.close()


async def _execute_batch_background(task_ids: List[int], creator_id: int, max_concurrent: int = 3):
    db = SessionLocal()
    try:
        service = AuditTaskService(db)
        await service.execute_batch_tasks(task_ids, creator_id, max_concurrent)
    finally:
        db.close()


@router.post("/start", summary="开始审计（兼容前端）")
async def start_audit(
    payload: StartAuditRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 验证规则存在
    rule = db.query(AuditRule).filter(
        AuditRule.id == payload.configId,
        AuditRule.creator_id == current_user.id,
    ).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="审计配置不存在")

    # 创建任务（简化版）
    task = AuditTask(
        name=f"Audit - {rule.name}",
        description=f"Auto task for rule {rule.id}",
        audit_rule_id=rule.id,
        task_config={"file_ids": payload.fileIds},
        creator_id=current_user.id,
        status=TaskStatus.PENDING,
        progress=0.0,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # 可选：创建后立即执行
    if payload.executeNow:
        # 放入后台执行，避免阻塞响应
        background_tasks.add_task(_execute_task_background, task.id, current_user.id)

    logger.info(f"用户 {current_user.username} 通过兼容接口创建审计任务: {task.id}")
    return api_response({"taskId": str(task.id)})


@router.post("/tasks/{task_id}/execute", summary="执行审计任务（显式触发）")
async def execute_audit_task(
    task_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    task = db.query(AuditTask).filter(
        AuditTask.id == task_id,
        AuditTask.creator_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="审计任务不存在")

    if task.status not in [TaskStatus.PENDING, TaskStatus.FAILED]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅支持对待处理或失败任务触发执行")

    # 对失败任务先重置为待处理
    if task.status == TaskStatus.FAILED:
        service = AuditTaskService(db)
        service.retry_failed_task(task.id, current_user.id)

    background_tasks.add_task(_execute_task_background, task.id, current_user.id)

    return api_response({"taskId": str(task.id), "scheduled": True})


@router.post("/tasks/execute-batch", summary="批量执行审计任务（显式触发）")
async def execute_audit_tasks_batch(
    payload: ExecuteBatchRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 过滤出当前用户可执行且状态为 pending/failed 的任务
    valid_tasks = db.query(AuditTask).filter(
        AuditTask.id.in_(payload.taskIds),
        AuditTask.creator_id == current_user.id,
        AuditTask.status.in_([TaskStatus.PENDING, TaskStatus.FAILED]),
    ).all()

    if not valid_tasks:
        return api_response({"scheduled": False, "count": 0, "taskIds": []}, message="无可执行任务")

    # 将失败任务重置
    service = AuditTaskService(db)
    for t in valid_tasks:
        if t.status == TaskStatus.FAILED:
            service.retry_failed_task(t.id, current_user.id)

    task_ids = [t.id for t in valid_tasks]
    background_tasks.add_task(_execute_batch_background, task_ids, current_user.id, payload.maxConcurrent or 3)

    return api_response({"scheduled": True, "count": len(task_ids), "taskIds": [str(i) for i in task_ids]})


@router.post("/tasks/{task_id}/retry", summary="重试失败的审计任务")
async def retry_audit_task(
    task_id: int,
    executeNow: Optional[bool] = True,
    background_tasks: BackgroundTasks = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    service = AuditTaskService(db)
    ok = service.retry_failed_task(task_id, current_user.id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="只能重试失败的任务或任务不存在")

    if executeNow and background_tasks is not None:
        background_tasks.add_task(_execute_task_background, task_id, current_user.id)

    return api_response({"taskId": str(task_id), "scheduled": bool(executeNow)})


@router.get("/tasks/{task_id}/status", summary="查询审计任务状态")
async def get_audit_task_status(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    task = db.query(AuditTask).filter(
        AuditTask.id == task_id,
        AuditTask.creator_id == current_user.id,
    ).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="审计任务不存在")

    return api_response({
        "id": str(task.id),
        "status": task.status.value,
        "progress": task.progress,
        "errorMessage": task.error_message,
        "startedAt": task.started_at.isoformat() if task.started_at else None,
        "completedAt": task.completed_at.isoformat() if task.completed_at else None,
    })


@router.post("/tasks/{task_id}/cancel", summary="取消审计任务")
async def cancel_audit_task(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    service = AuditTaskService(db)
    ok = service.cancel_task(task_id, current_user.id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="任务不存在或状态不允许取消")
    return api_response({"taskId": str(task_id), "cancelled": True})


@router.delete("/tasks/{task_id}", summary="删除审计任务")
async def delete_audit_task_endpoint(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    service = AuditTaskService(db)
    try:
        ok = service.delete_task(task_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    return api_response({"taskId": str(task_id), "deleted": True})


@router.get("/results", summary="获取审计结果（兼容前端）")
async def get_results_compat(
    skip: int = 0,
    limit: int = 20,
    status: Optional[str] = None,
    configId: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 汇总用户的任务结果，最小可用实现
    query = db.query(AuditResult).join(AuditTask, AuditResult.audit_task_id == AuditTask.id).filter(
        AuditTask.creator_id == current_user.id
    )
    if configId:
        query = query.filter(AuditTask.audit_rule_id == configId)
    total = query.count()
    results = query.order_by(AuditResult.created_at.desc()).offset(skip).limit(limit).all()

    # 关联名称
    from app.models.file import File as FileModel
    items = []
    for r in results:
        # 取任务与规则
        task = db.query(AuditTask).filter(AuditTask.id == r.audit_task_id).first()
        rule = db.query(AuditRule).filter(AuditRule.id == task.audit_rule_id).first() if task else None
        file_rec = db.query(FileModel).filter(FileModel.id == r.source_file_id).first() if r.source_file_id else None
        items.append({
            "id": str(r.id),
            "fileId": str(r.source_file_id) if r.source_file_id else None,
            "configId": str(rule.id) if rule else None,
            "fileName": file_rec.original_name if file_rec else "",
            "configName": rule.name if rule else "",
            "extractedData": r.extracted_data or {},
            "status": "completed",  # 简化：结果存在即完成
            "createdAt": r.created_at.isoformat() if hasattr(r, "created_at") else datetime.utcnow().isoformat(),
            "completedAt": r.created_at.isoformat() if hasattr(r, "created_at") else None,
            "errorMessage": None,
        })

    return api_response(paginate(items, total, skip, limit))


@router.get("/results/{result_id}", summary="获取审计结果详情（兼容前端）")
async def get_result_detail_compat(
    result_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    r = db.query(AuditResult).join(AuditTask, AuditResult.audit_task_id == AuditTask.id).filter(
        AuditResult.id == result_id,
        AuditTask.creator_id == current_user.id,
    ).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="结果不存在")
    # 复用列表映射逻辑（简化）
    task = db.query(AuditTask).filter(AuditTask.id == r.audit_task_id).first()
    rule = db.query(AuditRule).filter(AuditRule.id == task.audit_rule_id).first() if task else None
    from app.models.file import File as FileModel
    file_rec = db.query(FileModel).filter(FileModel.id == r.source_file_id).first() if r.source_file_id else None
    item = {
        "id": str(r.id),
        "fileId": str(r.source_file_id) if r.source_file_id else None,
        "configId": str(rule.id) if rule else None,
        "fileName": file_rec.original_name if file_rec else "",
        "configName": rule.name if rule else "",
        "extractedData": r.extracted_data or {},
        "status": "completed",
        "createdAt": r.created_at.isoformat() if hasattr(r, "created_at") else datetime.utcnow().isoformat(),
        "completedAt": r.created_at.isoformat() if hasattr(r, "created_at") else None,
        "errorMessage": None,
    }
    return api_response(item)


# ----------------------------
# 指引规则 Excel 导入（不定结构，Agent 辅助解析）
# ----------------------------

class GuidelineImportResponse(BaseModel):
    previewHeaders: List[str] = []
    previewRows: List[List[str]] = []
    draftRules: Optional[List[Dict[str, Any]]] = None
    naturalSummary: Optional[str] = None
    createdCount: int = 0
    createdRuleIds: List[int] = []


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def _try_read_excel_preview(filepath: str, max_rows: int = 20, max_cols: int = 15) -> Tuple[List[str], List[List[str]]]:
    """尽力读取Excel首个工作表的表头与若干行，用于Agent提示。无依赖则返回空。"""
    headers: List[str] = []
    rows: List[List[str]] = []
    try:
        try:
            import openpyxl  # type: ignore
        except Exception:
            return headers, rows

        wb = openpyxl.load_workbook(filepath, data_only=True, read_only=True)
        ws = wb.worksheets[0]

        row_iter = ws.iter_rows(min_row=1, max_row=max_rows, values_only=True)
        first = next(row_iter, None)
        if first is None:
            return headers, rows
        headers = [str(c).strip() if c is not None else "" for c in (list(first)[:max_cols])]
        for r in row_iter:
            if r is None:
                continue
            rows.append([str(c).strip() if c is not None else "" for c in (list(r)[:max_cols])])
        return headers, rows
    except Exception as e:
        logger.warning(f"读取Excel预览失败: {e}")
        return headers, rows


def _heuristic_rules_from_preview(headers: List[str], rows: List[List[str]]) -> Optional[List[Dict[str, Any]]]:
    """基于常见列名的启发式解析生成规则草案。匹配失败则返回None。"""
    if not headers:
        return None
    # 常见中文/英文列名映射
    name_keys = {"规则名称", "名称", "name", "rule", "规则"}
    desc_keys = {"描述", "说明", "description"}
    type_keys = {"类型", "方向", "类别", "type", "rule_type"}
    logic_keys = {"条件", "检查项", "规则定义", "逻辑", "logic", "definition"}
    priority_keys = {"优先级", "priority"}

    def find_idx(keys: set) -> Optional[int]:
        for i, h in enumerate(headers):
            if (h or "").strip().lower() in {k.lower() for k in keys}:
                return i
        # 模糊包含
        for i, h in enumerate(headers):
            t = (h or "").lower()
            if any(k.lower() in t for k in keys):
                return i
        return None

    idx_name = find_idx(name_keys)
    idx_desc = find_idx(desc_keys)
    idx_type = find_idx(type_keys)
    idx_logic = find_idx(logic_keys)
    idx_prio = find_idx(priority_keys)

    if idx_name is None and idx_logic is None:
        return None

    drafts: List[Dict[str, Any]] = []
    for r in rows[:100]:
        rule_name = (r[idx_name] if idx_name is not None and idx_name < len(r) else "").strip()
        logic_val = (r[idx_logic] if idx_logic is not None and idx_logic < len(r) else "").strip()
        if not rule_name and not logic_val:
            continue
        desc_val = (r[idx_desc] if idx_desc is not None and idx_desc < len(r) else "").strip()
        type_val = (r[idx_type] if idx_type is not None and idx_type < len(r) else "").strip().lower()
        prio_val = (r[idx_prio] if idx_prio is not None and idx_prio < len(r) else "").strip()
        try:
            prio = int(prio_val) if prio_val else 1
        except Exception:
            prio = 1

        # 映射类型
        if any(k in type_val for k in ["财务", "financial", "finance"]):
            rt = AuditRuleType.FINANCIAL
        elif any(k in type_val for k in ["合规", "compliance"]):
            rt = AuditRuleType.COMPLIANCE
        elif any(k in type_val for k in ["运营", "operational"]):
            rt = AuditRuleType.OPERATIONAL
        else:
            rt = AuditRuleType.CUSTOM

        rule_def = {"logic": {"conditions": [logic_val] if logic_val else [], "actions": [], "parameters": {}}}
        drafts.append({
            "name": rule_name or f"导入规则{len(drafts)+1}",
            "description": desc_val,
            "rule_type": rt.value,
            "rule_definition": rule_def,
            "priority": prio
        })

    return drafts if drafts else None


@router.post("/rules/import-guideline", summary="导入Excel指引表并生成规则草案")
async def import_guideline_excel(
    file: UploadFile = File(...),
    createRules: bool = Form(False),
    defaultDirection: Optional[str] = Form(None),
    workspace_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 1) 保存上传文件
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名缺失")
    suffix = os.path.splitext(file.filename)[1]
    save_dir = os.path.join("uploads", "guidelines")
    _ensure_dir(save_dir)
    save_path = os.path.join(save_dir, f"{uuid.uuid4().hex}{suffix}")
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)

    # 2) 读取预览
    headers, rows = _try_read_excel_preview(save_path)

    # 3) 尝试启发式生成规则草案
    drafts = _heuristic_rules_from_preview(headers, rows) or []

    # 4) 若启发式失败，调用Agent生成自然语言总结/建议
    natural_summary: Optional[str] = None
    if not drafts:
        try:
            session_manager = SessionManager(db)
            collab = ModernCollaborationManager(session_manager)
            # 用planner生成总结与字段映射建议
            task_desc = "请阅读上传的审计指引Excel预览，推断潜在的列含义与规则结构，给出可落地的规则设计建议。"
            preview_text = {
                "file_name": file.filename,
                "headers": headers,
                "sample_rows": rows[:10],
            }
            agent_res = await collab.execute_single_agent_task(
                agent_role="planner",
                task_description=task_desc,
                task_parameters={"preview": preview_text},
                session_id=f"import_guideline_{uuid.uuid4().hex}",
                user_id=current_user.id,
            )
            if agent_res.get("success"):
                msgs = agent_res.get("result", {}).get("messages", [])
                if msgs:
                    natural_summary = "\n".join(str(m) for m in msgs[-3:])[:4000]
        except Exception as e:
            logger.warning(f"Agent 生成自然语言总结失败: {e}")

    created_ids: List[int] = []
    created_count = 0

    # 5) 可选：创建规则记录
    if createRules and drafts:
        service = AuditRuleService(db)
        for d in drafts:
            try:
                # 方向覆盖
                rt = map_direction_to_rule_type(defaultDirection) if defaultDirection else AuditRuleType(d["rule_type"]) if isinstance(d["rule_type"], AuditRuleType) else map_direction_to_rule_type(d.get("rule_type"))
            except Exception:
                rt = AuditRuleType.CUSTOM
            try:
                rule = service.create_rule(
                    name=d.get("name") or f"导入规则{created_count+1}",
                    description=d.get("description") or "",
                    rule_type=rt,
                    rule_definition=d.get("rule_definition") or {"logic": {"conditions": [], "actions": [], "parameters": {}}},
                    creator=current_user,
                    workspace=None,
                    extraction_rules=d.get("extraction_rules") or {},
                    validation_rules=d.get("validation_rules") or {},
                    priority=int(d.get("priority") or 1),
                )
                if workspace_id and rule:
                    rule.workspace_id = workspace_id
                    db.commit()
                created_ids.append(rule.id)
                created_count += 1
            except Exception as e:
                logger.warning(f"创建规则失败: {e}")

    resp = GuidelineImportResponse(
        previewHeaders=headers,
        previewRows=rows[:20],
        draftRules=drafts or None,
        naturalSummary=natural_summary,
        createdCount=created_count,
        createdRuleIds=created_ids,
    )
    return api_response(resp.dict(), message="导入分析完成")


class CreateReportRequest(BaseModel):
    resultIds: List[int]
    title: str


@router.get("/reports", summary="获取审计报告列表（兼容前端）")
async def get_reports_compat(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 最小实现：返回空列表，结构符合前端期望
    return api_response(paginate([], 0, skip, limit))


@router.post("/reports", summary="生成审计报告（兼容前端）")
async def create_report_compat(
    payload: CreateReportRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 最小实现：返回一个虚拟报告对象
    report = {
        "id": "1",
        "title": payload.title,
        "summary": "",
        "results": [],
        "statistics": {"totalFiles": 0, "processedFiles": 0, "errorFiles": 0, "extractedFields": 0},
        "createdAt": datetime.utcnow().isoformat(),
    }
    return api_response(report)


@router.get("/reports/{report_id}/export", summary="导出审计报告（兼容前端）")
async def export_report_compat(
    report_id: int,
    format: str = "pdf",
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 最小实现：返回提示信息（前端目前未实际调用下载）
    return api_response({"reportId": str(report_id), "format": format, "url": ""}, message="导出功能待实现")