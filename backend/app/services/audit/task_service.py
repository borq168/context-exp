"""
审计任务服务
"""
import asyncio
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from loguru import logger

from app.models.audit import AuditTask, AuditRule, TaskStatus
from app.models.user import User
from app.models.file import File
from app.agents.executor.audit_analyzer import AuditAnalysisExecutor
from app.agents.base import AgentTask


class AuditTaskService:
    """审计任务服务类"""
    
    def __init__(self, db: Session):
        self.db = db
        self.executor = AuditAnalysisExecutor()
    
    def create_task(
        self,
        name: str,
        description: str,
        audit_rule_id: int,
        creator: User,
        task_config: Optional[Dict[str, Any]] = None
    ) -> AuditTask:
        """创建审计任务"""
        # 验证审计规则
        audit_rule = self.db.query(AuditRule).filter(
            AuditRule.id == audit_rule_id,
            AuditRule.creator_id == creator.id,
            AuditRule.is_active == True
        ).first()
        
        if not audit_rule:
            raise ValueError("审计规则不存在或未激活")
        
        # 创建任务
        task = AuditTask(
            name=name,
            description=description,
            audit_rule_id=audit_rule_id,
            creator_id=creator.id,
            task_config=task_config or {},
            status=TaskStatus.PENDING,
            progress=0.0
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        logger.info(f"创建审计任务: {name} (规则: {audit_rule.name})")
        return task
    
    def get_task(self, task_id: int, creator_id: int) -> Optional[AuditTask]:
        """获取审计任务"""
        return self.db.query(AuditTask).filter(
            AuditTask.id == task_id,
            AuditTask.creator_id == creator_id
        ).first()
    
    def get_tasks_by_status(
        self,
        status: TaskStatus,
        creator_id: int,
        skip: int = 0,
        limit: int = 20
    ) -> List[AuditTask]:
        """按状态获取审计任务"""
        return self.db.query(AuditTask).filter(
            AuditTask.status == status,
            AuditTask.creator_id == creator_id
        ).order_by(AuditTask.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_tasks_by_rule(
        self,
        rule_id: int,
        creator_id: int,
        skip: int = 0,
        limit: int = 20
    ) -> List[AuditTask]:
        """按规则获取审计任务"""
        return self.db.query(AuditTask).filter(
            AuditTask.audit_rule_id == rule_id,
            AuditTask.creator_id == creator_id
        ).order_by(AuditTask.created_at.desc()).offset(skip).limit(limit).all()
    
    def update_task_status(
        self,
        task_id: int,
        creator_id: int,
        status: TaskStatus,
        progress: Optional[float] = None,
        error_message: Optional[str] = None
    ) -> Optional[AuditTask]:
        """更新任务状态"""
        task = self.get_task(task_id, creator_id)
        if not task:
            return None
        
        old_status = task.status
        task.status = status
        
        if progress is not None:
            task.progress = max(0.0, min(100.0, progress))
        
        if error_message:
            task.error_message = error_message
        
        # 更新时间戳
        if status == TaskStatus.RUNNING and old_status == TaskStatus.PENDING:
            task.started_at = datetime.utcnow()
        elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            task.completed_at = datetime.utcnow()
            if status == TaskStatus.COMPLETED:
                task.progress = 100.0
        
        self.db.commit()
        self.db.refresh(task)
        
        logger.info(f"任务状态更新: {task.name} {old_status.value} -> {status.value}")
        return task
    
    async def execute_task(self, task_id: int, creator_id: int) -> Dict[str, Any]:
        """执行审计任务"""
        task = self.get_task(task_id, creator_id)
        if not task:
            raise ValueError("任务不存在")
        
        if task.status != TaskStatus.PENDING:
            raise ValueError(f"任务状态错误: {task.status.value}")
        
        try:
            # 更新任务状态为运行中
            self.update_task_status(task_id, creator_id, TaskStatus.RUNNING, 0.0)
            
            # 准备执行参数
            execution_params = await self._prepare_execution_params(task)
            
            # 创建Agent任务
            agent_task = AgentTask(
                task_id=str(task.id),
                task_type="apply_audit_rules",
                description=task.description,
                parameters=execution_params
            )
            
            # 执行任务
            logger.info(f"开始执行审计任务: {task.name}")
            result = await self.executor.execute(agent_task)
            
            if result.success:
                # 保存执行结果
                await self._save_execution_results(task, result.result)
                
                # 更新任务状态为完成
                self.update_task_status(task_id, creator_id, TaskStatus.COMPLETED, 100.0)
                
                logger.info(f"审计任务执行成功: {task.name}")
                return {
                    "success": True,
                    "task_id": task_id,
                    "result": result.result,
                    "message": "任务执行成功"
                }
            else:
                # 更新任务状态为失败
                self.update_task_status(
                    task_id, creator_id, TaskStatus.FAILED, 
                    error_message=result.message
                )
                
                logger.error(f"审计任务执行失败: {task.name} - {result.message}")
                return {
                    "success": False,
                    "task_id": task_id,
                    "error": result.message,
                    "message": "任务执行失败"
                }
        
        except Exception as e:
            # 更新任务状态为失败
            error_msg = str(e)
            self.update_task_status(
                task_id, creator_id, TaskStatus.FAILED,
                error_message=error_msg
            )
            
            logger.error(f"审计任务执行异常: {task.name} - {error_msg}")
            return {
                "success": False,
                "task_id": task_id,
                "error": error_msg,
                "message": "任务执行异常"
            }
    
    async def execute_batch_tasks(
        self,
        task_ids: List[int],
        creator_id: int,
        max_concurrent: int = 3
    ) -> List[Dict[str, Any]]:
        """批量执行审计任务"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def execute_single_task(task_id):
            async with semaphore:
                return await self.execute_task(task_id, creator_id)
        
        # 并发执行任务
        tasks = [execute_single_task(task_id) for task_id in task_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "success": False,
                    "task_id": task_ids[i],
                    "error": str(result),
                    "message": "任务执行异常"
                })
            else:
                processed_results.append(result)
        
        # 统计结果
        successful = sum(1 for r in processed_results if r.get("success"))
        failed = len(processed_results) - successful
        
        logger.info(f"批量执行审计任务完成: 成功 {successful}, 失败 {failed}")
        
        return processed_results
    
    def cancel_task(self, task_id: int, creator_id: int) -> bool:
        """取消审计任务"""
        task = self.get_task(task_id, creator_id)
        if not task:
            return False
        
        if task.status not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
            return False
        
        self.update_task_status(task_id, creator_id, TaskStatus.CANCELLED)
        logger.info(f"取消审计任务: {task.name}")
        return True
    
    def delete_task(self, task_id: int, creator_id: int) -> bool:
        """删除审计任务"""
        task = self.get_task(task_id, creator_id)
        if not task:
            return False
        
        # 只能删除已完成、失败或取消的任务
        if task.status in [TaskStatus.PENDING, TaskStatus.RUNNING]:
            raise ValueError("无法删除进行中的任务")
        
        # 删除相关的审计结果
        for result in task.audit_results:
            self.db.delete(result)
        
        self.db.delete(task)
        self.db.commit()
        
        logger.info(f"删除审计任务: {task.name}")
        return True
    
    def get_task_results(self, task_id: int, creator_id: int) -> List[Dict[str, Any]]:
        """获取任务执行结果"""
        task = self.get_task(task_id, creator_id)
        if not task:
            return []
        
        results = []
        for audit_result in task.audit_results:
            results.append({
                "id": audit_result.id,
                "result_type": audit_result.result_type,
                "extracted_data": audit_result.extracted_data,
                "analysis_result": audit_result.analysis_result,
                "findings": audit_result.findings,
                "recommendations": audit_result.recommendations,
                "confidence_score": audit_result.confidence_score,
                "risk_level": audit_result.risk_level,
                "created_at": audit_result.created_at.isoformat() if audit_result.created_at else None
            })
        
        return results
    
    def get_task_statistics(self, creator_id: int) -> Dict[str, Any]:
        """获取任务统计信息"""
        # 按状态统计
        status_counts = {}
        for status in TaskStatus:
            count = self.db.query(AuditTask).filter(
                AuditTask.creator_id == creator_id,
                AuditTask.status == status
            ).count()
            status_counts[status.value] = count
        
        # 总体统计
        total_tasks = sum(status_counts.values())
        
        # 最近任务
        recent_tasks = self.db.query(AuditTask).filter(
            AuditTask.creator_id == creator_id
        ).order_by(AuditTask.created_at.desc()).limit(5).all()
        
        return {
            "total_tasks": total_tasks,
            "status_distribution": status_counts,
            "success_rate": status_counts.get("completed", 0) / total_tasks if total_tasks > 0 else 0,
            "recent_tasks": [
                {
                    "id": task.id,
                    "name": task.name,
                    "status": task.status.value,
                    "created_at": task.created_at.isoformat() if task.created_at else None
                }
                for task in recent_tasks
            ]
        }
    
    async def _prepare_execution_params(self, task: AuditTask) -> Dict[str, Any]:
        """准备执行参数"""
        audit_rule = task.audit_rule
        task_config = task.task_config or {}
        
        # 基础参数
        params = {
            "rules": [{
                "id": audit_rule.id,
                "name": audit_rule.name,
                "rule_type": audit_rule.rule_type.value,
                "rule_definition": audit_rule.rule_definition,
                "extraction_rules": audit_rule.extraction_rules,
                "validation_rules": audit_rule.validation_rules
            }],
            "task_config": task_config
        }
        
        # 添加数据源
        if "file_ids" in task_config:
            # 获取文件数据
            file_ids = task_config["file_ids"]
            files = self.db.query(File).filter(
                File.id.in_(file_ids),
                File.owner_id == task.creator_id
            ).all()
            
            params["data"] = {}
            for file in files:
                # 这里应该读取文件内容，暂时使用文件路径
                params["data"][f"file_{file.id}"] = {
                    "path": file.file_path,
                    "type": file.file_type.value,
                    "extracted_text": file.extracted_text or "",
                    "metadata": {
                        "original_name": file.original_name,
                        "file_size": file.file_size,
                        "is_processed": file.is_processed
                    }
                }
        
        return params
    
    async def _save_execution_results(self, task: AuditTask, result: Dict[str, Any]):
        """保存执行结果"""
        from app.models.audit import AuditResult
        
        # 创建审计结果记录
        audit_result = AuditResult(
            audit_task_id=task.id,
            result_type="audit_analysis",
            extracted_data=result.get("extracted_data", {}),
            analysis_result=result.get("analysis_results", {}),
            findings=result.get("findings", []),
            recommendations=result.get("recommendations", []),
            confidence_score=result.get("confidence_score", 0.0),
            risk_level=result.get("risk_level", "unknown")
        )
        
        # 如果有源文件信息，关联源文件
        if "source_files" in result:
            for file_info in result["source_files"]:
                if "file_id" in file_info:
                    # 为每个源文件创建单独的结果记录
                    file_result = AuditResult(
                        audit_task_id=task.id,
                        source_file_id=file_info["file_id"],
                        result_type="file_analysis",
                        extracted_data=file_info.get("extracted_data", {}),
                        analysis_result=file_info.get("analysis_result", {}),
                        findings=file_info.get("findings", []),
                        recommendations=file_info.get("recommendations", []),
                        confidence_score=file_info.get("confidence_score", 0.0),
                        risk_level=file_info.get("risk_level", "unknown")
                    )
                    self.db.add(file_result)
        
        self.db.add(audit_result)
        self.db.commit()
        
        logger.info(f"保存审计结果: 任务 {task.name}")
    
    def retry_failed_task(self, task_id: int, creator_id: int) -> bool:
        """重试失败的任务"""
        task = self.get_task(task_id, creator_id)
        if not task:
            return False
        
        if task.status != TaskStatus.FAILED:
            raise ValueError("只能重试失败的任务")
        
        # 重置任务状态
        task.status = TaskStatus.PENDING
        task.progress = 0.0
        task.error_message = None
        task.started_at = None
        task.completed_at = None
        
        self.db.commit()
        
        logger.info(f"重试审计任务: {task.name}")
        return True