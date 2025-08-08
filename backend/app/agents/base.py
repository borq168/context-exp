"""
Agent基础类
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
from loguru import logger


class AgentType(Enum):
    """Agent类型枚举"""
    PLANNER = "planner"
    RAG = "rag"
    CODE = "code"
    REFLECTION = "reflection"


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentTask:
    """Agent任务数据类"""
    task_id: str
    task_type: str
    description: str
    parameters: Dict[str, Any]
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


@dataclass
class AgentResponse:
    """Agent响应数据类"""
    success: bool
    result: Optional[Dict[str, Any]] = None
    message: str = ""
    reasoning: Optional[str] = None
    next_action: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    confidence: float = 0.0


class BaseAgent(ABC):
    """Agent基础类"""
    
    def __init__(self, agent_type: AgentType, name: str):
        self.agent_type = agent_type
        self.name = name
        self.is_active = True
        self.capabilities = []
        self.tools = {}
        
    @abstractmethod
    async def execute(self, task: AgentTask) -> AgentResponse:
        """执行任务的抽象方法"""
        pass
    
    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """获取Agent能力列表"""
        pass
    
    def register_tool(self, tool_name: str, tool_function):
        """注册工具函数"""
        self.tools[tool_name] = tool_function
        logger.info(f"Agent {self.name} 注册工具: {tool_name}")
    
    def get_available_tools(self) -> List[str]:
        """获取可用工具列表"""
        return list(self.tools.keys())
    
    async def call_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        if tool_name not in self.tools:
            return {
                "success": False,
                "error": f"工具 {tool_name} 不存在"
            }
        
        try:
            tool_function = self.tools[tool_name]
            result = await tool_function(**parameters)
            return {
                "success": True,
                "result": result
            }
        except Exception as e:
            logger.error(f"调用工具 {tool_name} 失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def validate_task(self, task: AgentTask) -> bool:
        """验证任务是否有效"""
        if not task.task_id or not task.description:
            return False
        
        # 子类可以重写此方法添加特定验证逻辑
        return True
    
    def get_status(self) -> Dict[str, Any]:
        """获取Agent状态"""
        return {
            "name": self.name,
            "type": self.agent_type.value,
            "is_active": self.is_active,
            "capabilities": self.get_capabilities(),
            "available_tools": self.get_available_tools()
        }