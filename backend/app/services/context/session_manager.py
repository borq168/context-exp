"""
Agent会话管理服务
"""
import uuid
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from loguru import logger
from sqlalchemy.orm import Session

from app.models.agent_session import (
    AgentSession, SessionContext, ConversationTurn, TaskExecution,
    SessionStatus, ContextType
)
from app.models.user import User
from app.models.workspace import Workspace


class SessionManager:
    """Agent会话管理器"""
    
    def __init__(self, db: Session):
        self.db = db
        self._memory_cache: Dict[str, Dict[str, Any]] = {}  # 内存缓存
        self.cache_ttl = 3600  # 缓存TTL，1小时
    
    def create_session(
        self,
        user: User,
        session_type: ContextType,
        title: str = None,
        description: str = None,
        workspace: Optional[Workspace] = None,
        config: Optional[Dict[str, Any]] = None,
        timeout_minutes: int = 60
    ) -> AgentSession:
        """创建新的Agent会话"""
        session_id = str(uuid.uuid4())
        timeout_at = datetime.utcnow() + timedelta(minutes=timeout_minutes)
        
        session = AgentSession(
            session_id=session_id,
            session_type=session_type,
            status=SessionStatus.ACTIVE,
            title=title or f"{session_type.value}会话",
            description=description,
            config=config or {},
            timeout_at=timeout_at,
            user_id=user.id,
            workspace_id=workspace.id if workspace else None
        )
        
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        
        # 初始化内存缓存
        self._memory_cache[session_id] = {
            "created_at": datetime.utcnow().isoformat(),
            "last_access": datetime.utcnow().isoformat(),
            "context_data": {},
            "conversation_history": [],
            "active_tasks": {}
        }
        
        logger.info(f"创建新会话: {session_id}, 类型: {session_type.value}, 用户: {user.username}")
        return session
    
    def get_session(self, session_id: str) -> Optional[AgentSession]:
        """获取会话信息"""
        session = self.db.query(AgentSession).filter(
            AgentSession.session_id == session_id
        ).first()
        
        if session:
            # 更新最后活动时间
            session.last_activity_at = datetime.utcnow()
            self.db.commit()
            
            # 更新内存缓存的访问时间
            if session_id in self._memory_cache:
                self._memory_cache[session_id]["last_access"] = datetime.utcnow().isoformat()
        
        return session
    
    def close_session(self, session_id: str, status: SessionStatus = SessionStatus.COMPLETED) -> bool:
        """关闭会话"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.status = status
        session.ended_at = datetime.utcnow()
        self.db.commit()
        
        # 清理内存缓存
        if session_id in self._memory_cache:
            del self._memory_cache[session_id]
        
        logger.info(f"关闭会话: {session_id}, 状态: {status.value}")
        return True
    
    def set_context(
        self,
        session_id: str,
        key: str,
        value: Any,
        context_type: str = "general",
        is_persistent: bool = False,
        expires_in_minutes: Optional[int] = None
    ) -> bool:
        """设置会话上下文数据"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        # 更新内存缓存
        if session_id not in self._memory_cache:
            self._memory_cache[session_id] = {
                "created_at": datetime.utcnow().isoformat(),
                "last_access": datetime.utcnow().isoformat(),
                "context_data": {},
                "conversation_history": [],
                "active_tasks": {}
            }
        
        self._memory_cache[session_id]["context_data"][key] = {
            "value": value,
            "type": context_type,
            "updated_at": datetime.utcnow().isoformat()
        }
        
        # 如果需要持久化，保存到数据库
        if is_persistent:
            expires_at = None
            if expires_in_minutes:
                expires_at = datetime.utcnow() + timedelta(minutes=expires_in_minutes)
            
            # 查找现有上下文记录
            existing_context = self.db.query(SessionContext).filter(
                SessionContext.session_id == session.id,
                SessionContext.context_key == key
            ).first()
            
            if existing_context:
                existing_context.context_data = value
                existing_context.context_type = context_type
                existing_context.last_updated_at = datetime.utcnow()
                existing_context.expires_at = expires_at
                existing_context.version += 1
            else:
                context_record = SessionContext(
                    session_id=session.id,
                    context_key=key,
                    context_data=value,
                    context_type=context_type,
                    is_persistent=True,
                    expires_at=expires_at
                )
                self.db.add(context_record)
            
            self.db.commit()
        
        return True
    
    def get_context(self, session_id: str, key: str) -> Optional[Any]:
        """获取会话上下文数据"""
        # 优先从内存缓存获取
        if session_id in self._memory_cache:
            context_data = self._memory_cache[session_id]["context_data"]
            if key in context_data:
                return context_data[key]["value"]
        
        # 从数据库获取持久化数据
        session = self.get_session(session_id)
        if not session:
            return None
        
        context_record = self.db.query(SessionContext).filter(
            SessionContext.session_id == session.id,
            SessionContext.context_key == key
        ).first()
        
        if context_record:
            # 检查是否过期
            if context_record.expires_at and context_record.expires_at < datetime.utcnow():
                self.db.delete(context_record)
                self.db.commit()
                return None
            
            return context_record.context_data
        
        return None
    
    def get_all_context(self, session_id: str) -> Dict[str, Any]:
        """获取会话的所有上下文数据"""
        result = {}
        
        # 从内存缓存获取
        if session_id in self._memory_cache:
            for key, data in self._memory_cache[session_id]["context_data"].items():
                result[key] = data["value"]
        
        # 从数据库获取持久化数据
        session = self.get_session(session_id)
        if session:
            contexts = self.db.query(SessionContext).filter(
                SessionContext.session_id == session.id
            ).all()
            
            for context in contexts:
                # 检查是否过期
                if context.expires_at and context.expires_at < datetime.utcnow():
                    self.db.delete(context)
                    continue
                
                result[context.context_key] = context.context_data
            
            self.db.commit()
        
        return result
    
    def add_conversation_turn(
        self,
        session_id: str,
        user_input: str,
        agent_response: str,
        agent_type: str,
        user_intent: str = None,
        reasoning_steps: List[Dict[str, Any]] = None,
        tool_calls: List[Dict[str, Any]] = None,
        tool_results: List[Dict[str, Any]] = None,
        response_time: float = None,
        confidence_score: float = None
    ) -> Optional[ConversationTurn]:
        """添加对话轮次"""
        session = self.get_session(session_id)
        if not session:
            return None
        
        # 计算轮次编号
        last_turn = self.db.query(ConversationTurn).filter(
            ConversationTurn.session_id == session.id
        ).order_by(ConversationTurn.turn_number.desc()).first()
        
        turn_number = (last_turn.turn_number + 1) if last_turn else 1
        
        turn = ConversationTurn(
            session_id=session.id,
            turn_number=turn_number,
            user_input=user_input,
            user_intent=user_intent,
            agent_type=agent_type,
            agent_response=agent_response,
            reasoning_steps=reasoning_steps or [],
            tool_calls=tool_calls or [],
            tool_results=tool_results or [],
            response_time=response_time,
            confidence_score=confidence_score,
            completed_at=datetime.utcnow()
        )
        
        self.db.add(turn)
        self.db.commit()
        self.db.refresh(turn)
        
        # 更新内存缓存中的对话历史
        if session_id in self._memory_cache:
            self._memory_cache[session_id]["conversation_history"].append({
                "turn_number": turn_number,
                "user_input": user_input,
                "agent_response": agent_response,
                "agent_type": agent_type,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # 限制内存中的对话历史长度
            history = self._memory_cache[session_id]["conversation_history"]
            if len(history) > 50:  # 只保留最近50轮对话
                self._memory_cache[session_id]["conversation_history"] = history[-50:]
        
        return turn
    
    def get_conversation_history(
        self, 
        session_id: str, 
        limit: int = 20,
        include_reasoning: bool = False
    ) -> List[Dict[str, Any]]:
        """获取对话历史"""
        session = self.get_session(session_id)
        if not session:
            return []
        
        turns = self.db.query(ConversationTurn).filter(
            ConversationTurn.session_id == session.id
        ).order_by(ConversationTurn.turn_number.desc()).limit(limit).all()
        
        history = []
        for turn in reversed(turns):  # 按时间正序返回
            turn_data = {
                "turn_number": turn.turn_number,
                "user_input": turn.user_input,
                "user_intent": turn.user_intent,
                "agent_type": turn.agent_type,
                "agent_response": turn.agent_response,
                "response_time": turn.response_time,
                "confidence_score": turn.confidence_score,
                "timestamp": turn.started_at.isoformat() if turn.started_at else None
            }
            
            if include_reasoning:
                turn_data.update({
                    "reasoning_steps": turn.reasoning_steps,
                    "tool_calls": turn.tool_calls,
                    "tool_results": turn.tool_results
                })
            
            history.append(turn_data)
        
        return history
    
    def create_task_execution(
        self,
        session_id: str,
        task_name: str,
        task_type: str,
        input_parameters: Dict[str, Any],
        primary_agent: str,
        expected_output: Optional[Dict[str, Any]] = None
    ) -> Optional[TaskExecution]:
        """创建任务执行记录"""
        session = self.get_session(session_id)
        if not session:
            return None
        
        task_id = str(uuid.uuid4())
        
        task = TaskExecution(
            task_id=task_id,
            task_name=task_name,
            task_type=task_type,
            input_parameters=input_parameters,
            expected_output=expected_output,
            primary_agent=primary_agent,
            session_id=session.id
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        # 更新内存缓存
        if session_id in self._memory_cache:
            self._memory_cache[session_id]["active_tasks"][task_id] = {
                "name": task_name,
                "type": task_type,
                "status": "pending",
                "created_at": datetime.utcnow().isoformat()
            }
        
        return task
    
    def update_task_status(
        self,
        task_id: str,
        status: str,
        progress: float = None,
        output_data: Dict[str, Any] = None,
        error_details: Dict[str, Any] = None
    ) -> bool:
        """更新任务状态"""
        task = self.db.query(TaskExecution).filter(
            TaskExecution.task_id == task_id
        ).first()
        
        if not task:
            return False
        
        task.status = status
        if progress is not None:
            task.progress = progress
        if output_data is not None:
            task.output_data = output_data
        if error_details is not None:
            task.error_details = error_details
        
        if status == "running" and not task.started_at:
            task.started_at = datetime.utcnow()
        elif status in ["completed", "failed"]:
            task.completed_at = datetime.utcnow()
            if task.started_at:
                task.execution_time = (task.completed_at - task.started_at).total_seconds()
        
        self.db.commit()
        
        # 更新内存缓存
        session = self.get_session(task.session.session_id)
        if session and session.session_id in self._memory_cache:
            if task_id in self._memory_cache[session.session_id]["active_tasks"]:
                self._memory_cache[session.session_id]["active_tasks"][task_id]["status"] = status
                if status in ["completed", "failed"]:
                    # 任务完成后可以从活跃任务中移除
                    del self._memory_cache[session.session_id]["active_tasks"][task_id]
        
        return True
    
    def cleanup_expired_sessions(self) -> int:
        """清理过期会话"""
        now = datetime.utcnow()
        
        # 查找过期会话
        expired_sessions = self.db.query(AgentSession).filter(
            AgentSession.status == SessionStatus.ACTIVE,
            AgentSession.timeout_at < now
        ).all()
        
        count = 0
        for session in expired_sessions:
            session.status = SessionStatus.TIMEOUT
            session.ended_at = now
            
            # 清理内存缓存
            if session.session_id in self._memory_cache:
                del self._memory_cache[session.session_id]
            
            count += 1
        
        self.db.commit()
        
        if count > 0:
            logger.info(f"清理了 {count} 个过期会话")
        
        return count
    
    def get_session_stats(self, session_id: str) -> Dict[str, Any]:
        """获取会话统计信息"""
        session = self.get_session(session_id)
        if not session:
            return {}
        
        # 计算对话轮次
        turn_count = self.db.query(ConversationTurn).filter(
            ConversationTurn.session_id == session.id
        ).count()
        
        # 计算任务数量
        task_count = self.db.query(TaskExecution).filter(
            TaskExecution.session_id == session.id
        ).count()
        
        # 计算会话持续时间
        duration_seconds = 0
        if session.ended_at:
            duration_seconds = (session.ended_at - session.started_at).total_seconds()
        else:
            duration_seconds = (datetime.utcnow() - session.started_at).total_seconds()
        
        return {
            "session_id": session_id,
            "status": session.status.value,
            "type": session.session_type.value,
            "duration_seconds": duration_seconds,
            "turn_count": turn_count,
            "task_count": task_count,
            "created_at": session.started_at.isoformat(),
            "last_activity": session.last_activity_at.isoformat() if session.last_activity_at else None,
            "memory_cache_size": len(self._memory_cache.get(session_id, {}).get("context_data", {}))
        }