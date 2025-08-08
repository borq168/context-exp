"""
ReAct Planner Agent实现
基于ReAct (Reasoning and Acting) 架构的任务规划代理
"""
import json
import time
from typing import Dict, Any, List, Optional
from loguru import logger
from config.settings import settings

from app.agents.base import BaseAgent, AgentTask, AgentResponse, AgentType

try:
    from langchain.llms.base import BaseLLM
    from langchain_openai import ChatOpenAI
    from langchain.prompts import PromptTemplate
    from langchain.schema import HumanMessage, AIMessage, SystemMessage
    LANGCHAIN_AVAILABLE = True
except ImportError as e:
    logger.warning(f"LangChain相关依赖未安装: {e}")
    LANGCHAIN_AVAILABLE = False


class ReActPlannerAgent(BaseAgent):
    """ReAct架构的规划代理"""
    
    def __init__(self):
        super().__init__(AgentType.PLANNER, "ReAct Planner Agent")
        self.llm = None
        self.max_iterations = 5
        self.current_iteration = 0
        
        if LANGCHAIN_AVAILABLE:
            self._initialize_llm()
            self._setup_tools()
    
    def _initialize_llm(self):
        """初始化语言模型"""
        try:
            self.llm = ChatOpenAI(
                openai_api_key=settings.openai_api_key,
                openai_api_base=settings.openai_base_url,
                model_name=settings.openai_model,
                temperature=0.1,
                max_tokens=2000
            )
            logger.info("ReAct Planner Agent LLM初始化成功")
        except Exception as e:
            logger.error(f"LLM初始化失败: {e}")
    
    def _setup_tools(self):
        """设置可用工具"""
        # 注册基础工具
        self.register_tool("search_documents", self._search_documents)
        self.register_tool("analyze_file", self._analyze_file)
        self.register_tool("extract_data", self._extract_data)
        self.register_tool("generate_report", self._generate_report)
        self.register_tool("validate_result", self._validate_result)
    
    def get_capabilities(self) -> List[str]:
        """获取Agent能力列表"""
        return [
            "task_planning",
            "reasoning",
            "tool_selection", 
            "execution_coordination",
            "result_synthesis",
            "audit_analysis",
            "document_processing"
        ]
    
    async def execute(self, task: AgentTask) -> AgentResponse:
        """执行ReAct规划任务"""
        if not LANGCHAIN_AVAILABLE or not self.llm:
            return AgentResponse(
                success=False,
                message="LangChain不可用或LLM未初始化"
            )
        
        if not self.validate_task(task):
            return AgentResponse(
                success=False,
                message="任务验证失败"
            )
        
        start_time = time.time()
        self.current_iteration = 0
        
        try:
            # 初始化ReAct循环
            thought_action_history = []
            context = {
                "task_description": task.description,
                "task_parameters": task.parameters,
                "available_tools": self.get_available_tools(),
                "iteration": 0
            }
            
            final_result = None
            
            # ReAct主循环
            while self.current_iteration < self.max_iterations:
                self.current_iteration += 1
                context["iteration"] = self.current_iteration
                
                # Step 1: Thought (思考)
                thought = await self._generate_thought(context, thought_action_history)
                if not thought:
                    break
                
                thought_action_history.append({"type": "thought", "content": thought})
                
                # Step 2: Action (行动)
                action_result = await self._generate_and_execute_action(
                    context, thought, thought_action_history
                )
                
                if action_result.get("final_answer"):
                    final_result = action_result
                    break
                
                thought_action_history.append({
                    "type": "action", 
                    "content": action_result
                })
                
                # Step 3: Observation (观察)
                observation = await self._generate_observation(action_result)
                thought_action_history.append({
                    "type": "observation", 
                    "content": observation
                })
                
                # 更新上下文
                context["history"] = thought_action_history
            
            execution_time = time.time() - start_time
            
            if final_result:
                return AgentResponse(
                    success=True,
                    result=final_result,
                    message=f"ReAct规划完成，用时 {execution_time:.2f}秒",
                    reasoning=self._format_reasoning(thought_action_history),
                    confidence=final_result.get("confidence", 0.8)
                )
            else:
                return AgentResponse(
                    success=False,
                    message="ReAct循环未能产生最终结果",
                    reasoning=self._format_reasoning(thought_action_history)
                )
                
        except Exception as e:
            logger.error(f"ReAct执行失败: {e}")
            return AgentResponse(
                success=False,
                message=f"执行失败: {str(e)}"
            )
    
    async def _generate_thought(
        self, 
        context: Dict[str, Any], 
        history: List[Dict[str, Any]]
    ) -> Optional[str]:
        """生成思考步骤"""
        try:
            # 构建思考提示
            prompt = self._build_thought_prompt(context, history)
            
            # 调用LLM生成思考
            response = await self.llm.agenerate([[HumanMessage(content=prompt)]])
            
            thought = response.generations[0][0].text.strip()
            logger.info(f"ReAct Thought (第{self.current_iteration}轮): {thought}")
            
            return thought
            
        except Exception as e:
            logger.error(f"生成思考失败: {e}")
            return None
    
    async def _generate_and_execute_action(
        self,
        context: Dict[str, Any],
        thought: str,
        history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """生成并执行行动"""
        try:
            # 构建行动提示
            prompt = self._build_action_prompt(context, thought, history)
            
            # 调用LLM生成行动
            response = await self.llm.agenerate([[HumanMessage(content=prompt)]])
            action_text = response.generations[0][0].text.strip()
            
            logger.info(f"ReAct Action (第{self.current_iteration}轮): {action_text}")
            
            # 解析行动
            action = self._parse_action(action_text)
            
            if action.get("type") == "final_answer":
                return {
                    "final_answer": True,
                    "result": action.get("content"),
                    "confidence": action.get("confidence", 0.8)
                }
            
            # 执行工具调用
            if action.get("tool") and action.get("parameters"):
                tool_result = await self.call_tool(
                    action["tool"], 
                    action["parameters"]
                )
                return {
                    "action": action,
                    "tool_result": tool_result,
                    "final_answer": False
                }
            
            return {
                "action": action,
                "final_answer": False,
                "error": "无效的行动格式"
            }
            
        except Exception as e:
            logger.error(f"生成/执行行动失败: {e}")
            return {
                "error": str(e),
                "final_answer": False
            }
    
    async def _generate_observation(self, action_result: Dict[str, Any]) -> str:
        """生成观察结果"""
        if action_result.get("tool_result"):
            tool_result = action_result["tool_result"]
            if tool_result.get("success"):
                return f"工具执行成功: {tool_result.get('result')}"
            else:
                return f"工具执行失败: {tool_result.get('error')}"
        
        return f"行动结果: {action_result}"
    
    def _build_thought_prompt(
        self, 
        context: Dict[str, Any], 
        history: List[Dict[str, Any]]
    ) -> str:
        """构建思考提示"""
        history_text = self._format_history(history)
        
        prompt = f"""你是一个智能审计分析规划代理，使用ReAct(Reasoning and Acting)方法来完成任务。

任务描述: {context['task_description']}
任务参数: {json.dumps(context.get('task_parameters', {}), ensure_ascii=False, indent=2)}

可用工具: {', '.join(context['available_tools'])}

当前是第 {context['iteration']} 轮思考。

历史记录:
{history_text}

请基于当前情况进行深入思考，分析下一步应该采取什么行动。
思考要点：
1. 当前任务的核心目标是什么？
2. 已经完成了哪些步骤？
3. 还需要收集什么信息？
4. 下一步最合适的行动是什么？

请只输出你的思考过程，不要包含行动指令："""

        return prompt
    
    def _build_action_prompt(
        self,
        context: Dict[str, Any],
        thought: str,
        history: List[Dict[str, Any]]
    ) -> str:
        """构建行动提示"""
        history_text = self._format_history(history)
        
        prompt = f"""基于你的思考，现在需要决定具体的行动。

思考内容: {thought}

可用工具和说明:
- search_documents: 搜索相关文档，参数: {{"query": "搜索关键词", "limit": 10}}
- analyze_file: 分析文件内容，参数: {{"file_id": 文件ID, "analysis_type": "分析类型"}}
- extract_data: 提取数据，参数: {{"source": "数据源", "rules": "提取规则"}}
- generate_report: 生成报告，参数: {{"template": "报告模板", "data": "数据"}}
- validate_result: 验证结果，参数: {{"result": "待验证结果", "criteria": "验证标准"}}

请选择一个工具并提供参数，或者如果任务已完成，请提供最终答案。

输出格式:
如果需要使用工具:
Action: tool_name
Parameters: {{"param1": "value1", "param2": "value2"}}

如果任务完成，提供最终答案:
Final Answer: {{"result": "最终结果", "summary": "总结", "confidence": 0.9}}

行动决策:"""

        return prompt
    
    def _parse_action(self, action_text: str) -> Dict[str, Any]:
        """解析行动文本"""
        try:
            lines = action_text.strip().split('\n')
            
            for line in lines:
                if line.startswith("Final Answer:"):
                    # 解析最终答案
                    answer_text = line.replace("Final Answer:", "").strip()
                    try:
                        answer_data = json.loads(answer_text)
                        return {
                            "type": "final_answer",
                            "content": answer_data
                        }
                    except:
                        return {
                            "type": "final_answer",
                            "content": {"result": answer_text}
                        }
                
                elif line.startswith("Action:"):
                    tool_name = line.replace("Action:", "").strip()
                    
                    # 查找参数行
                    params = {}
                    for param_line in lines:
                        if param_line.startswith("Parameters:"):
                            param_text = param_line.replace("Parameters:", "").strip()
                            try:
                                params = json.loads(param_text)
                            except:
                                logger.warning(f"无法解析参数: {param_text}")
                            break
                    
                    return {
                        "type": "tool_call",
                        "tool": tool_name,
                        "parameters": params
                    }
            
            return {"type": "invalid", "content": action_text}
            
        except Exception as e:
            logger.error(f"解析行动失败: {e}")
            return {"type": "error", "error": str(e)}
    
    def _format_history(self, history: List[Dict[str, Any]]) -> str:
        """格式化历史记录"""
        if not history:
            return "无历史记录"
        
        formatted = []
        for item in history:
            item_type = item["type"]
            content = item["content"]
            
            if item_type == "thought":
                formatted.append(f"思考: {content}")
            elif item_type == "action":
                formatted.append(f"行动: {content}")
            elif item_type == "observation":
                formatted.append(f"观察: {content}")
        
        return "\n".join(formatted)
    
    def _format_reasoning(self, history: List[Dict[str, Any]]) -> str:
        """格式化推理过程"""
        reasoning_steps = []
        
        for i, item in enumerate(history):
            if item["type"] == "thought":
                reasoning_steps.append(f"步骤 {i//3 + 1} 思考: {item['content']}")
            elif item["type"] == "action":
                reasoning_steps.append(f"步骤 {i//3 + 1} 行动: {item['content']}")
            elif item["type"] == "observation":
                reasoning_steps.append(f"步骤 {i//3 + 1} 观察: {item['content']}")
        
        return "\n".join(reasoning_steps)
    
    # 工具实现
    async def _search_documents(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """搜索文档工具"""
        # 这里应该调用实际的向量搜索服务
        return {
            "query": query,
            "results": [
                {"doc_id": 1, "title": "相关文档1", "score": 0.85},
                {"doc_id": 2, "title": "相关文档2", "score": 0.73}
            ],
            "total": 2
        }
    
    async def _analyze_file(self, file_id: int, analysis_type: str) -> Dict[str, Any]:
        """分析文件工具"""
        return {
            "file_id": file_id,
            "analysis_type": analysis_type,
            "result": "文件分析结果示例",
            "metrics": {"confidence": 0.88, "completeness": 0.92}
        }
    
    async def _extract_data(self, source: str, rules: Dict[str, Any]) -> Dict[str, Any]:
        """数据提取工具"""
        return {
            "source": source,
            "extracted_data": {"key1": "value1", "key2": "value2"},
            "extraction_rules": rules
        }
    
    async def _generate_report(self, template: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """生成报告工具"""
        return {
            "template": template,
            "report": "生成的报告内容",
            "data_sources": list(data.keys()) if data else []
        }
    
    async def _validate_result(self, result: Any, criteria: Dict[str, Any]) -> Dict[str, Any]:
        """验证结果工具"""
        return {
            "validation_passed": True,
            "score": 0.9,
            "criteria_met": criteria,
            "suggestions": ["建议1", "建议2"]
        }