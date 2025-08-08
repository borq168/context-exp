"""
现代化Agent协作管理器
基于StateGraph和现代化Agent架构
"""
import asyncio
import uuid
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from loguru import logger

from app.agents.graph import get_workflow_manager, AuditWorkflowManager
from app.agents.state import (
    AuditState, TaskInput, AgentOutput, StateManager, StateAdapter
)
from app.agents.modern_agents import AgentFactory, LegacyAgentAdapter
from app.services.context.session_manager import SessionManager


class ModernCollaborationManager:
    """现代化Agent协作管理器"""
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        self.workflow_manager = get_workflow_manager()
        self.agent_factory = AgentFactory()
        self.active_tasks = {}
    
    async def execute_collaborative_task(
        self,
        task_description: str,
        task_parameters: Dict[str, Any],
        session_id: str,
        user_id: int,
        workspace_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        执行协作任务 - 现代化版本
        使用StateGraph工作流和预构建Agent
        """
        task_id = str(uuid.uuid4())
        
        try:
            logger.info(f"开始现代化协作任务: {task_id}")
            
            # 记录任务开始
            task_context = {
                "task_id": task_id,
                "session_id": session_id,
                "user_id": user_id,
                "workspace_id": workspace_id,
                "task_description": task_description,
                "task_parameters": task_parameters,
                "started_at": datetime.utcnow().isoformat(),
                "status": "running",
                "workflow_type": "modern_stategraph"
            }
            
            self.active_tasks[task_id] = task_context
            
            # 执行StateGraph工作流
            workflow_result = await self.workflow_manager.execute_workflow(
                task_description=task_description,
                task_parameters=task_parameters,
                session_id=session_id,
                user_id=user_id,
                workspace_id=workspace_id
            )
            
            if workflow_result["success"]:
                # 处理成功结果
                final_state = workflow_result["final_state"]
                
                # 保存结果到会话
                await self._save_workflow_result(
                    session_id, task_id, final_state, workflow_result
                )
                
                # 更新任务状态
                task_context["status"] = "completed"
                task_context["completed_at"] = datetime.utcnow().isoformat()
                
                # 生成响应
                response = {
                    "success": True,
                    "task_id": task_id,
                    "workflow_result": workflow_result,
                    "final_state": final_state,
                    "execution_summary": {
                        "total_agents": len(final_state.get("agents_involved", [])),
                        "execution_steps": len(final_state.get("execution_steps", [])),
                        "task_status": final_state.get("task_status"),
                        "workflow_type": "StateGraph"
                    },
                    "legacy_compatible": self._create_legacy_response(final_state)
                }
                
                logger.info(f"现代化协作任务完成: {task_id}")
                return response
            else:
                # 处理失败情况
                return self._create_failure_response(
                    task_id, 
                    "StateGraph工作流执行失败", 
                    workflow_result.get("message", "未知错误")
                )
                
        except Exception as e:
            logger.error(f"现代化协作任务异常 {task_id}: {e}")
            return self._create_failure_response(
                task_id, 
                "协作任务执行异常", 
                str(e)
            )
        finally:
            # 清理活跃任务记录
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]
    
    async def execute_single_agent_task(
        self,
        agent_role: str,
        task_description: str,
        task_parameters: Dict[str, Any],
        session_id: str,
        user_id: int
    ) -> Dict[str, Any]:
        """
        执行单个Agent任务
        用于直接调用特定Agent
        """
        try:
            from app.agents.state import AgentRole as Role
            
            # 转换角色字符串
            role_mapping = {
                "planner": Role.PLANNER,
                "file_processor": Role.FILE_PROCESSOR,
                "audit_analyzer": Role.AUDIT_ANALYZER,
                "data_extractor": Role.DATA_EXTRACTOR,
                "report_generator": Role.REPORT_GENERATOR
            }
            
            agent_role_enum = role_mapping.get(agent_role.lower())
            if not agent_role_enum:
                return {
                    "success": False,
                    "message": f"不支持的Agent角色: {agent_role}"
                }
            
            # 创建Agent
            agent = self.agent_factory.create_agent(agent_role_enum)
            
            # 创建初始状态
            task_input = TaskInput(
                task_description=task_description,
                task_parameters=task_parameters,
                session_id=session_id,
                user_id=user_id
            )
            
            initial_state = StateManager.create_initial_state(task_input)
            
            # 执行Agent
            final_state = await agent.execute(initial_state)
            
            # 生成响应
            return {
                "success": final_state["task_status"] != "failed",
                "agent": agent.name,
                "role": agent_role,
                "result": {
                    "messages": [msg.content for msg in final_state["messages"]],
                    "execution_steps": final_state["execution_steps"],
                    "error_log": final_state["error_log"]
                },
                "execution_time": len(final_state["execution_steps"]) * 0.5
            }
            
        except Exception as e:
            logger.error(f"单Agent任务执行失败: {e}")
            return {
                "success": False,
                "message": f"Agent执行异常: {str(e)}"
            }
    
    async def get_workflow_status(self, session_id: str) -> Dict[str, Any]:
        """获取工作流状态"""
        try:
            status = await self.workflow_manager.get_workflow_status(session_id)
            
            if status["success"]:
                state = status["state"]
                return {
                    "success": True,
                    "workflow_status": {
                        "task_id": state.get("task_id"),
                        "task_status": state.get("task_status"),
                        "current_agent": state.get("current_agent"),
                        "agents_involved": state.get("agents_involved", []),
                        "execution_steps": len(state.get("execution_steps", [])),
                        "error_count": len(state.get("error_log", [])),
                        "updated_at": state.get("updated_at")
                    },
                    "next_steps": status.get("next_steps", [])
                }
            else:
                return status
                
        except Exception as e:
            logger.error(f"获取工作流状态失败: {e}")
            return {
                "success": False,
                "message": f"状态查询失败: {str(e)}"
            }
    
    async def cancel_workflow(self, session_id: str) -> Dict[str, Any]:
        """取消工作流执行"""
        try:
            # 这里可以实现工作流取消逻辑
            # 目前LangGraph的取消功能相对有限
            logger.info(f"取消工作流请求: {session_id}")
            
            return {
                "success": True,
                "message": "工作流取消请求已记录",
                "session_id": session_id
            }
            
        except Exception as e:
            logger.error(f"取消工作流失败: {e}")
            return {
                "success": False,
                "message": f"取消失败: {str(e)}"
            }
    
    def get_agent_capabilities(self) -> Dict[str, Dict[str, Any]]:
        """获取所有Agent的能力信息"""
        try:
            return self.agent_factory.get_agent_info()
        except Exception as e:
            logger.error(f"获取Agent能力失败: {e}")
            return {}
    
    def get_active_tasks(self) -> Dict[str, Dict[str, Any]]:
        """获取活跃任务列表"""
        return self.active_tasks.copy()
    
    async def _save_workflow_result(
        self,
        session_id: str,
        task_id: str,
        final_state: AuditState,
        workflow_result: Dict[str, Any]
    ):
        """保存工作流结果到会话"""
        try:
            # 保存详细结果
            await self.session_manager.set_context(
                session_id,
                f"workflow_result_{task_id}",
                {
                    "task_id": task_id,
                    "final_state": final_state,
                    "workflow_result": workflow_result,
                    "saved_at": datetime.utcnow().isoformat()
                },
                context_type="workflow_result",
                is_persistent=True
            )
            
            # 更新会话统计
            stats = await self.session_manager.get_context(
                session_id, "modern_workflow_stats"
            ) or {
                "total_workflows": 0,
                "successful_workflows": 0,
                "total_agents_used": 0,
                "workflow_types": []
            }
            
            stats["total_workflows"] += 1
            if final_state.get("task_status") == "completed":
                stats["successful_workflows"] += 1
            
            stats["total_agents_used"] += len(final_state.get("agents_involved", []))
            stats["workflow_types"].append("StateGraph")
            
            await self.session_manager.set_context(
                session_id,
                "modern_workflow_stats", 
                stats,
                context_type="session_stats"
            )
            
            logger.info(f"工作流结果已保存: {task_id}")
            
        except Exception as e:
            logger.error(f"保存工作流结果失败: {e}")
    
    def _create_legacy_response(self, final_state: AuditState) -> Dict[str, Any]:
        """创建与旧系统兼容的响应格式"""
        return LegacyAgentAdapter.adapt_legacy_response(final_state)
    
    def _create_failure_response(
        self, 
        task_id: str, 
        message: str, 
        error: str
    ) -> Dict[str, Any]:
        """创建失败响应"""
        return {
            "success": False,
            "task_id": task_id,
            "message": message,
            "error": error,
            "timestamp": datetime.utcnow().isoformat(),
            "workflow_type": "StateGraph"
        }


# 混合模式管理器 - 支持新旧两种模式
class HybridCollaborationManager:
    """混合模式协作管理器，支持新旧两种Agent模式"""
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        
        # 现代化管理器
        self.modern_manager = ModernCollaborationManager(session_manager)
        
        # 遗留管理器（从原有代码导入）
        from app.agents.collaboration_manager import CollaborationManager
        self.legacy_manager = CollaborationManager(session_manager)
    
    async def execute_collaborative_task(
        self,
        task_description: str,
        task_parameters: Dict[str, Any],
        session_id: str,
        user_id: int,
        workspace_id: Optional[int] = None,
        use_modern: bool = True
    ) -> Dict[str, Any]:
        """
        执行协作任务 - 支持新旧两种模式
        
        Args:
            use_modern: True使用现代化StateGraph模式，False使用遗留模式
        """
        if use_modern:
            logger.info("使用现代化StateGraph工作流")
            return await self.modern_manager.execute_collaborative_task(
                task_description, task_parameters, session_id, user_id, workspace_id
            )
        else:
            logger.info("使用遗留协作管理器")
            return await self.legacy_manager.execute_collaborative_task(
                task_description, task_parameters, session_id, user_id
            )
    
    async def get_comparison_result(
        self,
        task_description: str,
        task_parameters: Dict[str, Any],
        session_id: str,
        user_id: int
    ) -> Dict[str, Any]:
        """
        同时执行新旧两种模式并比较结果
        用于测试和验证
        """
        try:
            # 并行执行两种模式
            modern_task = self.modern_manager.execute_collaborative_task(
                task_description, task_parameters, f"{session_id}_modern", user_id
            )
            
            legacy_task = self.legacy_manager.execute_collaborative_task(
                task_description, task_parameters, f"{session_id}_legacy", user_id
            )
            
            modern_result, legacy_result = await asyncio.gather(
                modern_task, legacy_task, return_exceptions=True
            )
            
            return {
                "comparison_id": str(uuid.uuid4()),
                "task_description": task_description,
                "modern_result": modern_result if not isinstance(modern_result, Exception) else {
                    "success": False,
                    "error": str(modern_result)
                },
                "legacy_result": legacy_result if not isinstance(legacy_result, Exception) else {
                    "success": False, 
                    "error": str(legacy_result)
                },
                "comparison_time": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"比较执行失败: {e}")
            return {
                "success": False,
                "message": f"比较执行异常: {str(e)}"
            }