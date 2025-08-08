"""
审计分析相关API端点
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.audit import AuditRule, AuditTask, AuditResult, AuditRuleType, TaskStatus
from app.schemas.audit import (
    AuditRuleCreate, AuditRuleResponse,
    AuditTaskCreate, AuditTaskResponse, AuditResultResponse
)
from app.services.audit import AuditRuleService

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


@router.post("/start", summary="开始审计（兼容前端）")
async def start_audit(
    payload: StartAuditRequest,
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
    logger.info(f"用户 {current_user.username} 通过兼容接口创建审计任务: {task.id}")
    return api_response({"taskId": str(task.id)})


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