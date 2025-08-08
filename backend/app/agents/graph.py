"""
基于LangGraph StateGraph的现代化Agent工作流
实现多Agent协作的图状态机
"""
from typing import Dict, Any, List, Optional, Literal
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, START, END
from datetime import datetime
from loguru import logger

from app.agents.state import AuditState, AgentRole, TaskStatus, StateManager
from app.agents.tools import (
    DOCUMENT_TOOLS, AUDIT_TOOLS, REPORT_TOOLS, HANDOFF_TOOLS,
    get_tools_for_agent
)
from config.settings import settings


class AuditWorkflowManager:
    """审计工作流管理器"""
    
    def __init__(self):
        self.llm = None
        self.workflow = None
        self.checkpointer = MemorySaver()
        self._initialize_llm()
        self._build_workflow()
    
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
            logger.info("AuditWorkflowManager LLM初始化成功")
        except Exception as e:
            logger.error(f"LLM初始化失败: {e}")
            raise
    
    def _build_workflow(self):
        """构建StateGraph工作流"""
        try:
            # 创建专业化Agent
            supervisor_agent = self._create_supervisor_agent()
            planner_agent = self._create_planner_agent()
            file_processor_agent = self._create_file_processor_agent()
            audit_analyzer_agent = self._create_audit_analyzer_agent()
            data_extractor_agent = self._create_data_extractor_agent()
            report_generator_agent = self._create_report_generator_agent()
            
            # 构建StateGraph
            workflow = StateGraph(AuditState)
            
            # 添加节点
            workflow.add_node("supervisor", supervisor_agent)
            workflow.add_node("planner", planner_agent)
            workflow.add_node("file_processor", file_processor_agent)
            workflow.add_node("audit_analyzer", audit_analyzer_agent)
            workflow.add_node("data_extractor", data_extractor_agent)
            workflow.add_node("report_generator", report_generator_agent)
            
            # 定义路由函数
            workflow.add_conditional_edges(
                "supervisor",
                self._route_from_supervisor,
                {
                    "planner": "planner",
                    "file_processor": "file_processor",
                    "audit_analyzer": "audit_analyzer", 
                    "data_extractor": "data_extractor",
                    "report_generator": "report_generator",
                    "end": END
                }
            )
            
            # 所有专业Agent完成后返回supervisor
            workflow.add_edge("planner", "supervisor")
            workflow.add_edge("file_processor", "supervisor")
            workflow.add_edge("audit_analyzer", "supervisor")
            workflow.add_edge("data_extractor", "supervisor")
            workflow.add_edge("report_generator", "supervisor")
            
            # 设置入口点
            workflow.add_edge(START, "supervisor")
            
            # 编译工作流
            self.workflow = workflow.compile(checkpointer=self.checkpointer)
            logger.info("StateGraph工作流构建成功")
            
        except Exception as e:
            logger.error(f"工作流构建失败: {e}")
            raise
    
    def _create_supervisor_agent(self):
        """创建监督Agent"""
        system_prompt = """你是智能审计系统的监督员，负责协调各个专业Agent完成审计任务。

你的职责：
1. 分析用户需求，决定调用哪个专业Agent
2. 监控任务进展，确保工作流顺利进行
3. 决定何时结束整个流程

可用的专业Agent：
- planner: 任务规划专家，负责制定执行计划
- file_processor: 文件处理专家，负责文档解析和预处理
- data_extractor: 数据提取专家，负责从文档中提取结构化数据
- audit_analyzer: 审计分析专家，负责合规检查和风险评估
- report_generator: 报告生成专家，负责生成最终审计报告

决策原则：
- 对于新任务，先调用planner制定计划
- 如果需要处理文档，调用file_processor
- 如果需要提取数据，调用data_extractor
- 如果需要审计分析，调用audit_analyzer
- 如果需要生成报告，调用report_generator
- 当所有必要步骤完成时，结束流程

你必须返回下一步要调用的Agent名称，或者"end"表示结束。"""
        
        return self._create_decision_agent(system_prompt, "supervisor")
    
    def _create_planner_agent(self):
        """创建规划Agent"""
        planner_tools = get_tools_for_agent(AgentRole.PLANNER)
        
        system_prompt = """你是审计任务规划专家，负责分析用户需求并制定详细的执行计划。

你的能力：
- 分析任务需求和复杂度
- 制定步骤清晰的执行计划
- 识别所需资源和工具
- 评估时间和风险

工作流程：
1. 分析用户的任务描述和参数
2. 搜索相关文档和历史案例
3. 制定详细的执行计划
4. 提供计划建议和注意事项

完成规划后，将任务交回supervisor进行下一步安排。"""
        
        return create_react_agent(
            self.llm,
            planner_tools,
            state_modifier=system_prompt
        )
    
    def _create_file_processor_agent(self):
        """创建文件处理Agent"""
        file_tools = get_tools_for_agent(AgentRole.FILE_PROCESSOR)
        
        system_prompt = """你是文件处理专家，负责处理各种类型的文档。

你的能力：
- 解析PDF、Word、Excel等多种格式文档
- 提取文档结构和内容
- 执行OCR文字识别
- 验证文档格式和完整性

工作流程：
1. 分析上传的文件类型和大小
2. 选择合适的处理方法
3. 执行文档解析和内容提取
4. 验证处理结果的质量

处理完成后根据需要转交给data_extractor或audit_analyzer。"""
        
        return create_react_agent(
            self.llm,
            file_tools,
            state_modifier=system_prompt
        )
    
    def _create_audit_analyzer_agent(self):
        """创建审计分析Agent"""
        audit_tools = get_tools_for_agent(AgentRole.AUDIT_ANALYZER)
        
        system_prompt = """你是审计分析专家，负责执行专业的审计检查和风险评估。

你的能力：
- 合规性检查
- 风险评估和分析
- 异常检测
- 审计发现记录

工作流程：
1. 接收文档数据和提取的信息
2. 执行相关的合规标准检查
3. 进行风险评估和分析
4. 记录审计发现和建议

分析完成后可以转交给report_generator生成报告。"""
        
        return create_react_agent(
            self.llm,
            audit_tools,
            state_modifier=system_prompt
        )
    
    def _create_data_extractor_agent(self):
        """创建数据提取Agent"""
        extract_tools = get_tools_for_agent(AgentRole.DATA_EXTRACTOR)
        
        system_prompt = """你是数据提取专家，负责从文档中提取结构化数据。

你的能力：
- 从非结构化文档中提取关键信息
- 转换数据格式
- 数据清洗和验证
- 生成结构化数据输出

工作流程：
1. 分析文档内容和结构
2. 应用提取规则和模式
3. 清洗和验证提取的数据
4. 生成标准化的数据输出

提取完成后将数据交给audit_analyzer进行分析。"""
        
        return create_react_agent(
            self.llm,
            extract_tools,
            state_modifier=system_prompt
        )
    
    def _create_report_generator_agent(self):
        """创建报告生成Agent"""
        report_tools = get_tools_for_agent(AgentRole.REPORT_GENERATOR)
        
        system_prompt = """你是报告生成专家，负责创建专业的审计报告。

你的能力：
- 生成多种格式的审计报告
- 整合分析结果和发现
- 提供专业的建议和结论
- 定制报告结构和样式

工作流程：
1. 收集所有分析结果和数据
2. 选择适当的报告模板
3. 整合信息生成报告内容
4. 格式化输出最终报告

生成报告后，任务基本完成。"""
        
        return create_react_agent(
            self.llm,
            report_tools,
            state_modifier=system_prompt
        )
    
    def _create_decision_agent(self, system_prompt: str, agent_name: str):
        """创建决策Agent"""
        async def decision_node(state: AuditState):
            """决策节点实现"""
            try:
                # 构建决策提示
                messages = [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=f"""
当前状态：
- 任务描述: {state['task_description']}
- 当前状态: {state['task_status']}
- 已涉及的Agent: {state['agents_involved']}
- 最近的执行步骤: {state['execution_steps'][-3:] if state['execution_steps'] else '无'}

最近的消息:
{self._format_recent_messages(state['messages'])}

请决定下一步行动：返回要调用的Agent名称（planner/file_processor/data_extractor/audit_analyzer/report_generator）或"end"结束流程。
                    """)
                ]
                
                # 调用LLM做决策
                response = await self.llm.ainvoke(messages)
                decision = response.content.strip().lower()
                
                logger.info(f"{agent_name} 决策: {decision}")
                
                # 记录决策步骤
                step_data = {
                    "decision": decision,
                    "reasoning": response.content,
                    "state_summary": {
                        "task_status": state["task_status"],
                        "agents_involved": state["agents_involved"],
                        "message_count": len(state["messages"])
                    }
                }
                
                updated_state = StateManager.add_execution_step(
                    state, f"{agent_name}_decision", step_data
                )
                
                # 添加决策消息
                decision_message = AIMessage(
                    content=f"决策: {decision}. 理由: {response.content}",
                    name=agent_name
                )
                updated_state["messages"].append(decision_message)
                
                return updated_state
                
            except Exception as e:
                logger.error(f"{agent_name} 决策失败: {e}")
                error_state = StateManager.add_error(
                    state, f"{agent_name} 决策失败", {"error": str(e)}
                )
                return error_state
        
        return decision_node
    
    def _route_from_supervisor(self, state: AuditState) -> str:
        """从supervisor路由到下一个节点"""
        # 获取最后一条AI消息
        last_message = None
        for msg in reversed(state["messages"]):
            if isinstance(msg, AIMessage) and msg.name == "supervisor":
                last_message = msg
                break
        
        if not last_message:
            return "end"
        
        content = last_message.content.lower()
        
        if "planner" in content:
            return "planner"
        elif "file_processor" in content:
            return "file_processor"
        elif "data_extractor" in content:
            return "data_extractor"  
        elif "audit_analyzer" in content:
            return "audit_analyzer"
        elif "report_generator" in content:
            return "report_generator"
        elif "end" in content:
            return "end"
        else:
            # 默认决策逻辑
            if state["task_status"] == TaskStatus.PENDING:
                return "planner"
            elif not state["agents_involved"]:
                return "planner"
            elif len(state["execution_steps"]) > 10:  # 防止无限循环
                return "end"
            else:
                return "end"
    
    def _format_recent_messages(self, messages: List, limit: int = 3) -> str:
        """格式化最近的消息"""
        recent_messages = messages[-limit:] if messages else []
        formatted = []
        
        for msg in recent_messages:
            if isinstance(msg, HumanMessage):
                formatted.append(f"用户: {msg.content}")
            elif isinstance(msg, AIMessage):
                agent_name = getattr(msg, 'name', '系统')
                formatted.append(f"{agent_name}: {msg.content}")
        
        return "\n".join(formatted) if formatted else "无最近消息"
    
    async def execute_workflow(
        self,
        task_description: str,
        task_parameters: Dict[str, Any],
        session_id: str,
        user_id: int,
        workspace_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """执行工作流"""
        try:
            # 创建初始状态
            from app.agents.state import TaskInput
            task_input = TaskInput(
                task_description=task_description,
                task_parameters=task_parameters,
                session_id=session_id,
                user_id=user_id,
                workspace_id=workspace_id
            )
            
            initial_state = StateManager.create_initial_state(task_input)
            
            logger.info(f"开始执行工作流: {initial_state['task_id']}")
            
            # 配置执行参数
            config = {
                "configurable": {"thread_id": session_id},
                "recursion_limit": 50
            }
            
            # 执行工作流
            final_state = None
            step_count = 0
            
            async for step in self.workflow.astream(initial_state, config):
                step_count += 1
                logger.info(f"工作流步骤 {step_count}: {list(step.keys())}")
                
                # 更新最终状态
                for node_name, node_state in step.items():
                    if node_state:
                        final_state = node_state
                
                # 防止无限循环
                if step_count > 20:
                    logger.warning("工作流执行步骤过多，强制结束")
                    break
            
            if final_state:
                # 标记任务完成
                final_state = StateManager.complete_task(
                    final_state,
                    {"workflow_completed": True, "total_steps": step_count}
                )
                
                logger.info(f"工作流执行完成: {final_state['task_id']}")
                
                return {
                    "success": True,
                    "task_id": final_state["task_id"],
                    "final_state": final_state,
                    "execution_summary": {
                        "total_steps": step_count,
                        "agents_involved": final_state["agents_involved"],
                        "task_status": final_state["task_status"]
                    }
                }
            else:
                return {
                    "success": False,
                    "message": "工作流执行失败，未获得最终状态"
                }
                
        except Exception as e:
            logger.error(f"工作流执行异常: {e}")
            return {
                "success": False,
                "message": f"工作流执行异常: {str(e)}"
            }
    
    async def get_workflow_status(self, session_id: str) -> Dict[str, Any]:
        """获取工作流状态"""
        try:
            config = {"configurable": {"thread_id": session_id}}
            state = await self.workflow.aget_state(config)
            
            if state and state.values:
                return {
                    "success": True,
                    "state": state.values,
                    "next_steps": state.next,
                    "metadata": state.metadata
                }
            else:
                return {
                    "success": False,
                    "message": "未找到工作流状态"
                }
        except Exception as e:
            logger.error(f"获取工作流状态失败: {e}")
            return {
                "success": False,
                "message": f"获取状态失败: {str(e)}"
            }


# 全局工作流管理器实例
workflow_manager = None

def get_workflow_manager() -> AuditWorkflowManager:
    """获取工作流管理器单例"""
    global workflow_manager
    if workflow_manager is None:
        workflow_manager = AuditWorkflowManager()
    return workflow_manager