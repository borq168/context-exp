"""
审计分析Executor Agent
"""
import json
from typing import Dict, Any, List
from loguru import logger

from .base_executor import BaseExecutor
from app.agents.base import AgentTask
from app.models.audit import AuditRule, AuditRuleType


class AuditAnalysisExecutor(BaseExecutor):
    """审计分析执行器"""
    
    def __init__(self):
        super().__init__("Audit Analysis Executor")
        self._setup_tools()
    
    def _setup_tools(self):
        """设置审计分析工具"""
        self.register_tool("apply_financial_rules", self._apply_financial_rules)
        self.register_tool("apply_compliance_rules", self._apply_compliance_rules)
        self.register_tool("apply_operational_rules", self._apply_operational_rules)
        self.register_tool("extract_financial_data", self._extract_financial_data)
        self.register_tool("validate_compliance", self._validate_compliance)
        self.register_tool("analyze_patterns", self._analyze_patterns)
        self.register_tool("generate_findings", self._generate_findings)
        self.register_tool("calculate_risk_score", self._calculate_risk_score)
    
    def get_capabilities(self) -> List[str]:
        """获取审计分析能力"""
        base_capabilities = super().get_capabilities()
        return base_capabilities + [
            "financial_audit",
            "compliance_audit",
            "operational_audit",
            "data_extraction",
            "pattern_analysis",
            "risk_assessment",
            "findings_generation",
            "report_generation"
        ]
    
    async def _do_execute(self, task: AgentTask) -> Dict[str, Any]:
        """执行审计分析任务"""
        task_type = task.task_type
        parameters = task.parameters
        
        if task_type == "analyze_document":
            return await self._handle_document_analysis(parameters)
        elif task_type == "apply_audit_rules":
            return await self._handle_rule_application(parameters)
        elif task_type == "generate_audit_report":
            return await self._handle_report_generation(parameters)
        elif task_type == "risk_assessment":
            return await self._handle_risk_assessment(parameters)
        else:
            raise ValueError(f"不支持的审计任务类型: {task_type}")
    
    async def _handle_document_analysis(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理文档分析任务"""
        document_content = parameters.get("content", "")
        document_type = parameters.get("document_type", "general")
        analysis_rules = parameters.get("rules", [])
        
        results = {
            "document_type": document_type,
            "analysis_results": {},
            "findings": [],
            "risk_indicators": [],
            "extracted_data": {}
        }
        
        # 根据文档类型进行数据提取
        if document_type == "financial":
            extraction_result = await self.call_tool("extract_financial_data", {
                "content": document_content,
                "extraction_rules": parameters.get("extraction_rules", {})
            })
            if extraction_result["success"]:
                results["extracted_data"] = extraction_result["result"]
        
        # 应用审计规则
        for rule in analysis_rules:
            rule_type = rule.get("rule_type")
            rule_definition = rule.get("rule_definition", {})
            
            if rule_type == AuditRuleType.FINANCIAL.value:
                rule_result = await self.call_tool("apply_financial_rules", {
                    "data": results["extracted_data"],
                    "rules": rule_definition
                })
            elif rule_type == AuditRuleType.COMPLIANCE.value:
                rule_result = await self.call_tool("apply_compliance_rules", {
                    "content": document_content,
                    "rules": rule_definition
                })
            elif rule_type == AuditRuleType.OPERATIONAL.value:
                rule_result = await self.call_tool("apply_operational_rules", {
                    "content": document_content,
                    "data": results["extracted_data"],
                    "rules": rule_definition
                })
            else:
                continue
            
            if rule_result["success"]:
                rule_name = rule.get("name", "未命名规则")
                results["analysis_results"][rule_name] = rule_result["result"]
                
                # 收集发现的问题
                if rule_result["result"].get("violations"):
                    results["findings"].extend(rule_result["result"]["violations"])
                
                # 收集风险指标
                if rule_result["result"].get("risk_indicators"):
                    results["risk_indicators"].extend(rule_result["result"]["risk_indicators"])
        
        # 分析模式和异常
        pattern_result = await self.call_tool("analyze_patterns", {
            "data": results["extracted_data"],
            "findings": results["findings"]
        })
        if pattern_result["success"]:
            results["pattern_analysis"] = pattern_result["result"]
        
        # 计算综合风险分数
        risk_result = await self.call_tool("calculate_risk_score", {
            "findings": results["findings"],
            "risk_indicators": results["risk_indicators"],
            "analysis_results": results["analysis_results"]
        })
        if risk_result["success"]:
            results["risk_score"] = risk_result["result"]["score"]
            results["risk_level"] = risk_result["result"]["level"]
        
        return results
    
    async def _handle_rule_application(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理规则应用任务"""
        target_data = parameters.get("data", {})
        rules = parameters.get("rules", [])
        
        application_results = []
        
        for rule in rules:
            rule_id = rule.get("id")
            rule_type = rule.get("rule_type")
            rule_definition = rule.get("rule_definition", {})
            
            try:
                if rule_type == AuditRuleType.FINANCIAL.value:
                    result = await self.call_tool("apply_financial_rules", {
                        "data": target_data,
                        "rules": rule_definition
                    })
                elif rule_type == AuditRuleType.COMPLIANCE.value:
                    result = await self.call_tool("apply_compliance_rules", {
                        "data": target_data,
                        "rules": rule_definition
                    })
                elif rule_type == AuditRuleType.OPERATIONAL.value:
                    result = await self.call_tool("apply_operational_rules", {
                        "data": target_data,
                        "rules": rule_definition
                    })
                else:
                    result = {"success": False, "error": f"不支持的规则类型: {rule_type}"}
                
                application_results.append({
                    "rule_id": rule_id,
                    "rule_type": rule_type,
                    "success": result["success"],
                    "result": result.get("result"),
                    "error": result.get("error")
                })
                
            except Exception as e:
                application_results.append({
                    "rule_id": rule_id,
                    "rule_type": rule_type,
                    "success": False,
                    "error": str(e)
                })
        
        # 统计应用结果
        successful_rules = sum(1 for r in application_results if r["success"])
        failed_rules = len(application_results) - successful_rules
        
        return {
            "total_rules": len(rules),
            "successful_rules": successful_rules,
            "failed_rules": failed_rules,
            "application_results": application_results
        }
    
    async def _handle_report_generation(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理审计报告生成任务"""
        analysis_results = parameters.get("analysis_results", {})
        template = parameters.get("template", "standard")
        output_format = parameters.get("format", "json")
        
        # 生成发现总结
        findings_result = await self.call_tool("generate_findings", {
            "analysis_results": analysis_results,
            "template": template
        })
        
        if not findings_result["success"]:
            raise Exception(f"生成发现总结失败: {findings_result.get('error')}")
        
        findings_summary = findings_result["result"]
        
        # 构建报告
        report = {
            "report_metadata": {
                "generated_at": self.execution_context.get("start_time"),
                "template": template,
                "format": output_format,
                "executor": self.name
            },
            "executive_summary": findings_summary.get("executive_summary", ""),
            "detailed_findings": findings_summary.get("detailed_findings", []),
            "risk_assessment": findings_summary.get("risk_assessment", {}),
            "recommendations": findings_summary.get("recommendations", []),
            "appendices": {
                "raw_analysis_results": analysis_results,
                "methodology": "基于规则的自动化审计分析"
            }
        }
        
        return {
            "report": report,
            "summary_stats": {
                "total_findings": len(findings_summary.get("detailed_findings", [])),
                "high_risk_items": len([f for f in findings_summary.get("detailed_findings", []) if f.get("risk_level") == "high"]),
                "recommendations_count": len(findings_summary.get("recommendations", []))
            }
        }
    
    async def _handle_risk_assessment(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理风险评估任务"""
        assessment_data = parameters.get("data", {})
        risk_criteria = parameters.get("criteria", {})
        
        risk_result = await self.call_tool("calculate_risk_score", {
            "data": assessment_data,
            "criteria": risk_criteria
        })
        
        if not risk_result["success"]:
            raise Exception(f"风险评估失败: {risk_result.get('error')}")
        
        return risk_result["result"]
    
    # 工具实现
    async def _apply_financial_rules(self, data: Dict[str, Any], rules: Dict[str, Any]) -> Dict[str, Any]:
        """应用财务审计规则"""
        violations = []
        risk_indicators = []
        
        # 示例：检查收支平衡
        if "revenue" in data and "expenses" in data:
            revenue = float(data.get("revenue", 0))
            expenses = float(data.get("expenses", 0))
            net_income = revenue - expenses
            
            if net_income < 0:
                violations.append({
                    "type": "negative_net_income", 
                    "description": "净收入为负值",
                    "value": net_income,
                    "severity": "high"
                })
        
        # 示例：检查异常支出
        threshold = rules.get("expense_threshold", 10000)
        if "expenses" in data:
            expenses = float(data.get("expenses", 0))
            if expenses > threshold:
                risk_indicators.append({
                    "type": "high_expenses",
                    "description": f"支出超过阈值 {threshold}",
                    "value": expenses,
                    "severity": "medium"
                })
        
        return {
            "violations": violations,
            "risk_indicators": risk_indicators,
            "compliance_score": 0.8 if len(violations) == 0 else 0.5
        }
    
    async def _apply_compliance_rules(self, content: str, rules: Dict[str, Any]) -> Dict[str, Any]:
        """应用合规审计规则"""
        violations = []
        
        # 示例：检查必需字段
        required_fields = rules.get("required_fields", [])
        for field in required_fields:
            if field.lower() not in content.lower():
                violations.append({
                    "type": "missing_required_field",
                    "description": f"缺少必需字段: {field}",
                    "field": field,
                    "severity": "high"
                })
        
        # 示例：检查禁用词汇
        prohibited_terms = rules.get("prohibited_terms", [])
        for term in prohibited_terms:
            if term.lower() in content.lower():
                violations.append({
                    "type": "prohibited_term_found",
                    "description": f"发现禁用词汇: {term}",
                    "term": term,
                    "severity": "medium"
                })
        
        return {
            "violations": violations,
            "compliance_score": max(0, 1.0 - len(violations) * 0.2)
        }
    
    async def _apply_operational_rules(self, content: str, data: Dict[str, Any], rules: Dict[str, Any]) -> Dict[str, Any]:
        """应用运营审计规则"""
        violations = []
        risk_indicators = []
        
        # 示例：检查流程完整性
        required_steps = rules.get("required_process_steps", [])
        completed_steps = data.get("completed_steps", [])
        
        for step in required_steps:
            if step not in completed_steps:
                violations.append({
                    "type": "incomplete_process",
                    "description": f"流程步骤未完成: {step}",
                    "step": step,
                    "severity": "medium"
                })
        
        # 示例：检查时间合规性
        if "duration" in data:
            max_duration = rules.get("max_duration_hours", 24)
            actual_duration = float(data.get("duration", 0))
            
            if actual_duration > max_duration:
                risk_indicators.append({
                    "type": "excessive_duration",
                    "description": f"处理时间过长: {actual_duration}小时",
                    "value": actual_duration,
                    "severity": "low"
                })
        
        return {
            "violations": violations,
            "risk_indicators": risk_indicators,
            "operational_score": max(0, 1.0 - len(violations) * 0.15)
        }
    
    async def _extract_financial_data(self, content: str, extraction_rules: Dict[str, Any]) -> Dict[str, Any]:
        """提取财务数据"""
        # 这里应该实现实际的数据提取逻辑
        # 暂时返回模拟数据
        extracted_data = {
            "revenue": 100000,
            "expenses": 80000,
            "assets": 500000,
            "liabilities": 200000,
            "cash_flow": 20000
        }
        
        return extracted_data
    
    async def _validate_compliance(self, data: Dict[str, Any], criteria: Dict[str, Any]) -> Dict[str, Any]:
        """验证合规性"""
        compliance_checks = []
        overall_compliant = True
        
        for criterion, requirement in criteria.items():
            actual_value = data.get(criterion)
            compliant = actual_value == requirement
            
            compliance_checks.append({
                "criterion": criterion,
                "required": requirement,
                "actual": actual_value,
                "compliant": compliant
            })
            
            if not compliant:
                overall_compliant = False
        
        return {
            "overall_compliant": overall_compliant,
            "compliance_checks": compliance_checks,
            "compliance_rate": sum(1 for c in compliance_checks if c["compliant"]) / len(compliance_checks) if compliance_checks else 0
        }
    
    async def _analyze_patterns(self, data: Dict[str, Any], findings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析模式和异常"""
        patterns = {
            "anomalies": [],
            "trends": [],
            "correlations": []
        }
        
        # 简单的异常检测
        if findings:
            severity_counts = {}
            for finding in findings:
                severity = finding.get("severity", "unknown")
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
            
            if severity_counts.get("high", 0) > 3:
                patterns["anomalies"].append({
                    "type": "high_severity_cluster",
                    "description": "高严重性问题聚集",
                    "count": severity_counts["high"]
                })
        
        return patterns
    
    async def _generate_findings(self, analysis_results: Dict[str, Any], template: str) -> Dict[str, Any]:
        """生成发现总结"""
        findings = []
        recommendations = []
        
        # 从分析结果中提取发现
        for rule_name, result in analysis_results.items():
            if result.get("violations"):
                for violation in result["violations"]:
                    findings.append({
                        "rule": rule_name,
                        "type": violation.get("type"),
                        "description": violation.get("description"),
                        "severity": violation.get("severity", "medium"),
                        "risk_level": violation.get("severity", "medium")
                    })
        
        # 生成建议
        if len(findings) > 0:
            recommendations.append("建议加强内部控制制度")
            recommendations.append("建议定期进行合规性检查")
        
        # 风险评估
        high_risk_count = len([f for f in findings if f.get("risk_level") == "high"])
        risk_level = "high" if high_risk_count > 0 else "medium" if len(findings) > 0 else "low"
        
        return {
            "executive_summary": f"审计发现 {len(findings)} 个问题，风险等级为 {risk_level}",
            "detailed_findings": findings,
            "risk_assessment": {
                "overall_risk_level": risk_level,
                "total_findings": len(findings),
                "high_risk_findings": high_risk_count
            },
            "recommendations": recommendations
        }
    
    async def _calculate_risk_score(self, findings: List[Dict[str, Any]] = None, risk_indicators: List[Dict[str, Any]] = None, analysis_results: Dict[str, Any] = None, **kwargs) -> Dict[str, Any]:
        """计算风险分数"""
        base_score = 0.0
        
        # 根据发现的问题计算分数
        if findings:
            for finding in findings:
                severity = finding.get("severity", "low")
                if severity == "high":
                    base_score += 0.3
                elif severity == "medium":
                    base_score += 0.2
                else:
                    base_score += 0.1
        
        # 根据风险指标调整分数
        if risk_indicators:
            base_score += len(risk_indicators) * 0.1
        
        # 确保分数在0-1范围内
        risk_score = min(1.0, base_score)
        
        # 确定风险等级
        if risk_score >= 0.7:
            risk_level = "high"
        elif risk_score >= 0.4:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "score": risk_score,
            "level": risk_level,
            "components": {
                "findings_impact": base_score,
                "risk_indicators_impact": len(risk_indicators) * 0.1 if risk_indicators else 0
            }
        }