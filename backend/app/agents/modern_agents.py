"""
现代化的Agent实现
基于LangChain预构建组件和最佳实践
"""
from typing import Dict, Any, List, Optional, Union
from abc import ABC, abstractmethod
from datetime import datetime
from loguru import logger

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.graph import StateGraph
from langchain_core.tools import BaseTool

from app.agents.state import AuditState, AgentRole, StateManager, AgentOutput
from app.agents.tools import get_tools_for_agent, ALL_TOOLS
from config.settings import settings


class ModernAgentBase(ABC):
    """现代化Agent基类"""
    
    def __init__(
        self,
        agent_role: AgentRole,
        name: str,
        description: str,
        tools: Optional[List[BaseTool]] = None
    ):
        self.agent_role = agent_role
        self.name = name
        self.description = description
        self.tools = tools or get_tools_for_agent(agent_role)
        self.llm = None
        self.agent_executor = None
        
        self._initialize_llm()
        self._create_agent()
    
    def _initialize_llm(self):
        """初始化语言模型"""
        try:
            self.llm = ChatOpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                model=settings.openai_model,
                temperature=0.1,
                max_tokens=2000
            )
            logger.info(f"{self.name} LLM初始化成功")
        except Exception as e:
            logger.error(f"{self.name} LLM初始化失败: {e}")
            raise
    
    @abstractmethod
    def _get_system_prompt(self) -> str:
        """获取系统提示"""
        pass
    
    def _create_agent(self):
        """创建预构建Agent"""
        try:
            system_prompt = self._get_system_prompt()
            self.agent_executor = create_react_agent(
                self.llm,
                self.tools,
                state_modifier=system_prompt
            )
            logger.info(f"{self.name} Agent创建成功")
        except Exception as e:
            logger.error(f"{self.name} Agent创建失败: {e}")
            raise
    
    async def execute(self, state: AuditState) -> AuditState:
        """执行Agent任务"""
        try:
            start_time = datetime.utcnow()
            
            # 记录开始执行
            updated_state = StateManager.add_execution_step(
                state,
                f"{self.name}_start",
                {
                    "agent": self.name,
                    "role": self.agent_role.value,
                    "start_time": start_time.isoformat()
                }
            )
            
            # 执行Agent
            result = await self.agent_executor.ainvoke({"messages": state["messages"]})
            
            # 更新状态
            if result and "messages" in result:
                # 添加Agent的响应消息
                for msg in result["messages"]:
                    if isinstance(msg, AIMessage):
                        msg.name = self.name
                
                updated_state["messages"].extend(result["messages"])
            
            # 记录执行完成
            end_time = datetime.utcnow()
            execution_time = (end_time - start_time).total_seconds()
            
            updated_state = StateManager.add_execution_step(
                updated_state,
                f"{self.name}_complete",
                {
                    "agent": self.name,
                    "execution_time": execution_time,
                    "end_time": end_time.isoformat(),
                    "success": True
                }
            )
            
            # 更新Agent涉及列表
            if self.name not in updated_state["agents_involved"]:
                updated_state["agents_involved"].append(self.name)
            
            updated_state["current_agent"] = self.agent_role
            updated_state["updated_at"] = datetime.utcnow()
            
            logger.info(f"{self.name} 执行成功，用时 {execution_time:.2f}秒")
            return updated_state
            
        except Exception as e:
            logger.error(f"{self.name} 执行失败: {e}")
            return StateManager.add_error(
                state,
                f"{self.name} 执行失败",
                {"error": str(e), "agent": self.name}
            )
    
    def get_capabilities(self) -> List[str]:
        """获取Agent能力"""
        return [tool.name for tool in self.tools]
    
    def get_status(self) -> Dict[str, Any]:
        """获取Agent状态"""
        return {
            "name": self.name,
            "role": self.agent_role.value,
            "description": self.description,
            "capabilities": self.get_capabilities(),
            "tools_count": len(self.tools),
            "is_ready": self.agent_executor is not None
        }


class PlannerAgent(ModernAgentBase):
    """任务规划Agent"""
    
    def __init__(self):
        super().__init__(
            agent_role=AgentRole.PLANNER,
            name="TaskPlanner",
            description="智能任务规划专家，负责分析需求并制定执行计划"
        )
    
    def _get_system_prompt(self) -> str:
        return """你是智能审计系统的任务规划专家。

你的核心职责：
1. 深入分析用户的审计任务需求
2. 制定详细的执行计划和步骤
3. 识别所需的资源和工具
4. 评估任务的复杂度和风险

工作流程：
1. 仔细分析任务描述和参数
2. 搜索相关的文档和历史案例
3. 制定清晰的分步执行计划
4. 提供实施建议和注意事项
5. 决定后续需要调用哪些专业Agent

你拥有文档搜索和Agent转接能力，可以：
- 搜索相关文档和案例
- 分析文件结构和内容
- 转接任务给其他专业Agent

请始终保持专业和严谨，确保计划的可行性和完整性。"""


class FileProcessorAgent(ModernAgentBase):
    """文件处理Agent"""
    
    def __init__(self):
        super().__init__(
            agent_role=AgentRole.FILE_PROCESSOR,
            name="FileProcessor",
            description="文档处理专家，负责解析和预处理各种格式的文档"
        )
    
    def _get_system_prompt(self) -> str:
        return """你是专业的文档处理专家。

你的核心能力：
1. 处理PDF、Word、Excel等多种格式文档
2. 执行OCR文字识别和图像处理
3. 提取文档结构、内容和元数据
4. 验证文档完整性和格式正确性

处理流程：
1. 分析上传文件的类型、大小和结构
2. 选择最适合的处理方法和工具
3. 执行文档解析和内容提取
4. 进行质量检查和验证
5. 将处理结果传递给后续Agent

你的工具包括：
- 文档搜索和分析工具
- 文件内容提取工具
- Agent转接工具

请确保处理结果的准确性和完整性，遇到问题及时报告。"""


class AuditAnalyzerAgent(ModernAgentBase):
    """审计分析Agent"""
    
    def __init__(self):
        super().__init__(
            agent_role=AgentRole.AUDIT_ANALYZER,
            name="AuditAnalyzer",
            description="审计分析专家，负责合规检查和风险评估"
        )
    
    def _get_system_prompt(self) -> str:
        return """你是资深的审计分析专家。

你的专业领域：
1. 合规性检查和法规对照
2. 风险识别和评估分析
3. 异常检测和问题发现
4. 审计发现记录和分类

分析流程：
1. 接收并理解文档数据和提取信息
2. 根据相关标准执行合规性检查
3. 进行系统性的风险评估
4. 识别异常情况和潜在问题
5. 记录审计发现并提供改进建议

你的分析工具：
- 合规检查工具
- 风险评估工具
- 报告生成转接工具

请保持客观、严谨的分析态度，确保发现的准确性和建议的实用性。"""


class DataExtractorAgent(ModernAgentBase):
    """数据提取Agent"""
    
    def __init__(self):
        super().__init__(
            agent_role=AgentRole.DATA_EXTRACTOR,
            name="DataExtractor",
            description="数据提取专家，负责从文档中提取结构化数据"
        )
    
    def _get_system_prompt(self) -> str:
        return """你是数据提取和结构化专家。

你的核心技能：
1. 从非结构化文档中提取关键信息
2. 识别和提取各种数据类型
3. 数据清洗、验证和标准化
4. 生成结构化的数据输出

提取流程：
1. 分析文档内容和数据分布
2. 应用智能提取规则和模式
3. 执行数据清洗和质量检查
4. 验证提取结果的准确性
5. 生成标准化的数据输出

你的提取工具：
- 智能数据提取工具
- 审计分析转接工具

请确保提取数据的准确性、完整性和一致性。"""


class ReportGeneratorAgent(ModernAgentBase):
    """报告生成Agent"""
    
    def __init__(self):
        super().__init__(
            agent_role=AgentRole.REPORT_GENERATOR,
            name="ReportGenerator",
            description="报告生成专家，负责创建专业的审计报告"
        )
    
    def _get_system_prompt(self) -> str:
        return """你是专业的审计报告生成专家。

你的专长：
1. 生成多种格式的专业审计报告
2. 整合分析结果和审计发现
3. 提供专业的结论和建议
4. 定制报告结构和呈现样式

报告生成流程：
1. 收集和整理所有分析结果
2. 选择适当的报告模板和格式
3. 整合信息并生成报告内容
4. 进行格式化和质量检查
5. 输出最终的专业报告

你的生成工具：
- 专业报告生成工具
- 多种输出格式支持

请确保报告的专业性、准确性和可读性，符合审计报告的行业标准。"""


# Agent工厂
class AgentFactory:
    """Agent工厂类"""
    
    _agents = {
        AgentRole.PLANNER: PlannerAgent,
        AgentRole.FILE_PROCESSOR: FileProcessorAgent,
        AgentRole.AUDIT_ANALYZER: AuditAnalyzerAgent,
        AgentRole.DATA_EXTRACTOR: DataExtractorAgent,
        AgentRole.REPORT_GENERATOR: ReportGeneratorAgent
    }
    
    @classmethod
    def create_agent(cls, agent_role: AgentRole) -> ModernAgentBase:
        """创建指定角色的Agent"""
        agent_class = cls._agents.get(agent_role)
        if not agent_class:
            raise ValueError(f"不支持的Agent角色: {agent_role}")
        
        return agent_class()
    
    @classmethod
    def get_all_agents(cls) -> Dict[AgentRole, ModernAgentBase]:
        """获取所有Agent实例"""
        return {
            role: cls.create_agent(role)
            for role in cls._agents.keys()
        }
    
    @classmethod
    def get_agent_info(cls) -> Dict[str, Dict[str, Any]]:
        """获取所有Agent信息"""
        info = {}
        for role, agent_class in cls._agents.items():
            agent = agent_class()
            info[role.value] = agent.get_status()
        return info


# 兼容性适配器
class LegacyAgentAdapter:
    """遗留Agent适配器"""
    
    @staticmethod
    def adapt_legacy_response(modern_output: AuditState) -> Dict[str, Any]:
        """将现代化输出适配为遗留格式"""
        return {
            "success": modern_output["task_status"] != "failed",
            "result": {
                "extracted_data": modern_output.get("extracted_data", {}),
                "audit_findings": modern_output.get("audit_findings", []),
                "file_analysis_results": modern_output.get("file_analysis_results", {})
            },
            "message": f"任务 {modern_output['task_id']} 执行完成",
            "reasoning": "使用现代化Agent工作流执行",
            "agents_involved": modern_output.get("agents_involved", []),
            "execution_time": len(modern_output.get("execution_steps", [])) * 1.5
        }
    
    @staticmethod
    def adapt_legacy_task(legacy_task: Dict[str, Any]) -> Dict[str, Any]:
        """将遗留任务格式适配为现代格式"""
        return {
            "task_description": legacy_task.get("description", ""),
            "task_parameters": legacy_task.get("parameters", {}),
            "session_id": legacy_task.get("session_id", ""),
            "user_id": legacy_task.get("user_id", 0),
            "workspace_id": legacy_task.get("workspace_id")
        }