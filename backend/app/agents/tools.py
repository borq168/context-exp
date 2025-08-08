"""
标准化的Agent工具定义
使用LangChain @tool decorator和Pydantic schema
"""
from typing import Dict, Any, List, Optional, Union
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langgraph.types import Send, Command
from datetime import datetime
import json
import asyncio
from loguru import logger

from app.agents.state import AgentRole, AuditState, HandoffRequest


# =============================================================================
# 工具输入Schema定义
# =============================================================================

class SearchDocumentsInput(BaseModel):
    """文档搜索输入"""
    query: str = Field(description="搜索查询关键词")
    limit: int = Field(default=10, description="返回结果数量限制")
    filters: Dict[str, Any] = Field(default={}, description="搜索过滤条件")


class FileAnalysisInput(BaseModel):
    """文件分析输入"""
    file_id: str = Field(description="文件ID")
    analysis_type: str = Field(description="分析类型: content|structure|compliance|risk")
    options: Dict[str, Any] = Field(default={}, description="分析选项")


class DataExtractionInput(BaseModel):
    """数据提取输入"""
    source: str = Field(description="数据源")
    extraction_rules: Dict[str, Any] = Field(description="提取规则")
    output_format: str = Field(default="json", description="输出格式")


class ComplianceCheckInput(BaseModel):
    """合规检查输入"""
    document_data: Dict[str, Any] = Field(description="文档数据")
    compliance_standards: List[str] = Field(description="合规标准列表")
    check_level: str = Field(default="basic", description="检查级别: basic|standard|strict")


class ReportGenerationInput(BaseModel):
    """报告生成输入"""
    template_type: str = Field(description="报告模板类型")
    data_sources: Dict[str, Any] = Field(description="数据源")
    output_format: str = Field(default="pdf", description="输出格式")
    custom_sections: List[str] = Field(default=[], description="自定义章节")


class HandoffInput(BaseModel):
    """Agent交接输入"""
    target_agent: AgentRole = Field(description="目标Agent")
    reason: str = Field(description="交接原因")
    context: Dict[str, Any] = Field(default={}, description="交接上下文")


# =============================================================================
# 文档处理工具
# =============================================================================

@tool
async def search_documents(input: SearchDocumentsInput) -> Dict[str, Any]:
    """
    搜索相关文档
    使用向量搜索和关键词匹配找到相关文档
    """
    try:
        # 模拟向量搜索服务调用
        # 在实际实现中，这里会调用Milvus或其他向量数据库
        results = [
            {
                "doc_id": f"doc_{i}",
                "title": f"相关文档 {i}",
                "content": f"文档内容摘要 {i}",
                "score": 0.9 - i * 0.1,
                "metadata": {
                    "type": "audit_report",
                    "date": "2024-01-01",
                    "category": "financial"
                }
            }
            for i in range(min(input.limit, 3))
        ]
        
        return {
            "success": True,
            "query": input.query,
            "results": results,
            "total_found": len(results),
            "search_time": 0.15
        }
    except Exception as e:
        logger.error(f"文档搜索失败: {e}")
        return {
            "success": False,
            "error": str(e),
            "query": input.query
        }


@tool
async def analyze_file(input: FileAnalysisInput) -> Dict[str, Any]:
    """
    分析文件内容
    支持多种分析类型：内容分析、结构分析、合规检查、风险评估
    """
    try:
        analysis_results = {}
        
        if input.analysis_type == "content":
            analysis_results = {
                "content_summary": "文档主要内容摘要",
                "key_entities": ["实体1", "实体2", "实体3"],
                "topics": ["主题1", "主题2"],
                "language": "zh-CN",
                "word_count": 1500
            }
        elif input.analysis_type == "structure":
            analysis_results = {
                "document_type": "financial_report",
                "sections": ["摘要", "财务状况", "风险评估", "结论"],
                "tables_count": 5,
                "charts_count": 3,
                "page_count": 25
            }
        elif input.analysis_type == "compliance":
            analysis_results = {
                "compliance_score": 0.85,
                "violations": [
                    {"rule": "规则1", "severity": "低", "description": "描述1"}
                ],
                "recommendations": ["建议1", "建议2"]
            }
        elif input.analysis_type == "risk":
            analysis_results = {
                "risk_level": "中等",
                "risk_factors": [
                    {"factor": "风险因子1", "probability": 0.3, "impact": "高"},
                    {"factor": "风险因子2", "probability": 0.5, "impact": "中"}
                ],
                "mitigation_strategies": ["策略1", "策略2"]
            }
        
        return {
            "success": True,
            "file_id": input.file_id,
            "analysis_type": input.analysis_type,
            "results": analysis_results,
            "confidence": 0.88,
            "processing_time": 2.5
        }
    except Exception as e:
        logger.error(f"文件分析失败: {e}")
        return {
            "success": False,
            "error": str(e),
            "file_id": input.file_id
        }


@tool
async def extract_data(input: DataExtractionInput) -> Dict[str, Any]:
    """
    从文档中提取结构化数据
    支持多种提取规则和输出格式
    """
    try:
        # 模拟数据提取过程
        extracted_data = {
            "financial_data": {
                "revenue": 1000000,
                "expenses": 800000,
                "profit": 200000,
                "currency": "CNY"
            },
            "dates": [
                {"type": "report_date", "value": "2024-01-01"},
                {"type": "audit_date", "value": "2024-01-15"}
            ],
            "entities": [
                {"name": "公司A", "type": "organization", "role": "被审计单位"},
                {"name": "审计师B", "type": "person", "role": "审计负责人"}
            ],
            "metadata": {
                "extraction_rules_used": list(input.extraction_rules.keys()),
                "data_quality_score": 0.92,
                "validation_passed": True
            }
        }
        
        return {
            "success": True,
            "source": input.source,
            "extracted_data": extracted_data,
            "output_format": input.output_format,
            "extraction_time": 3.2,
            "records_extracted": 15
        }
    except Exception as e:
        logger.error(f"数据提取失败: {e}")
        return {
            "success": False,
            "error": str(e),
            "source": input.source
        }


# =============================================================================
# 审计分析工具
# =============================================================================

@tool
async def compliance_check(input: ComplianceCheckInput) -> Dict[str, Any]:
    """
    执行合规性检查
    根据指定的合规标准检查文档数据
    """
    try:
        check_results = []
        overall_score = 0.0
        
        for standard in input.compliance_standards:
            # 模拟合规检查
            result = {
                "standard": standard,
                "status": "passed" if overall_score > 0.7 else "failed",
                "score": 0.85,
                "details": f"{standard}检查详情",
                "violations": [] if overall_score > 0.7 else [
                    {"rule": f"{standard}_rule_1", "severity": "medium"}
                ]
            }
            check_results.append(result)
            overall_score += result["score"]
        
        overall_score /= len(input.compliance_standards)
        
        return {
            "success": True,
            "overall_score": overall_score,
            "check_level": input.check_level,
            "results": check_results,
            "recommendations": [
                "建议加强内部控制",
                "定期更新合规政策"
            ],
            "check_time": 1.8
        }
    except Exception as e:
        logger.error(f"合规检查失败: {e}")
        return {
            "success": False,
            "error": str(e),
            "standards": input.compliance_standards
        }


@tool
async def risk_assessment(document_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行风险评估
    分析文档中的潜在风险因素
    """
    try:
        risk_factors = [
            {
                "factor": "财务风险",
                "probability": 0.3,
                "impact": "高",
                "description": "现金流不足的风险",
                "mitigation": "加强现金管理"
            },
            {
                "factor": "合规风险", 
                "probability": 0.2,
                "impact": "中",
                "description": "法规变更带来的合规风险",
                "mitigation": "定期更新合规程序"
            }
        ]
        
        # 计算总体风险评分
        total_risk_score = sum(
            factor["probability"] * (3 if factor["impact"] == "高" else 2 if factor["impact"] == "中" else 1)
            for factor in risk_factors
        ) / len(risk_factors)
        
        risk_level = "高" if total_risk_score > 2 else "中" if total_risk_score > 1 else "低"
        
        return {
            "success": True,
            "risk_level": risk_level,
            "total_risk_score": total_risk_score,
            "risk_factors": risk_factors,
            "assessment": {
                "methodology": "定量风险评估",
                "confidence": 0.8,
                "assessment_date": datetime.utcnow().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"风险评估失败: {e}")
        return {
            "success": False,
            "error": str(e)
        }


# =============================================================================
# 报告生成工具
# =============================================================================

@tool
async def generate_report(input: ReportGenerationInput) -> Dict[str, Any]:
    """
    生成审计报告
    支持多种模板和输出格式
    """
    try:
        report_content = {
            "title": f"{input.template_type}审计报告",
            "executive_summary": "执行摘要内容",
            "sections": [
                {
                    "title": "审计概述",
                    "content": "审计概述内容"
                },
                {
                    "title": "发现问题",
                    "content": "发现的问题详述"
                },
                {
                    "title": "建议措施",
                    "content": "改进建议"
                }
            ] + [
                {
                    "title": section,
                    "content": f"{section}的具体内容"
                }
                for section in input.custom_sections
            ],
            "appendices": [
                "附录A: 详细数据",
                "附录B: 参考资料"
            ]
        }
        
        return {
            "success": True,
            "report_id": f"report_{int(datetime.utcnow().timestamp())}",
            "template_type": input.template_type,
            "content": report_content,
            "output_format": input.output_format,
            "page_count": len(report_content["sections"]) + 5,
            "generation_time": 4.2
        }
    except Exception as e:
        logger.error(f"报告生成失败: {e}")
        return {
            "success": False,
            "error": str(e),
            "template_type": input.template_type
        }


# =============================================================================
# Agent交接工具
# =============================================================================

@tool
def transfer_to_planner(input: HandoffInput) -> Command:
    """转交给任务规划Agent"""
    return Command(
        goto=AgentRole.PLANNER.value,
        update={
            "current_agent": AgentRole.PLANNER,
            "agent_handoffs": [{
                "from_agent": "current",
                "to_agent": AgentRole.PLANNER.value,
                "reason": input.reason,
                "context": input.context,
                "timestamp": datetime.utcnow().isoformat()
            }]
        }
    )


@tool
def transfer_to_file_processor(input: HandoffInput) -> Command:
    """转交给文件处理Agent"""
    return Command(
        goto=AgentRole.FILE_PROCESSOR.value,
        update={
            "current_agent": AgentRole.FILE_PROCESSOR,
            "agent_handoffs": [{
                "from_agent": "current",
                "to_agent": AgentRole.FILE_PROCESSOR.value,
                "reason": input.reason,
                "context": input.context,
                "timestamp": datetime.utcnow().isoformat()
            }]
        }
    )


@tool
def transfer_to_audit_analyzer(input: HandoffInput) -> Command:
    """转交给审计分析Agent"""
    return Command(
        goto=AgentRole.AUDIT_ANALYZER.value,
        update={
            "current_agent": AgentRole.AUDIT_ANALYZER,
            "agent_handoffs": [{
                "from_agent": "current", 
                "to_agent": AgentRole.AUDIT_ANALYZER.value,
                "reason": input.reason,
                "context": input.context,
                "timestamp": datetime.utcnow().isoformat()
            }]
        }
    )


@tool
def transfer_to_data_extractor(input: HandoffInput) -> Command:
    """转交给数据提取Agent"""
    return Command(
        goto=AgentRole.DATA_EXTRACTOR.value,
        update={
            "current_agent": AgentRole.DATA_EXTRACTOR,
            "agent_handoffs": [{
                "from_agent": "current",
                "to_agent": AgentRole.DATA_EXTRACTOR.value,
                "reason": input.reason,
                "context": input.context,
                "timestamp": datetime.utcnow().isoformat()
            }]
        }
    )


@tool
def transfer_to_report_generator(input: HandoffInput) -> Command:
    """转交给报告生成Agent"""
    return Command(
        goto=AgentRole.REPORT_GENERATOR.value,
        update={
            "current_agent": AgentRole.REPORT_GENERATOR,
            "agent_handoffs": [{
                "from_agent": "current",
                "to_agent": AgentRole.REPORT_GENERATOR.value,
                "reason": input.reason,
                "context": input.context,
                "timestamp": datetime.utcnow().isoformat()
            }]
        }
    )


# =============================================================================
# 工具集合
# =============================================================================

# 文档处理工具集
DOCUMENT_TOOLS = [
    search_documents,
    analyze_file,
    extract_data
]

# 审计分析工具集
AUDIT_TOOLS = [
    compliance_check,
    risk_assessment
]

# 报告生成工具集
REPORT_TOOLS = [
    generate_report
]

# Agent交接工具集
HANDOFF_TOOLS = [
    transfer_to_planner,
    transfer_to_file_processor,
    transfer_to_audit_analyzer,
    transfer_to_data_extractor,
    transfer_to_report_generator
]

# 所有工具
ALL_TOOLS = DOCUMENT_TOOLS + AUDIT_TOOLS + REPORT_TOOLS + HANDOFF_TOOLS

# 按Agent角色分组的工具
TOOLS_BY_AGENT = {
    AgentRole.SUPERVISOR: HANDOFF_TOOLS,
    AgentRole.PLANNER: DOCUMENT_TOOLS + HANDOFF_TOOLS,
    AgentRole.FILE_PROCESSOR: DOCUMENT_TOOLS[:2] + [transfer_to_data_extractor, transfer_to_audit_analyzer],
    AgentRole.AUDIT_ANALYZER: AUDIT_TOOLS + [transfer_to_report_generator],
    AgentRole.DATA_EXTRACTOR: [extract_data, transfer_to_audit_analyzer],
    AgentRole.REPORT_GENERATOR: REPORT_TOOLS
}


def get_tools_for_agent(agent_role: AgentRole) -> List:
    """获取指定Agent的工具集"""
    return TOOLS_BY_AGENT.get(agent_role, [])


def get_tool_by_name(tool_name: str):
    """根据名称获取工具"""
    for tool in ALL_TOOLS:
        if tool.name == tool_name:
            return tool
    return None