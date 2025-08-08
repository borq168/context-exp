"""
审计分析服务
"""
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from loguru import logger

from app.models.audit import AuditResult, AuditTask, AuditRule, AuditRuleType
from app.models.file import File
from app.models.user import User


class AuditAnalysisService:
    """审计分析服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def analyze_results_by_task(self, task_id: int, creator_id: int) -> Dict[str, Any]:
        """按任务分析审计结果"""
        task = self.db.query(AuditTask).filter(
            AuditTask.id == task_id,
            AuditTask.creator_id == creator_id
        ).first()
        
        if not task:
            raise ValueError("任务不存在")
        
        results = task.audit_results
        if not results:
            return {"message": "任务暂无结果"}
        
        # 基础统计
        total_results = len(results)
        
        # 风险等级统计
        risk_distribution = {}
        total_findings = 0
        confidence_scores = []
        
        for result in results:
            # 风险等级统计
            risk_level = result.risk_level or "unknown"
            risk_distribution[risk_level] = risk_distribution.get(risk_level, 0) + 1
            
            # 发现问题统计
            findings = result.findings or []
            total_findings += len(findings)
            
            # 置信度分数收集
            if result.confidence_score is not None:
                confidence_scores.append(result.confidence_score)
        
        # 计算平均置信度
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        # 生成分析报告
        analysis = {
            "task_info": {
                "task_id": task_id,
                "task_name": task.name,
                "rule_name": task.audit_rule.name,
                "rule_type": task.audit_rule.rule_type.value
            },
            "summary": {
                "total_results": total_results,
                "total_findings": total_findings,
                "average_confidence": round(avg_confidence, 3),
                "risk_distribution": risk_distribution
            },
            "detailed_analysis": self._generate_detailed_analysis(results),
            "recommendations": self._generate_task_recommendations(task, results)
        }
        
        return analysis
    
    def analyze_results_by_rule(
        self,
        rule_id: int,
        creator_id: int,
        date_range: Optional[Tuple[datetime, datetime]] = None
    ) -> Dict[str, Any]:
        """按规则分析审计结果"""
        rule = self.db.query(AuditRule).filter(
            AuditRule.id == rule_id,
            AuditRule.creator_id == creator_id
        ).first()
        
        if not rule:
            raise ValueError("规则不存在")
        
        # 获取规则相关的所有任务和结果
        query = self.db.query(AuditResult).join(AuditTask).filter(
            AuditTask.audit_rule_id == rule_id,
            AuditTask.creator_id == creator_id
        )
        
        if date_range:
            start_date, end_date = date_range
            query = query.filter(AuditResult.created_at >= start_date, AuditResult.created_at <= end_date)
        
        results = query.all()
        
        if not results:
            return {"message": "规则暂无执行结果"}
        
        # 时序分析
        timeline_analysis = self._analyze_timeline_trends(results)
        
        # 规则效果分析
        effectiveness_analysis = self._analyze_rule_effectiveness(rule, results)
        
        # 异常模式分析
        pattern_analysis = self._analyze_patterns(results)
        
        analysis = {
            "rule_info": {
                "rule_id": rule_id,
                "rule_name": rule.name,
                "rule_type": rule.rule_type.value,
                "is_active": rule.is_active
            },
            "timeline_analysis": timeline_analysis,
            "effectiveness_analysis": effectiveness_analysis,
            "pattern_analysis": pattern_analysis,
            "improvement_suggestions": self._generate_rule_improvements(rule, results)
        }
        
        return analysis
    
    def analyze_compliance_trends(
        self,
        creator_id: int,
        period_days: int = 30
    ) -> Dict[str, Any]:
        """分析合规趋势"""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)
        
        # 获取时间范围内的所有审计结果
        results = self.db.query(AuditResult).join(AuditTask).filter(
            AuditTask.creator_id == creator_id,
            AuditResult.created_at >= start_date,
            AuditResult.created_at <= end_date
        ).all()
        
        if not results:
            return {"message": "指定时间段内无审计结果"}
        
        # 按日期分组分析
        daily_stats = {}
        for result in results:
            date_key = result.created_at.date().isoformat()
            if date_key not in daily_stats:
                daily_stats[date_key] = {
                    "total_results": 0,
                    "findings_count": 0,
                    "risk_levels": {"low": 0, "medium": 0, "high": 0, "unknown": 0},
                    "average_confidence": []
                }
            
            stats = daily_stats[date_key]
            stats["total_results"] += 1
            stats["findings_count"] += len(result.findings or [])
            stats["risk_levels"][result.risk_level or "unknown"] += 1
            
            if result.confidence_score is not None:
                stats["average_confidence"].append(result.confidence_score)
        
        # 计算每日平均置信度
        for date_key in daily_stats:
            confidence_scores = daily_stats[date_key]["average_confidence"]
            daily_stats[date_key]["average_confidence"] = (
                sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
            )
        
        # 趋势分析
        trend_analysis = self._calculate_trends(daily_stats)
        
        return {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": period_days
            },
            "daily_statistics": daily_stats,
            "trend_analysis": trend_analysis,
            "summary": {
                "total_results": len(results),
                "total_findings": sum(len(r.findings or []) for r in results),
                "overall_risk_distribution": self._calculate_risk_distribution(results)
            }
        }
    
    def generate_comprehensive_report(
        self,
        creator_id: int,
        report_type: str = "summary",
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """生成综合审计报告"""
        filters = filters or {}
        
        # 构建查询
        query = self.db.query(AuditResult).join(AuditTask).filter(
            AuditTask.creator_id == creator_id
        )
        
        # 应用过滤器
        if "rule_type" in filters:
            query = query.join(AuditRule).filter(AuditRule.rule_type == filters["rule_type"])
        
        if "date_range" in filters:
            start_date, end_date = filters["date_range"]
            query = query.filter(AuditResult.created_at >= start_date, AuditResult.created_at <= end_date)
        
        if "risk_level" in filters:
            query = query.filter(AuditResult.risk_level == filters["risk_level"])
        
        results = query.all()
        
        if not results:
            return {"message": "没有找到符合条件的审计结果"}
        
        if report_type == "summary":
            return self._generate_summary_report(results)
        elif report_type == "detailed":
            return self._generate_detailed_report(results)
        elif report_type == "executive":
            return self._generate_executive_report(results, creator_id)
        else:
            raise ValueError(f"不支持的报告类型: {report_type}")
    
    def _generate_detailed_analysis(self, results: List[AuditResult]) -> Dict[str, Any]:
        """生成详细分析"""
        findings_by_type = {}
        recommendations_by_category = {}
        
        for result in results:
            # 分析发现问题
            findings = result.findings or []
            for finding in findings:
                if isinstance(finding, dict):
                    finding_type = finding.get("type", "unknown")
                    if finding_type not in findings_by_type:
                        findings_by_type[finding_type] = []
                    findings_by_type[finding_type].append(finding)
            
            # 分析建议
            recommendations = result.recommendations or []
            for rec in recommendations:
                if isinstance(rec, dict):
                    category = rec.get("category", "general")
                    if category not in recommendations_by_category:
                        recommendations_by_category[category] = []
                    recommendations_by_category[category].append(rec)
        
        return {
            "findings_by_type": findings_by_type,
            "recommendations_by_category": recommendations_by_category,
            "most_common_issues": self._get_most_common_issues(findings_by_type),
            "priority_recommendations": self._prioritize_recommendations(recommendations_by_category)
        }
    
    def _generate_task_recommendations(self, task: AuditTask, results: List[AuditResult]) -> List[str]:
        """为任务生成建议"""
        recommendations = []
        
        # 基于结果质量生成建议
        low_confidence_count = sum(1 for r in results if r.confidence_score and r.confidence_score < 0.5)
        if low_confidence_count > len(results) * 0.3:
            recommendations.append("建议优化审计规则，提高分析置信度")
        
        # 基于风险等级生成建议
        high_risk_count = sum(1 for r in results if r.risk_level == "high")
        if high_risk_count > 0:
            recommendations.append("发现高风险项目，建议立即采取纠正措施")
        
        # 基于发现问题数量生成建议
        total_findings = sum(len(r.findings or []) for r in results)
        if total_findings > len(results) * 5:  # 平均每个结果超过5个问题
            recommendations.append("问题较多，建议分阶段处理和监控")
        
        return recommendations
    
    def _analyze_timeline_trends(self, results: List[AuditResult]) -> Dict[str, Any]:
        """分析时序趋势"""
        if not results:
            return {}
        
        # 按月分组
        monthly_stats = {}
        for result in results:
            month_key = result.created_at.strftime("%Y-%m")
            if month_key not in monthly_stats:
                monthly_stats[month_key] = {
                    "count": 0,
                    "findings": 0,
                    "high_risk": 0,
                    "confidence_scores": []
                }
            
            stats = monthly_stats[month_key]
            stats["count"] += 1
            stats["findings"] += len(result.findings or [])
            if result.risk_level == "high":
                stats["high_risk"] += 1
            if result.confidence_score:
                stats["confidence_scores"].append(result.confidence_score)
        
        # 计算趋势
        months = sorted(monthly_stats.keys())
        if len(months) > 1:
            # 简单的趋势计算
            first_month = monthly_stats[months[0]]
            last_month = monthly_stats[months[-1]]
            
            findings_trend = "increasing" if last_month["findings"] > first_month["findings"] else "decreasing"
            risk_trend = "increasing" if last_month["high_risk"] > first_month["high_risk"] else "decreasing"
        else:
            findings_trend = "stable"
            risk_trend = "stable"
        
        return {
            "monthly_statistics": monthly_stats,
            "trends": {
                "findings": findings_trend,
                "risk_level": risk_trend
            },
            "period_covered": {
                "start": months[0] if months else None,
                "end": months[-1] if months else None
            }
        }
    
    def _analyze_rule_effectiveness(self, rule: AuditRule, results: List[AuditResult]) -> Dict[str, Any]:
        """分析规则效果"""
        total_executions = len(results)
        
        # 计算检出率
        results_with_findings = sum(1 for r in results if r.findings and len(r.findings) > 0)
        detection_rate = results_with_findings / total_executions if total_executions > 0 else 0
        
        # 计算平均置信度
        confidence_scores = [r.confidence_score for r in results if r.confidence_score is not None]
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        # 风险发现能力
        high_risk_detections = sum(1 for r in results if r.risk_level == "high")
        risk_detection_rate = high_risk_detections / total_executions if total_executions > 0 else 0
        
        # 效果评级
        if detection_rate > 0.7 and avg_confidence > 0.8:
            effectiveness_rating = "excellent"
        elif detection_rate > 0.5 and avg_confidence > 0.6:
            effectiveness_rating = "good"
        elif detection_rate > 0.3 and avg_confidence > 0.4:
            effectiveness_rating = "fair"
        else:
            effectiveness_rating = "poor"
        
        return {
            "total_executions": total_executions,
            "detection_rate": round(detection_rate, 3),
            "average_confidence": round(avg_confidence, 3),
            "risk_detection_rate": round(risk_detection_rate, 3),
            "effectiveness_rating": effectiveness_rating,
            "performance_metrics": {
                "results_with_findings": results_with_findings,
                "high_risk_detections": high_risk_detections,
                "low_confidence_results": sum(1 for s in confidence_scores if s < 0.5)
            }
        }
    
    def _analyze_patterns(self, results: List[AuditResult]) -> Dict[str, Any]:
        """分析异常模式"""
        patterns = {
            "recurring_issues": {},
            "anomalies": [],
            "correlations": []
        }
        
        # 分析重复出现的问题
        issue_types = {}
        for result in results:
            findings = result.findings or []
            for finding in findings:
                if isinstance(finding, dict):
                    issue_type = finding.get("type", "unknown")
                    issue_types[issue_type] = issue_types.get(issue_type, 0) + 1
        
        # 找出频繁出现的问题
        frequent_threshold = max(2, len(results) * 0.1)  # 至少出现2次或10%
        patterns["recurring_issues"] = {
            issue_type: count 
            for issue_type, count in issue_types.items() 
            if count >= frequent_threshold
        }
        
        # 检测异常（简单实现）
        confidence_scores = [r.confidence_score for r in results if r.confidence_score is not None]
        if confidence_scores:
            avg_confidence = sum(confidence_scores) / len(confidence_scores)
            std_confidence = (sum((x - avg_confidence) ** 2 for x in confidence_scores) / len(confidence_scores)) ** 0.5
            
            for result in results:
                if result.confidence_score and abs(result.confidence_score - avg_confidence) > 2 * std_confidence:
                    patterns["anomalies"].append({
                        "result_id": result.id,
                        "confidence_score": result.confidence_score,
                        "deviation": abs(result.confidence_score - avg_confidence),
                        "type": "confidence_anomaly"
                    })
        
        return patterns
    
    def _calculate_trends(self, daily_stats: Dict[str, Dict[str, Any]]) -> Dict[str, str]:
        """计算趋势"""
        dates = sorted(daily_stats.keys())
        if len(dates) < 2:
            return {"findings": "insufficient_data", "confidence": "insufficient_data"}
        
        # 计算发现问题数量趋势
        findings_counts = [daily_stats[date]["findings_count"] for date in dates]
        findings_trend = "increasing" if findings_counts[-1] > findings_counts[0] else "decreasing"
        
        # 计算置信度趋势
        confidence_scores = [daily_stats[date]["average_confidence"] for date in dates]
        confidence_trend = "increasing" if confidence_scores[-1] > confidence_scores[0] else "decreasing"
        
        return {
            "findings": findings_trend,
            "confidence": confidence_trend
        }
    
    def _calculate_risk_distribution(self, results: List[AuditResult]) -> Dict[str, int]:
        """计算风险分布"""
        distribution = {"low": 0, "medium": 0, "high": 0, "unknown": 0}
        for result in results:
            risk_level = result.risk_level or "unknown"
            distribution[risk_level] = distribution.get(risk_level, 0) + 1
        return distribution
    
    def _generate_summary_report(self, results: List[AuditResult]) -> Dict[str, Any]:
        """生成摘要报告"""
        return {
            "report_type": "summary",
            "generated_at": datetime.utcnow().isoformat(),
            "total_results": len(results),
            "risk_distribution": self._calculate_risk_distribution(results),
            "key_metrics": {
                "average_confidence": sum(r.confidence_score for r in results if r.confidence_score) / len([r for r in results if r.confidence_score]) if results else 0,
                "total_findings": sum(len(r.findings or []) for r in results),
                "high_risk_count": sum(1 for r in results if r.risk_level == "high")
            }
        }
    
    def _generate_detailed_report(self, results: List[AuditResult]) -> Dict[str, Any]:
        """生成详细报告"""
        return {
            "report_type": "detailed",
            "generated_at": datetime.utcnow().isoformat(),
            "summary": self._generate_summary_report(results),
            "detailed_analysis": self._generate_detailed_analysis(results),
            "individual_results": [
                {
                    "id": result.id,
                    "risk_level": result.risk_level,
                    "confidence_score": result.confidence_score,
                    "findings_count": len(result.findings or []),
                    "created_at": result.created_at.isoformat() if result.created_at else None
                }
                for result in results
            ]
        }
    
    def _generate_executive_report(self, results: List[AuditResult], creator_id: int) -> Dict[str, Any]:
        """生成执行摘要报告"""
        summary = self._generate_summary_report(results)
        
        # 获取关键洞察
        key_insights = []
        if summary["key_metrics"]["high_risk_count"] > 0:
            key_insights.append(f"发现 {summary['key_metrics']['high_risk_count']} 个高风险项目需要立即关注")
        
        if summary["key_metrics"]["average_confidence"] < 0.5:
            key_insights.append("审计分析置信度偏低，建议优化审计规则")
        
        # 获取行动建议
        action_items = []
        high_risk_results = [r for r in results if r.risk_level == "high"]
        if high_risk_results:
            action_items.append("立即处理高风险项目")
            action_items.append("建立高风险项目监控机制")
        
        return {
            "report_type": "executive",
            "generated_at": datetime.utcnow().isoformat(),
            "executive_summary": {
                "total_audits": len(results),
                "critical_issues": summary["key_metrics"]["high_risk_count"],
                "overall_compliance_score": max(0, 100 - summary["key_metrics"]["total_findings"] * 2)  # 简化计算
            },
            "key_insights": key_insights,
            "action_items": action_items,
            "risk_overview": summary["risk_distribution"]
        }
    
    def _get_most_common_issues(self, findings_by_type: Dict[str, List]) -> List[Dict[str, Any]]:
        """获取最常见问题"""
        issue_counts = [(issue_type, len(findings)) for issue_type, findings in findings_by_type.items()]
        issue_counts.sort(key=lambda x: x[1], reverse=True)
        
        return [
            {"issue_type": issue_type, "count": count}
            for issue_type, count in issue_counts[:5]  # 返回前5个最常见问题
        ]
    
    def _prioritize_recommendations(self, recommendations_by_category: Dict[str, List]) -> List[Dict[str, Any]]:
        """优先级排序建议"""
        prioritized = []
        
        # 简单优先级逻辑
        priority_order = ["security", "compliance", "financial", "operational", "general"]
        
        for category in priority_order:
            if category in recommendations_by_category:
                prioritized.extend([
                    {"category": category, "recommendation": rec, "priority": "high" if category in ["security", "compliance"] else "medium"}
                    for rec in recommendations_by_category[category][:3]  # 每个类别最多3个
                ])
        
        return prioritized
    
    def _generate_rule_improvements(self, rule: AuditRule, results: List[AuditResult]) -> List[str]:
        """生成规则改进建议"""
        improvements = []
        
        # 基于效果分析生成建议
        effectiveness = self._analyze_rule_effectiveness(rule, results)
        
        if effectiveness["detection_rate"] < 0.3:
            improvements.append("规则检出率较低，建议调整规则条件或阈值")
        
        if effectiveness["average_confidence"] < 0.6:
            improvements.append("分析置信度偏低，建议优化规则定义或增加验证步骤")
        
        if effectiveness["risk_detection_rate"] < 0.1:
            improvements.append("高风险检测能力不足，建议增强风险识别规则")
        
        # 基于模式分析生成建议
        patterns = self._analyze_patterns(results)
        if len(patterns["anomalies"]) > len(results) * 0.2:
            improvements.append("结果异常较多，建议检查规则稳定性")
        
        return improvements