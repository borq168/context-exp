"""
Agent协作管理器
"""
import asyncio
import uuid
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from loguru import logger

from app.agents.base import BaseAgent, AgentTask, AgentResponse, AgentType
from app.agents.planner.react_agent import ReActPlannerAgent
from app.agents.executor.file_processor import FileProcessorExecutor
from app.agents.executor.audit_analyzer import AuditAnalysisExecutor
from app.agents.executor.data_extractor import DataExtractionExecutor
from app.services.context.session_manager import SessionManager


class CollaborationManager:
    """Agent协作管理器"""
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        self.planner = ReActPlannerAgent()
        self.executors = {
            'file_processor': FileProcessorExecutor(),
            'audit_analyzer': AuditAnalysisExecutor(),
            'data_extractor': DataExtractionExecutor()
        }
        self.active_collaborations = {}
    
    async def execute_collaborative_task(
        self,
        task_description: str,
        task_parameters: Dict[str, Any],
        session_id: str,
        user_id: int
    ) -> Dict[str, Any]:
        """执行协作任务"""
        collaboration_id = str(uuid.uuid4())
        
        # 记录协作开始
        collaboration_context = {
            'collaboration_id': collaboration_id,
            'session_id': session_id,
            'user_id': user_id,
            'task_description': task_description,
            'task_parameters': task_parameters,
            'started_at': datetime.utcnow().isoformat(),
            'status': 'planning',
            'agents_involved': [],
            'execution_steps': []
        }
        
        self.active_collaborations[collaboration_id] = collaboration_context
        
        try:
            # 第一阶段：规划
            logger.info(f"开始协作任务规划: {collaboration_id}")
            planning_result = await self._planning_phase(
                task_description, 
                task_parameters, 
                collaboration_context
            )
            
            if not planning_result['success']:
                return self._create_failure_response(
                    collaboration_id, 
                    "规划阶段失败", 
                    planning_result.get('error')
                )
            
            # 第二阶段：执行
            logger.info(f"开始协作任务执行: {collaboration_id}")
            collaboration_context['status'] = 'executing'
            execution_result = await self._execution_phase(
                planning_result['plan'], 
                collaboration_context
            )
            
            if not execution_result['success']:
                return self._create_failure_response(
                    collaboration_id, 
                    "执行阶段失败", 
                    execution_result.get('error')
                )
            
            # 第三阶段：整合结果
            logger.info(f"开始结果整合: {collaboration_id}")
            collaboration_context['status'] = 'integrating'
            integration_result = await self._integration_phase(
                execution_result['results'], 
                collaboration_context
            )
            
            # 完成协作
            collaboration_context['status'] = 'completed'
            collaboration_context['completed_at'] = datetime.utcnow().isoformat()
            
            # 保存到会话上下文
            await self._save_collaboration_result(collaboration_context, integration_result)
            
            return {
                'success': True,
                'collaboration_id': collaboration_id,
                'result': integration_result,
                'execution_summary': {
                    'total_steps': len(collaboration_context['execution_steps']),
                    'agents_used': collaboration_context['agents_involved'],
                    'execution_time': self._calculate_execution_time(collaboration_context)
                }
            }
            
        except Exception as e:
            logger.error(f"协作任务执行失败 {collaboration_id}: {e}")
            return self._create_failure_response(collaboration_id, "协作任务执行异常", str(e))
        
        finally:
            # 清理活跃协作记录
            if collaboration_id in self.active_collaborations:
                del self.active_collaborations[collaboration_id]
    
    async def _planning_phase(
        self, 
        task_description: str, 
        task_parameters: Dict[str, Any],
        collaboration_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """规划阶段"""
        # 创建规划任务
        planning_task = AgentTask(
            task_id=f"plan_{collaboration_context['collaboration_id']}",
            task_type="collaborative_planning",
            description=f"为以下任务制定执行计划: {task_description}",
            parameters={
                'task_description': task_description,
                'task_parameters': task_parameters,
                'available_executors': list(self.executors.keys()),
                'executor_capabilities': {
                    name: executor.get_capabilities()
                    for name, executor in self.executors.items()
                }
            }
        )
        
        # 执行规划
        planning_response = await self.planner.execute(planning_task)
        
        if not planning_response.success:
            return {
                'success': False,
                'error': planning_response.message
            }
        
        # 解析规划结果
        plan = self._parse_planning_result(planning_response.result)
        
        # 记录规划信息
        collaboration_context['planning_result'] = plan
        collaboration_context['agents_involved'].append('planner')
        
        return {
            'success': True,
            'plan': plan
        }
    
    async def _execution_phase(
        self, 
        plan: Dict[str, Any], 
        collaboration_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行阶段"""
        execution_steps = plan.get('steps', [])
        execution_results = []
        
        for step_index, step in enumerate(execution_steps):
            step_id = f"step_{step_index}"
            executor_name = step.get('executor')
            step_task_type = step.get('task_type')
            step_parameters = step.get('parameters', {})
            
            logger.info(f"执行步骤 {step_id}: {executor_name} - {step_task_type}")
            
            # 检查执行器
            if executor_name not in self.executors:
                logger.error(f"未找到执行器: {executor_name}")
                return {
                    'success': False,
                    'error': f"未找到执行器: {executor_name}"
                }
            
            executor = self.executors[executor_name]
            
            # 创建执行任务
            execution_task = AgentTask(
                task_id=f"{collaboration_context['collaboration_id']}_{step_id}",
                task_type=step_task_type,
                description=step.get('description', ''),
                parameters=step_parameters
            )
            
            # 执行任务
            step_start_time = datetime.utcnow()
            step_response = await executor.execute(execution_task)
            step_end_time = datetime.utcnow()
            
            # 记录执行步骤
            step_record = {
                'step_id': step_id,
                'executor': executor_name,
                'task_type': step_task_type,
                'started_at': step_start_time.isoformat(),
                'completed_at': step_end_time.isoformat(),
                'success': step_response.success,
                'result': step_response.result if step_response.success else None,
                'error': step_response.message if not step_response.success else None
            }
            
            collaboration_context['execution_steps'].append(step_record)
            
            if not step_response.success:
                logger.error(f"步骤执行失败 {step_id}: {step_response.message}")
                return {
                    'success': False,
                    'error': f"步骤 {step_id} 执行失败: {step_response.message}",
                    'partial_results': execution_results
                }
            
            execution_results.append({
                'step_id': step_id,
                'executor': executor_name,
                'result': step_response.result
            })
            
            # 记录使用的执行器
            if executor_name not in collaboration_context['agents_involved']:
                collaboration_context['agents_involved'].append(executor_name)
        
        return {
            'success': True,
            'results': execution_results
        }
    
    async def _integration_phase(
        self, 
        execution_results: List[Dict[str, Any]], 
        collaboration_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """结果整合阶段"""
        # 整合所有执行结果
        integrated_result = {
            'collaboration_id': collaboration_context['collaboration_id'],
            'task_description': collaboration_context['task_description'],
            'execution_summary': {
                'total_steps': len(execution_results),
                'successful_steps': len([r for r in execution_results if r.get('result')]),
                'agents_used': collaboration_context['agents_involved']
            },
            'step_results': execution_results,
            'combined_output': {}
        }
        
        # 合并输出数据
        for result in execution_results:
            step_result = result.get('result', {})
            executor = result.get('executor')
            
            # 根据执行器类型整合结果
            if executor == 'file_processor':
                if 'file_processing' not in integrated_result['combined_output']:
                    integrated_result['combined_output']['file_processing'] = {}
                integrated_result['combined_output']['file_processing'].update(step_result)
            
            elif executor == 'audit_analyzer':
                if 'audit_analysis' not in integrated_result['combined_output']:
                    integrated_result['combined_output']['audit_analysis'] = {}
                integrated_result['combined_output']['audit_analysis'].update(step_result)
            
            elif executor == 'data_extractor':
                if 'data_extraction' not in integrated_result['combined_output']:
                    integrated_result['combined_output']['data_extraction'] = {}
                integrated_result['combined_output']['data_extraction'].update(step_result)
        
        # 生成最终建议
        integrated_result['recommendations'] = self._generate_recommendations(
            execution_results, 
            collaboration_context
        )
        
        return integrated_result
    
    def _parse_planning_result(self, planning_result: Dict[str, Any]) -> Dict[str, Any]:
        """解析规划结果"""
        # 简化的规划结果解析
        # 在实际实现中，这里应该解析LLM返回的复杂规划结果
        
        if isinstance(planning_result, dict) and 'steps' in planning_result:
            return planning_result
        
        # 默认规划（如果LLM没有返回结构化结果）
        return {
            'strategy': 'sequential',
            'steps': [
                {
                    'executor': 'file_processor',
                    'task_type': 'extract_text',
                    'description': '提取文件文本内容',
                    'parameters': {}
                },
                {
                    'executor': 'data_extractor',
                    'task_type': 'extract_structured',
                    'description': '提取结构化数据',
                    'parameters': {}
                },
                {
                    'executor': 'audit_analyzer',
                    'task_type': 'analyze_document',
                    'description': '执行审计分析',
                    'parameters': {}
                }
            ]
        }
    
    def _generate_recommendations(
        self, 
        execution_results: List[Dict[str, Any]], 
        collaboration_context: Dict[str, Any]
    ) -> List[str]:
        """生成建议"""
        recommendations = []
        
        # 基于执行结果生成建议
        successful_steps = [r for r in execution_results if r.get('result')]
        failed_steps = [r for r in execution_results if not r.get('result')]
        
        if failed_steps:
            recommendations.append(f"有 {len(failed_steps)} 个步骤执行失败，建议检查相关配置")
        
        if successful_steps:
            recommendations.append(f"成功完成 {len(successful_steps)} 个处理步骤")
        
        # 基于特定执行器结果生成建议
        for result in execution_results:
            executor = result.get('executor')
            step_result = result.get('result', {})
            
            if executor == 'audit_analyzer':
                findings = step_result.get('findings', [])
                if findings:
                    recommendations.append(f"审计分析发现 {len(findings)} 个问题，建议重点关注")
            
            elif executor == 'data_extractor':
                extracted_data = step_result.get('extracted_data', {})
                if extracted_data:
                    recommendations.append(f"成功提取 {len(extracted_data)} 类数据")
        
        return recommendations
    
    async def _save_collaboration_result(
        self, 
        collaboration_context: Dict[str, Any], 
        integration_result: Dict[str, Any]
    ):
        """保存协作结果到会话上下文"""
        session_id = collaboration_context['session_id']
        
        # 保存协作历史
        await self.session_manager.set_context(
            session_id,
            f"collaboration_{collaboration_context['collaboration_id']}",
            {
                'collaboration_context': collaboration_context,
                'integration_result': integration_result
            },
            context_type="collaboration_result",
            is_persistent=True
        )
        
        # 更新会话统计
        session_stats = await self.session_manager.get_context(session_id, "collaboration_stats") or {
            'total_collaborations': 0,
            'successful_collaborations': 0,
            'agents_used': set()
        }
        
        session_stats['total_collaborations'] += 1
        if collaboration_context['status'] == 'completed':
            session_stats['successful_collaborations'] += 1
        
        session_stats['agents_used'].update(collaboration_context['agents_involved'])
        session_stats['agents_used'] = list(session_stats['agents_used'])  # 转换为列表以便JSON序列化
        
        await self.session_manager.set_context(
            session_id,
            "collaboration_stats",
            session_stats,
            context_type="session_stats"
        )
    
    def _create_failure_response(
        self, 
        collaboration_id: str, 
        message: str, 
        error: str
    ) -> Dict[str, Any]:
        """创建失败响应"""
        return {
            'success': False,
            'collaboration_id': collaboration_id,
            'message': message,
            'error': error,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def _calculate_execution_time(self, collaboration_context: Dict[str, Any]) -> float:
        """计算执行时间"""
        started_at = datetime.fromisoformat(collaboration_context['started_at'])
        completed_at = collaboration_context.get('completed_at')
        
        if completed_at:
            completed_at = datetime.fromisoformat(completed_at)
            return (completed_at - started_at).total_seconds()
        
        return (datetime.utcnow() - started_at).total_seconds()
    
    def get_active_collaborations(self) -> Dict[str, Dict[str, Any]]:
        """获取活跃的协作任务"""
        return self.active_collaborations.copy()
    
    def get_collaboration_status(self, collaboration_id: str) -> Optional[Dict[str, Any]]:
        """获取协作状态"""
        return self.active_collaborations.get(collaboration_id)
    
    async def cancel_collaboration(self, collaboration_id: str) -> bool:
        """取消协作任务"""
        if collaboration_id in self.active_collaborations:
            collaboration_context = self.active_collaborations[collaboration_id]
            collaboration_context['status'] = 'cancelled'
            collaboration_context['cancelled_at'] = datetime.utcnow().isoformat()
            
            logger.info(f"协作任务已取消: {collaboration_id}")
            return True
        
        return False
    
    def get_executor_status(self) -> Dict[str, Dict[str, Any]]:
        """获取执行器状态"""
        status = {}
        
        for name, executor in self.executors.items():
            status[name] = {
                'name': executor.name,
                'type': executor.agent_type.value,
                'capabilities': executor.get_capabilities(),
                'is_active': executor.is_active,
                'available_tools': executor.get_available_tools()
            }
        
        return status