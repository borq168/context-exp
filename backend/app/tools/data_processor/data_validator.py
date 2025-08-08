"""
数据验证工具
"""
import re
import json
from typing import Dict, Any, List, Optional, Union, Callable
from datetime import datetime
from loguru import logger


class DataValidator:
    """数据验证工具类"""
    
    def __init__(self):
        self.validation_rules = self._load_validation_rules()
    
    def _load_validation_rules(self) -> Dict[str, Callable]:
        """加载验证规则"""
        return {
            # 基础类型验证
            'required': self._validate_required,
            'type': self._validate_type,
            'nullable': self._validate_nullable,
            
            # 字符串验证
            'min_length': self._validate_min_length,
            'max_length': self._validate_max_length,
            'pattern': self._validate_pattern,
            'email': self._validate_email,
            'url': self._validate_url,
            'phone': self._validate_phone,
            'id_card': self._validate_id_card,
            
            # 数值验证
            'min_value': self._validate_min_value,
            'max_value': self._validate_max_value,
            'range': self._validate_range,
            'positive': self._validate_positive,
            'negative': self._validate_negative,
            
            # 日期验证
            'date_format': self._validate_date_format,
            'date_range': self._validate_date_range,
            'future_date': self._validate_future_date,
            'past_date': self._validate_past_date,
            
            # 集合验证
            'enum': self._validate_enum,
            'unique': self._validate_unique,
            'contains': self._validate_contains,
            'not_contains': self._validate_not_contains,
            
            # 复合验证
            'conditional': self._validate_conditional,
            'cross_field': self._validate_cross_field,
            'custom': self._validate_custom
        }
    
    def validate_data(
        self, 
        data: Any, 
        schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证数据"""
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'field_results': {}
        }
        
        if isinstance(data, dict):
            validation_result = self._validate_object(data, schema)
        elif isinstance(data, list):
            validation_result = self._validate_array(data, schema)
        else:
            validation_result = self._validate_single_value(data, schema)
        
        return validation_result
    
    def validate_field(
        self, 
        value: Any, 
        field_rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证单个字段"""
        field_result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        for rule_name, rule_config in field_rules.items():
            if rule_name in self.validation_rules:
                try:
                    rule_func = self.validation_rules[rule_name]
                    is_valid, message = rule_func(value, rule_config)
                    
                    if not is_valid:
                        field_result['valid'] = False
                        field_result['errors'].append({
                            'rule': rule_name,
                            'message': message,
                            'value': value
                        })
                
                except Exception as e:
                    logger.error(f"验证规则 {rule_name} 执行失败: {e}")
                    field_result['warnings'].append({
                        'rule': rule_name,
                        'message': f"验证规则执行失败: {e}",
                        'value': value
                    })
        
        return field_result
    
    def validate_batch(
        self, 
        data_list: List[Any], 
        schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """批量验证数据"""
        batch_result = {
            'total_items': len(data_list),
            'valid_items': 0,
            'invalid_items': 0,
            'results': [],
            'summary': {
                'success_rate': 0.0,
                'common_errors': {}
            }
        }
        
        error_counts = {}
        
        for i, item in enumerate(data_list):
            item_result = self.validate_data(item, schema)
            item_result['index'] = i
            
            batch_result['results'].append(item_result)
            
            if item_result['valid']:
                batch_result['valid_items'] += 1
            else:
                batch_result['invalid_items'] += 1
                
                # 统计错误类型
                for error in item_result.get('errors', []):
                    error_key = error.get('rule', 'unknown')
                    error_counts[error_key] = error_counts.get(error_key, 0) + 1
        
        # 计算成功率
        if batch_result['total_items'] > 0:
            batch_result['summary']['success_rate'] = batch_result['valid_items'] / batch_result['total_items']
        
        # 统计常见错误
        batch_result['summary']['common_errors'] = dict(
            sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        )
        
        return batch_result
    
    def create_schema(self, sample_data: Any) -> Dict[str, Any]:
        """根据样本数据创建验证schema"""
        if isinstance(sample_data, dict):
            return self._create_object_schema(sample_data)
        elif isinstance(sample_data, list):
            return self._create_array_schema(sample_data)
        else:
            return self._create_value_schema(sample_data)
    
    def _validate_object(self, data: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
        """验证对象"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'field_results': {}
        }
        
        schema_fields = schema.get('fields', {})
        required_fields = schema.get('required', [])
        
        # 检查必需字段
        for field in required_fields:
            if field not in data:
                result['valid'] = False
                result['errors'].append({
                    'field': field,
                    'rule': 'required',
                    'message': f"必需字段 '{field}' 缺失"
                })
        
        # 验证每个字段
        for field_name, field_value in data.items():
            if field_name in schema_fields:
                field_schema = schema_fields[field_name]
                field_result = self.validate_field(field_value, field_schema)
                result['field_results'][field_name] = field_result
                
                if not field_result['valid']:
                    result['valid'] = False
                    for error in field_result['errors']:
                        error['field'] = field_name
                        result['errors'].append(error)
                
                result['warnings'].extend(field_result['warnings'])
        
        return result
    
    def _validate_array(self, data: List[Any], schema: Dict[str, Any]) -> Dict[str, Any]:
        """验证数组"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'item_results': []
        }
        
        item_schema = schema.get('items', {})
        min_items = schema.get('min_items')
        max_items = schema.get('max_items')
        
        # 检查数组长度
        if min_items is not None and len(data) < min_items:
            result['valid'] = False
            result['errors'].append({
                'rule': 'min_items',
                'message': f"数组长度不能少于 {min_items} 项"
            })
        
        if max_items is not None and len(data) > max_items:
            result['valid'] = False
            result['errors'].append({
                'rule': 'max_items',
                'message': f"数组长度不能超过 {max_items} 项"
            })
        
        # 验证每个项目
        for i, item in enumerate(data):
            item_result = self.validate_data(item, item_schema)
            item_result['index'] = i
            result['item_results'].append(item_result)
            
            if not item_result['valid']:
                result['valid'] = False
                for error in item_result['errors']:
                    error['index'] = i
                    result['errors'].append(error)
        
        return result
    
    def _validate_single_value(self, data: Any, schema: Dict[str, Any]) -> Dict[str, Any]:
        """验证单个值"""
        return self.validate_field(data, schema)
    
    # 验证规则实现
    def _validate_required(self, value: Any, rule_config: Any) -> tuple[bool, str]:
        """验证必需字段"""
        if rule_config and (value is None or value == ''):
            return False, "字段值不能为空"
        return True, ""
    
    def _validate_type(self, value: Any, expected_type: str) -> tuple[bool, str]:
        """验证类型"""
        type_mapping = {
            'string': str,
            'int': int,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict
        }
        
        if expected_type in type_mapping:
            expected_python_type = type_mapping[expected_type]
            if not isinstance(value, expected_python_type):
                return False, f"期望类型 {expected_type}，实际类型 {type(value).__name__}"
        
        return True, ""
    
    def _validate_nullable(self, value: Any, nullable: bool) -> tuple[bool, str]:
        """验证是否可为空"""
        if not nullable and value is None:
            return False, "字段不能为null"
        return True, ""
    
    def _validate_min_length(self, value: str, min_length: int) -> tuple[bool, str]:
        """验证最小长度"""
        if len(str(value)) < min_length:
            return False, f"长度不能少于 {min_length} 个字符"
        return True, ""
    
    def _validate_max_length(self, value: str, max_length: int) -> tuple[bool, str]:
        """验证最大长度"""
        if len(str(value)) > max_length:
            return False, f"长度不能超过 {max_length} 个字符"
        return True, ""
    
    def _validate_pattern(self, value: str, pattern: str) -> tuple[bool, str]:
        """验证正则模式"""
        try:
            if not re.match(pattern, str(value)):
                return False, f"不匹配模式 {pattern}"
        except re.error as e:
            return False, f"正则表达式错误: {e}"
        return True, ""
    
    def _validate_email(self, value: str, enabled: bool) -> tuple[bool, str]:
        """验证邮箱格式"""
        if not enabled:
            return True, ""
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, str(value)):
            return False, "邮箱格式不正确"
        return True, ""
    
    def _validate_url(self, value: str, enabled: bool) -> tuple[bool, str]:
        """验证URL格式"""
        if not enabled:
            return True, ""
        
        url_pattern = r'^https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?$'
        if not re.match(url_pattern, str(value)):
            return False, "URL格式不正确"
        return True, ""
    
    def _validate_phone(self, value: str, enabled: bool) -> tuple[bool, str]:
        """验证手机号码"""
        if not enabled:
            return True, ""
        
        phone_pattern = r'^1[3-9]\d{9}$'
        if not re.match(phone_pattern, str(value)):
            return False, "手机号码格式不正确"
        return True, ""
    
    def _validate_id_card(self, value: str, enabled: bool) -> tuple[bool, str]:
        """验证身份证号码"""
        if not enabled:
            return True, ""
        
        id_pattern = r'^[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dX]$'
        if not re.match(id_pattern, str(value)):
            return False, "身份证号码格式不正确"
        return True, ""
    
    def _validate_min_value(self, value: Union[int, float], min_value: Union[int, float]) -> tuple[bool, str]:
        """验证最小值"""
        if float(value) < min_value:
            return False, f"值不能小于 {min_value}"
        return True, ""
    
    def _validate_max_value(self, value: Union[int, float], max_value: Union[int, float]) -> tuple[bool, str]:
        """验证最大值"""
        if float(value) > max_value:
            return False, f"值不能大于 {max_value}"
        return True, ""
    
    def _validate_range(self, value: Union[int, float], range_config: Dict[str, Union[int, float]]) -> tuple[bool, str]:
        """验证数值范围"""
        min_val = range_config.get('min')
        max_val = range_config.get('max')
        
        if min_val is not None and float(value) < min_val:
            return False, f"值不能小于 {min_val}"
        
        if max_val is not None and float(value) > max_val:
            return False, f"值不能大于 {max_val}"
        
        return True, ""
    
    def _validate_positive(self, value: Union[int, float], enabled: bool) -> tuple[bool, str]:
        """验证正数"""
        if enabled and float(value) <= 0:
            return False, "值必须为正数"
        return True, ""
    
    def _validate_negative(self, value: Union[int, float], enabled: bool) -> tuple[bool, str]:
        """验证负数"""
        if enabled and float(value) >= 0:
            return False, "值必须为负数"
        return True, ""
    
    def _validate_date_format(self, value: str, date_format: str) -> tuple[bool, str]:
        """验证日期格式"""
        try:
            datetime.strptime(str(value), date_format)
        except ValueError:
            return False, f"日期格式不匹配 {date_format}"
        return True, ""
    
    def _validate_date_range(self, value: str, range_config: Dict[str, str]) -> tuple[bool, str]:
        """验证日期范围"""
        try:
            date_value = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            
            start_date = range_config.get('start')
            end_date = range_config.get('end')
            
            if start_date:
                start_dt = datetime.fromisoformat(start_date)
                if date_value < start_dt:
                    return False, f"日期不能早于 {start_date}"
            
            if end_date:
                end_dt = datetime.fromisoformat(end_date)
                if date_value > end_dt:
                    return False, f"日期不能晚于 {end_date}"
                    
        except ValueError as e:
            return False, f"日期解析失败: {e}"
        
        return True, ""
    
    def _validate_future_date(self, value: str, enabled: bool) -> tuple[bool, str]:
        """验证未来日期"""
        if not enabled:
            return True, ""
        
        try:
            date_value = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            if date_value <= datetime.now():
                return False, "日期必须是未来时间"
        except ValueError:
            return False, "日期格式不正确"
        
        return True, ""
    
    def _validate_past_date(self, value: str, enabled: bool) -> tuple[bool, str]:
        """验证过去日期"""
        if not enabled:
            return True, ""
        
        try:
            date_value = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            if date_value >= datetime.now():
                return False, "日期必须是过去时间"
        except ValueError:
            return False, "日期格式不正确"
        
        return True, ""
    
    def _validate_enum(self, value: Any, allowed_values: List[Any]) -> tuple[bool, str]:
        """验证枚举值"""
        if value not in allowed_values:
            return False, f"值必须是以下之一: {allowed_values}"
        return True, ""
    
    def _validate_unique(self, value: List[Any], enabled: bool) -> tuple[bool, str]:
        """验证列表唯一性"""
        if not enabled:
            return True, ""
        
        if len(value) != len(set(value)):
            return False, "列表中存在重复值"
        return True, ""
    
    def _validate_contains(self, value: Union[str, List], contains_config: Any) -> tuple[bool, str]:
        """验证包含关系"""
        if isinstance(contains_config, list):
            for item in contains_config:
                if item not in value:
                    return False, f"必须包含 {item}"
        else:
            if contains_config not in value:
                return False, f"必须包含 {contains_config}"
        
        return True, ""
    
    def _validate_not_contains(self, value: Union[str, List], not_contains_config: Any) -> tuple[bool, str]:
        """验证不包含关系"""
        if isinstance(not_contains_config, list):
            for item in not_contains_config:
                if item in value:
                    return False, f"不能包含 {item}"
        else:
            if not_contains_config in value:
                return False, f"不能包含 {not_contains_config}"
        
        return True, ""
    
    def _validate_conditional(self, value: Any, condition_config: Dict[str, Any]) -> tuple[bool, str]:
        """条件验证"""
        condition = condition_config.get('condition')
        then_rules = condition_config.get('then', {})
        else_rules = condition_config.get('else', {})
        
        # 简单的条件评估（可以扩展）
        condition_met = False
        if condition.get('field') and condition.get('operator') and condition.get('value'):
            # 这里需要访问完整的数据对象，暂时简化处理
            condition_met = True
        
        rules_to_apply = then_rules if condition_met else else_rules
        
        for rule_name, rule_config in rules_to_apply.items():
            if rule_name in self.validation_rules:
                is_valid, message = self.validation_rules[rule_name](value, rule_config)
                if not is_valid:
                    return False, message
        
        return True, ""
    
    def _validate_cross_field(self, value: Any, cross_field_config: Dict[str, Any]) -> tuple[bool, str]:
        """跨字段验证"""
        # 这个需要完整的数据上下文，暂时返回成功
        return True, ""
    
    def _validate_custom(self, value: Any, custom_config: Dict[str, Any]) -> tuple[bool, str]:
        """自定义验证"""
        validation_code = custom_config.get('code')
        if validation_code:
            try:
                # 注意：eval存在安全风险，生产环境应该使用更安全的方式
                result = eval(validation_code, {'value': value})
                if not result:
                    return False, custom_config.get('message', '自定义验证失败')
            except Exception as e:
                return False, f"自定义验证执行失败: {e}"
        
        return True, ""
    
    def _create_object_schema(self, sample_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建对象schema"""
        schema = {
            'type': 'object',
            'fields': {},
            'required': []
        }
        
        for field_name, field_value in sample_data.items():
            schema['fields'][field_name] = self._create_value_schema(field_value)
            if field_value is not None and field_value != '':
                schema['required'].append(field_name)
        
        return schema
    
    def _create_array_schema(self, sample_data: List[Any]) -> Dict[str, Any]:
        """创建数组schema"""
        schema = {
            'type': 'array',
            'min_items': 0,
            'max_items': 1000
        }
        
        if sample_data:
            schema['items'] = self._create_value_schema(sample_data[0])
        
        return schema
    
    def _create_value_schema(self, sample_value: Any) -> Dict[str, Any]:
        """创建值schema"""
        value_type = type(sample_value).__name__
        
        schema = {'type': value_type}
        
        if isinstance(sample_value, str):
            schema.update({
                'min_length': 0,
                'max_length': 1000
            })
            
            # 检测特殊格式
            if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', sample_value):
                schema['email'] = True
            elif re.match(r'^1[3-9]\d{9}$', sample_value):
                schema['phone'] = True
        
        elif isinstance(sample_value, (int, float)):
            schema.update({
                'min_value': 0,
                'max_value': 999999
            })
        
        elif isinstance(sample_value, list):
            schema = self._create_array_schema(sample_value)
        
        elif isinstance(sample_value, dict):
            schema = self._create_object_schema(sample_value)
        
        return schema