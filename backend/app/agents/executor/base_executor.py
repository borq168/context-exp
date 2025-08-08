"""
基础Executor Agent实现
"""
import time
from abc import abstractmethod
from typing import Dict, Any, List, Optional
from loguru import logger

from app.agents.base import BaseAgent, AgentTask, AgentResponse, AgentType


class BaseExecutor(BaseAgent):
    """基础执行器Agent"""
    
    def __init__(self, executor_name: str):
        super().__init__(AgentType.CODE, executor_name)  # 使用CODE类型表示执行器
        self.execution_context = {}
        self.max_retry_count = 3
    
    async def execute(self, task: AgentTask) -> AgentResponse:
        """执行任务的通用流程"""
        if not self.validate_task(task):
            return AgentResponse(
                success=False,
                message="任务验证失败"
            )
        
        start_time = time.time()
        retry_count = 0
        
        while retry_count < self.max_retry_count:
            try:
                # 预处理
                await self._pre_execute(task)
                
                # 执行具体任务
                result = await self._do_execute(task)
                
                # 后处理
                final_result = await self._post_execute(task, result)
                
                execution_time = time.time() - start_time
                
                return AgentResponse(
                    success=True,
                    result=final_result,
                    message=f"任务执行成功，用时 {execution_time:.2f}秒",
                    confidence=self._calculate_confidence(final_result)
                )
                
            except Exception as e:
                retry_count += 1
                logger.warning(f"执行任务失败 (尝试 {retry_count}/{self.max_retry_count}): {e}")
                
                if retry_count >= self.max_retry_count:
                    return AgentResponse(
                        success=False,
                        message=f"任务执行失败，已重试 {retry_count} 次: {str(e)}"
                    )
                
                # 等待后重试
                await self._wait_before_retry(retry_count)
    
    async def _pre_execute(self, task: AgentTask):
        """执行前的预处理"""
        logger.info(f"开始执行任务: {task.task_id} - {task.description}")
        self.execution_context = {
            "task_id": task.task_id,
            "start_time": time.time(),
            "task_type": task.task_type,
            "parameters": task.parameters
        }
    
    @abstractmethod
    async def _do_execute(self, task: AgentTask) -> Dict[str, Any]:
        """执行具体任务 - 子类必须实现"""
        pass
    
    async def _post_execute(self, task: AgentTask, result: Dict[str, Any]) -> Dict[str, Any]:
        """执行后的后处理"""
        execution_time = time.time() - self.execution_context["start_time"]
        
        # 添加执行元数据
        result.update({
            "execution_metadata": {
                "executor": self.name,
                "task_id": task.task_id,
                "execution_time": execution_time,
                "timestamp": time.time()
            }
        })
        
        logger.info(f"任务执行完成: {task.task_id}, 用时: {execution_time:.2f}秒")
        return result
    
    def _calculate_confidence(self, result: Dict[str, Any]) -> float:
        """计算执行结果的置信度"""
        # 默认实现，子类可以重写
        if result.get("error"):
            return 0.3
        elif result.get("warnings"):
            return 0.7
        else:
            return 0.9
    
    async def _wait_before_retry(self, retry_count: int):
        """重试前等待"""
        import asyncio
        wait_time = min(2 ** retry_count, 10)  # 指数回退，最大10秒
        await asyncio.sleep(wait_time)
    
    def get_capabilities(self) -> List[str]:
        """获取基础执行器能力"""
        return [
            "task_execution",
            "error_handling", 
            "retry_mechanism",
            "result_validation",
            "performance_monitoring"
        ]
    
    def get_execution_status(self) -> Dict[str, Any]:
        """获取执行状态"""
        return {
            "executor_name": self.name,
            "execution_context": self.execution_context,
            "is_active": self.is_active,
            "available_tools": self.get_available_tools()
        }