"""
现代化的Agent状态管理
基于LangChain MessagesState的标准化状态定义
"""
from typing import Annotated, Dict, Any, List, Optional, Union
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from enum import Enum
import operator
from datetime import datetime

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import add_messages


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentRole(str, Enum):
    """Agent角色枚举"""
    SUPERVISOR = "supervisor"
    PLANNER = "planner"
    FILE_PROCESSOR = "file_processor" 
    AUDIT_ANALYZER = "audit_analyzer"
    DATA_EXTRACTOR = "data_extractor"
    REPORT_GENERATOR = "report_generator"


class AuditState(TypedDict):
    """
    审计系统的核心状态
    基于LangChain MessagesState，添加业务特定字段
    """
    # 核心消息流 - 使用LangChain标准
    messages: Annotated[List[BaseMessage], add_messages]
    
    # 任务相关信息
    task_id: str
    task_description: str
    task_status: TaskStatus
    task_parameters: Dict[str, Any]
    
    # Agent协作信息
    current_agent: AgentRole
    agents_involved: Annotated[List[str], operator.add]
    agent_handoffs: Annotated[List[Dict[str, Any]], operator.add]
    
    # 文件处理状态
    uploaded_files: Dict[str, Dict[str, Any]]
    processed_files: Dict[str, Dict[str, Any]]
    file_analysis_results: Dict[str, Any]
    
    # 审计分析结果
    audit_findings: Annotated[List[Dict[str, Any]], operator.add]
    compliance_checks: Dict[str, Any]
    risk_assessments: Dict[str, Any]
    
    # 数据提取结果
    extracted_data: Dict[str, Any]
    structured_data: Dict[str, Any]
    data_validation_results: Dict[str, Any]
    
    # 执行历史和统计
    execution_steps: Annotated[List[Dict[str, Any]], operator.add]
    performance_metrics: Dict[str, Any]
    error_log: Annotated[List[Dict[str, Any]], operator.add]
    
    # 会话信息
    session_id: str
    user_id: int
    workspace_id: Optional[int]
    
    # 时间戳
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]


class TaskInput(BaseModel):
    """任务输入模型"""
    task_description: str = Field(description="任务描述")
    task_parameters: Dict[str, Any] = Field(default={}, description="任务参数")
    session_id: str = Field(description="会话ID")
    user_id: int = Field(description="用户ID")
    workspace_id: Optional[int] = Field(None, description="工作空间ID")
    priority: str = Field(default="normal", description="任务优先级")
    timeout: Optional[int] = Field(None, description="超时时间(秒)")


class AgentOutput(BaseModel):
    """Agent输出模型"""
    success: bool = Field(description="执行是否成功")
    result: Optional[Dict[str, Any]] = Field(None, description="执行结果")
    message: str = Field(default="", description="执行消息")
    reasoning: Optional[str] = Field(None, description="推理过程")
    next_action: Optional[str] = Field(None, description="下一步行动")
    tool_calls: Optional[List[Dict[str, Any]]] = Field(None, description="工具调用")
    confidence: float = Field(default=0.0, description="置信度")
    execution_time: float = Field(default=0.0, description="执行时间")
    metadata: Dict[str, Any] = Field(default={}, description="元数据")


class HandoffRequest(BaseModel):
    """Agent交接请求"""
    from_agent: AgentRole = Field(description="源Agent")
    to_agent: AgentRole = Field(description="目标Agent")
    reason: str = Field(description="交接原因")
    context: Dict[str, Any] = Field(default={}, description="交接上下文")
    priority: str = Field(default="normal", description="优先级")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class StateManager:
    """状态管理器"""
    
    @staticmethod
    def create_initial_state(task_input: TaskInput) -> AuditState:
        """创建初始状态"""
        now = datetime.utcnow()
        
        return AuditState(
            # 初始化消息流
            messages=[
                HumanMessage(content=task_input.task_description)
            ],
            
            # 任务信息
            task_id=f"task_{int(now.timestamp())}",
            task_description=task_input.task_description,
            task_status=TaskStatus.PENDING,
            task_parameters=task_input.task_parameters,
            
            # Agent状态
            current_agent=AgentRole.SUPERVISOR,
            agents_involved=[],
            agent_handoffs=[],
            
            # 文件状态
            uploaded_files={},
            processed_files={},
            file_analysis_results={},
            
            # 审计状态
            audit_findings=[],
            compliance_checks={},
            risk_assessments={},
            
            # 数据状态
            extracted_data={},
            structured_data={},
            data_validation_results={},
            
            # 执行状态
            execution_steps=[],
            performance_metrics={},
            error_log=[],
            
            # 会话信息
            session_id=task_input.session_id,
            user_id=task_input.user_id,
            workspace_id=task_input.workspace_id,
            
            # 时间戳
            created_at=now,
            updated_at=now,
            completed_at=None
        )
    
    @staticmethod
    def add_agent_message(
        state: AuditState, 
        agent_role: AgentRole, 
        content: str, 
        message_type: str = "ai"
    ) -> AuditState:
        """添加Agent消息"""
        if message_type == "ai":
            message = AIMessage(content=content, name=agent_role.value)
        elif message_type == "tool":
            message = ToolMessage(content=content, tool_call_id="")
        else:
            message = HumanMessage(content=content)
        
        # 更新状态
        updated_state = state.copy()
        updated_state["messages"] = add_messages(state["messages"], [message])
        updated_state["current_agent"] = agent_role
        updated_state["updated_at"] = datetime.utcnow()
        
        return updated_state
    
    @staticmethod
    def record_handoff(
        state: AuditState, 
        handoff: HandoffRequest
    ) -> AuditState:
        """记录Agent交接"""
        handoff_record = {
            "from_agent": handoff.from_agent.value,
            "to_agent": handoff.to_agent.value,
            "reason": handoff.reason,
            "context": handoff.context,
            "timestamp": handoff.timestamp.isoformat()
        }
        
        updated_state = state.copy()
        updated_state["agent_handoffs"] = state["agent_handoffs"] + [handoff_record]
        updated_state["current_agent"] = handoff.to_agent
        updated_state["updated_at"] = datetime.utcnow()
        
        # 记录涉及的Agent
        if handoff.to_agent.value not in state["agents_involved"]:
            updated_state["agents_involved"] = state["agents_involved"] + [handoff.to_agent.value]
        
        return updated_state
    
    @staticmethod
    def add_execution_step(
        state: AuditState,
        step_name: str,
        step_data: Dict[str, Any]
    ) -> AuditState:
        """添加执行步骤"""
        step_record = {
            "step_name": step_name,
            "agent": state["current_agent"].value,
            "timestamp": datetime.utcnow().isoformat(),
            "data": step_data
        }
        
        updated_state = state.copy()
        updated_state["execution_steps"] = state["execution_steps"] + [step_record]
        updated_state["updated_at"] = datetime.utcnow()
        
        return updated_state
    
    @staticmethod
    def add_error(
        state: AuditState,
        error_message: str,
        error_details: Optional[Dict[str, Any]] = None
    ) -> AuditState:
        """添加错误记录"""
        error_record = {
            "message": error_message,
            "agent": state["current_agent"].value,
            "timestamp": datetime.utcnow().isoformat(),
            "details": error_details or {}
        }
        
        updated_state = state.copy()
        updated_state["error_log"] = state["error_log"] + [error_record]
        updated_state["task_status"] = TaskStatus.FAILED
        updated_state["updated_at"] = datetime.utcnow()
        
        return updated_state
    
    @staticmethod
    def complete_task(
        state: AuditState,
        final_result: Dict[str, Any]
    ) -> AuditState:
        """完成任务"""
        updated_state = state.copy()
        updated_state["task_status"] = TaskStatus.COMPLETED
        updated_state["completed_at"] = datetime.utcnow()
        updated_state["updated_at"] = datetime.utcnow()
        
        # 添加最终结果消息
        final_message = AIMessage(
            content=f"任务完成。结果: {final_result}",
            name="system"
        )
        updated_state["messages"] = add_messages(state["messages"], [final_message])
        
        return updated_state


# 兼容性适配器 - 支持从旧格式转换
class StateAdapter:
    """状态适配器，用于从旧系统迁移"""
    
    @staticmethod
    def from_legacy_task(legacy_task: Dict[str, Any]) -> TaskInput:
        """从旧任务格式转换"""
        return TaskInput(
            task_description=legacy_task.get("description", ""),
            task_parameters=legacy_task.get("parameters", {}),
            session_id=legacy_task.get("session_id", ""),
            user_id=legacy_task.get("user_id", 0),
            workspace_id=legacy_task.get("workspace_id")
        )
    
    @staticmethod
    def to_legacy_response(output: AgentOutput) -> Dict[str, Any]:
        """转换为旧响应格式"""
        return {
            "success": output.success,
            "result": output.result,
            "message": output.message,
            "reasoning": output.reasoning,
            "confidence": output.confidence
        }