"""
审计规则服务
"""
import json
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from loguru import logger

from app.models.audit import AuditRule, AuditRuleType
from app.models.user import User
from app.models.workspace import Workspace


class AuditRuleService:
    """审计规则服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_rule(
        self,
        name: str,
        description: str,
        rule_type: AuditRuleType,
        rule_definition: Dict[str, Any],
        creator: User,
        workspace: Optional[Workspace] = None,
        extraction_rules: Optional[Dict[str, Any]] = None,
        validation_rules: Optional[Dict[str, Any]] = None,
        priority: int = 1
    ) -> AuditRule:
        """创建审计规则"""
        # 验证规则定义
        validation_result = self.validate_rule_definition(rule_type, rule_definition)
        if not validation_result["valid"]:
            raise ValueError(f"规则定义无效: {', '.join(validation_result['errors'])}")
        
        # 检查名称冲突
        existing_rule = self.db.query(AuditRule).filter(
            AuditRule.name == name,
            AuditRule.creator_id == creator.id
        ).first()
        
        if existing_rule:
            raise ValueError(f"规则名称已存在: {name}")
        
        # 创建规则
        audit_rule = AuditRule(
            name=name,
            description=description,
            rule_type=rule_type,
            rule_definition=rule_definition,
            extraction_rules=extraction_rules or {},
            validation_rules=validation_rules or {},
            priority=priority,
            creator_id=creator.id,
            workspace_id=workspace.id if workspace else None,
            is_active=True,
            version="1.0"
        )
        
        self.db.add(audit_rule)
        self.db.commit()
        self.db.refresh(audit_rule)
        
        logger.info(f"创建审计规则: {name} (类型: {rule_type.value})")
        return audit_rule
    
    def get_rule(self, rule_id: int, creator_id: int) -> Optional[AuditRule]:
        """获取审计规则"""
        return self.db.query(AuditRule).filter(
            AuditRule.id == rule_id,
            AuditRule.creator_id == creator_id
        ).first()
    
    def get_rules_by_type(
        self,
        rule_type: AuditRuleType,
        creator_id: int,
        workspace_id: Optional[int] = None,
        is_active: Optional[bool] = None
    ) -> List[AuditRule]:
        """按类型获取审计规则"""
        query = self.db.query(AuditRule).filter(
            AuditRule.rule_type == rule_type,
            AuditRule.creator_id == creator_id
        )
        
        if workspace_id:
            query = query.filter(AuditRule.workspace_id == workspace_id)
        
        if is_active is not None:
            query = query.filter(AuditRule.is_active == is_active)
        
        return query.order_by(AuditRule.priority.desc()).all()
    
    def get_all_rules(
        self,
        creator_id: int,
        workspace_id: Optional[int] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[AuditRule]:
        """获取所有审计规则"""
        query = self.db.query(AuditRule).filter(AuditRule.creator_id == creator_id)
        
        if workspace_id:
            query = query.filter(AuditRule.workspace_id == workspace_id)
        
        if is_active is not None:
            query = query.filter(AuditRule.is_active == is_active)
        
        return query.order_by(AuditRule.priority.desc()).offset(skip).limit(limit).all()
    
    def update_rule(
        self,
        rule_id: int,
        creator_id: int,
        updates: Dict[str, Any]
    ) -> Optional[AuditRule]:
        """更新审计规则"""
        rule = self.get_rule(rule_id, creator_id)
        if not rule:
            return None
        
        # 验证更新的规则定义
        if "rule_definition" in updates:
            validation_result = self.validate_rule_definition(
                rule.rule_type, 
                updates["rule_definition"]
            )
            if not validation_result["valid"]:
                raise ValueError(f"规则定义无效: {', '.join(validation_result['errors'])}")
        
        # 应用更新
        for field, value in updates.items():
            if hasattr(rule, field):
                setattr(rule, field, value)
        
        # 更新版本号
        current_version = rule.version or "1.0"
        version_parts = current_version.split(".")
        patch_version = int(version_parts[-1]) + 1
        rule.version = f"{'.'.join(version_parts[:-1])}.{patch_version}"
        
        self.db.commit()
        self.db.refresh(rule)
        
        logger.info(f"更新审计规则: {rule.name} -> 版本 {rule.version}")
        return rule
    
    def delete_rule(self, rule_id: int, creator_id: int) -> bool:
        """删除审计规则"""
        rule = self.get_rule(rule_id, creator_id)
        if not rule:
            return False
        
        # 检查规则是否被任务使用
        if rule.audit_tasks:
            raise ValueError("无法删除正在使用的规则")
        
        self.db.delete(rule)
        self.db.commit()
        
        logger.info(f"删除审计规则: {rule.name}")
        return True
    
    def activate_rule(self, rule_id: int, creator_id: int) -> bool:
        """激活审计规则"""
        rule = self.get_rule(rule_id, creator_id)
        if not rule:
            return False
        
        rule.is_active = True
        self.db.commit()
        
        logger.info(f"激活审计规则: {rule.name}")
        return True
    
    def deactivate_rule(self, rule_id: int, creator_id: int) -> bool:
        """停用审计规则"""
        rule = self.get_rule(rule_id, creator_id)
        if not rule:
            return False
        
        rule.is_active = False
        self.db.commit()
        
        logger.info(f"停用审计规则: {rule.name}")
        return True
    
    def validate_rule_definition(
        self,
        rule_type: AuditRuleType,
        rule_definition: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证规则定义"""
        errors = []
        warnings = []
        
        if not rule_definition:
            errors.append("规则定义不能为空")
            return {"valid": False, "errors": errors, "warnings": warnings}
        
        if rule_type == AuditRuleType.FINANCIAL:
            # 验证财务审计规则
            required_fields = ["checks", "thresholds"]
            for field in required_fields:
                if field not in rule_definition:
                    errors.append(f"财务审计规则缺少必需字段: {field}")
            
            # 验证阈值配置
            if "thresholds" in rule_definition:
                thresholds = rule_definition["thresholds"]
                if not isinstance(thresholds, dict):
                    errors.append("thresholds 必须为字典类型")
                else:
                    for key, value in thresholds.items():
                        if not isinstance(value, (int, float)):
                            warnings.append(f"阈值 {key} 应为数值类型")
        
        elif rule_type == AuditRuleType.COMPLIANCE:
            # 验证合规审计规则
            required_fields = ["requirements", "validation_criteria"]
            for field in required_fields:
                if field not in rule_definition:
                    errors.append(f"合规审计规则缺少必需字段: {field}")
            
            # 验证合规要求
            if "requirements" in rule_definition:
                requirements = rule_definition["requirements"]
                if not isinstance(requirements, list):
                    errors.append("requirements 必须为列表类型")
        
        elif rule_type == AuditRuleType.OPERATIONAL:
            # 验证运营审计规则
            required_fields = ["process_steps", "quality_criteria"]
            for field in required_fields:
                if field not in rule_definition:
                    errors.append(f"运营审计规则缺少必需字段: {field}")
        
        elif rule_type == AuditRuleType.CUSTOM:
            # 自定义规则的基本验证
            if "logic" not in rule_definition:
                errors.append("自定义规则必须包含 logic 字段")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def get_rule_template(self, rule_type: AuditRuleType) -> Dict[str, Any]:
        """获取规则模板"""
        templates = {
            AuditRuleType.FINANCIAL: {
                "checks": [
                    "revenue_expenses_balance",
                    "cash_flow_analysis",
                    "asset_liability_ratio"
                ],
                "thresholds": {
                    "max_expense_ratio": 0.8,
                    "min_cash_flow": 10000,
                    "max_debt_ratio": 0.6
                },
                "alerts": {
                    "high_risk_threshold": 0.7,
                    "medium_risk_threshold": 0.4
                }
            },
            AuditRuleType.COMPLIANCE: {
                "requirements": [
                    "required_documentation",
                    "approval_workflows",
                    "data_retention_policies"
                ],
                "validation_criteria": {
                    "documentation_completeness": "mandatory",
                    "approval_chain_validation": "required",
                    "policy_adherence": "strict"
                },
                "penalties": {
                    "missing_documentation": "high",
                    "incomplete_approval": "medium",
                    "policy_violation": "high"
                }
            },
            AuditRuleType.OPERATIONAL: {
                "process_steps": [
                    "data_collection",
                    "analysis_execution", 
                    "quality_review",
                    "result_validation"
                ],
                "quality_criteria": {
                    "completeness_threshold": 0.95,
                    "accuracy_threshold": 0.98,
                    "timeliness_threshold": 24
                },
                "performance_metrics": {
                    "processing_time": "hours",
                    "error_rate": "percentage",
                    "success_rate": "percentage"
                }
            },
            AuditRuleType.CUSTOM: {
                "logic": {
                    "conditions": [],
                    "actions": [],
                    "parameters": {}
                },
                "metadata": {
                    "description": "",
                    "version": "1.0",
                    "author": ""
                }
            }
        }
        
        return templates.get(rule_type, {})
    
    def clone_rule(
        self,
        source_rule_id: int,
        creator_id: int,
        new_name: str,
        new_description: Optional[str] = None
    ) -> Optional[AuditRule]:
        """克隆审计规则"""
        source_rule = self.get_rule(source_rule_id, creator_id)
        if not source_rule:
            return None
        
        # 创建克隆规则
        cloned_rule = AuditRule(
            name=new_name,
            description=new_description or f"{source_rule.description} (克隆)",
            rule_type=source_rule.rule_type,
            rule_definition=source_rule.rule_definition.copy() if source_rule.rule_definition else {},
            extraction_rules=source_rule.extraction_rules.copy() if source_rule.extraction_rules else {},
            validation_rules=source_rule.validation_rules.copy() if source_rule.validation_rules else {},
            priority=source_rule.priority,
            creator_id=creator_id,
            workspace_id=source_rule.workspace_id,
            is_active=False,  # 克隆的规则默认为非激活状态
            version="1.0"
        )
        
        self.db.add(cloned_rule)
        self.db.commit()
        self.db.refresh(cloned_rule)
        
        logger.info(f"克隆审计规则: {source_rule.name} -> {new_name}")
        return cloned_rule
    
    def get_rule_usage_stats(self, rule_id: int, creator_id: int) -> Dict[str, Any]:
        """获取规则使用统计"""
        rule = self.get_rule(rule_id, creator_id)
        if not rule:
            return {}
        
        # 统计任务使用情况
        total_tasks = len(rule.audit_tasks)
        completed_tasks = len([t for t in rule.audit_tasks if t.status.value == "completed"])
        failed_tasks = len([t for t in rule.audit_tasks if t.status.value == "failed"])
        
        return {
            "rule_id": rule_id,
            "rule_name": rule.name,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "success_rate": completed_tasks / total_tasks if total_tasks > 0 else 0,
            "is_active": rule.is_active,
            "version": rule.version
        }