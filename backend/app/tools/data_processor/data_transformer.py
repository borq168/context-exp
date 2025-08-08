"""
数据转换工具
"""
import json
import re
from typing import Dict, Any, List, Optional, Union, Callable
from datetime import datetime, timedelta
from loguru import logger


class DataTransformer:
    """数据转换工具类"""
    
    def __init__(self):
        self.transformation_functions = self._load_transformation_functions()
    
    def _load_transformation_functions(self) -> Dict[str, Callable]:
        """加载转换函数"""
        return {
            # 基础类型转换
            'to_string': self._to_string,
            'to_int': self._to_int,
            'to_float': self._to_float,
            'to_bool': self._to_bool,
            
            # 字符串转换
            'to_uppercase': self._to_uppercase,
            'to_lowercase': self._to_lowercase,
            'to_title_case': self._to_title_case,
            'trim': self._trim,
            'remove_spaces': self._remove_spaces,
            'normalize_spaces': self._normalize_spaces,
            
            # 数值转换
            'round_number': self._round_number,
            'abs_value': self._abs_value,
            'format_currency': self._format_currency,
            'format_percentage': self._format_percentage,
            
            # 日期转换
            'parse_date': self._parse_date,
            'format_date': self._format_date,
            'date_add_days': self._date_add_days,
            
            # 列表转换
            'split_string': self._split_string,
            'join_list': self._join_list,
            'unique_list': self._unique_list,
            'sort_list': self._sort_list,
            
            # 字典转换
            'extract_keys': self._extract_keys,
            'extract_values': self._extract_values,
            'flatten_dict': self._flatten_dict,
            
            # 文本处理
            'remove_html_tags': self._remove_html_tags,
            'extract_numbers': self._extract_numbers,
            'mask_sensitive': self._mask_sensitive,
            'clean_text': self._clean_text
        }
    
    def transform_data(
        self, 
        data: Any, 
        transformations: List[Dict[str, Any]]
    ) -> Any:
        """执行数据转换"""
        result = data
        
        for transformation in transformations:
            transform_type = transformation.get('type')
            params = transformation.get('params', {})
            
            if transform_type in self.transformation_functions:
                try:
                    transform_func = self.transformation_functions[transform_type]
                    result = transform_func(result, **params)
                except Exception as e:
                    logger.error(f"转换失败 {transform_type}: {e}")
                    # 根据配置决定是否继续或停止
                    if transformation.get('stop_on_error', False):
                        raise
            else:
                logger.warning(f"未知的转换类型: {transform_type}")
        
        return result
    
    def transform_dict(
        self, 
        data: Dict[str, Any], 
        field_transformations: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """转换字典中的特定字段"""
        result = data.copy()
        
        for field_name, transformations in field_transformations.items():
            if field_name in result:
                try:
                    result[field_name] = self.transform_data(result[field_name], transformations)
                except Exception as e:
                    logger.error(f"字段 {field_name} 转换失败: {e}")
        
        return result
    
    def transform_list(
        self, 
        data: List[Any], 
        transformations: List[Dict[str, Any]],
        apply_to_items: bool = True
    ) -> List[Any]:
        """转换列表数据"""
        if apply_to_items:
            # 对每个列表项应用转换
            result = []
            for item in data:
                try:
                    transformed_item = self.transform_data(item, transformations)
                    result.append(transformed_item)
                except Exception as e:
                    logger.error(f"列表项转换失败: {e}")
                    result.append(item)  # 保留原始数据
            return result
        else:
            # 对整个列表应用转换
            return self.transform_data(data, transformations)
    
    def normalize_data(
        self, 
        data: Dict[str, Any], 
        normalization_rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """数据标准化"""
        result = {}
        
        for field_name, value in data.items():
            if field_name in normalization_rules:
                rule = normalization_rules[field_name]
                result[field_name] = self._apply_normalization_rule(value, rule)
            else:
                result[field_name] = value
        
        return result
    
    def map_values(
        self, 
        data: Any, 
        value_mapping: Dict[str, Any]
    ) -> Any:
        """值映射转换"""
        if isinstance(data, str):
            return value_mapping.get(data, data)
        elif isinstance(data, list):
            return [value_mapping.get(item, item) for item in data]
        elif isinstance(data, dict):
            return {key: value_mapping.get(value, value) for key, value in data.items()}
        else:
            return value_mapping.get(data, data)
    
    def aggregate_data(
        self, 
        data: List[Dict[str, Any]], 
        group_by: str, 
        aggregations: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """数据聚合"""
        # 按指定字段分组
        groups = {}
        for item in data:
            group_key = item.get(group_by)
            if group_key not in groups:
                groups[group_key] = []
            groups[group_key].append(item)
        
        # 执行聚合
        results = []
        for group_key, group_items in groups.items():
            aggregated = {group_by: group_key}
            
            for field, agg_func in aggregations.items():
                values = [item.get(field) for item in group_items if item.get(field) is not None]
                
                if agg_func == 'sum':
                    aggregated[f'{field}_sum'] = sum(values) if values else 0
                elif agg_func == 'avg':
                    aggregated[f'{field}_avg'] = sum(values) / len(values) if values else 0
                elif agg_func == 'count':
                    aggregated[f'{field}_count'] = len(values)
                elif agg_func == 'min':
                    aggregated[f'{field}_min'] = min(values) if values else None
                elif agg_func == 'max':
                    aggregated[f'{field}_max'] = max(values) if values else None
                elif agg_func == 'first':
                    aggregated[f'{field}_first'] = values[0] if values else None
                elif agg_func == 'last':
                    aggregated[f'{field}_last'] = values[-1] if values else None
            
            results.append(aggregated)
        
        return results
    
    def pivot_data(
        self, 
        data: List[Dict[str, Any]], 
        row_field: str, 
        col_field: str, 
        value_field: str,
        agg_func: str = 'sum'
    ) -> Dict[str, Any]:
        """数据透视"""
        pivot_table = {}
        
        for item in data:
            row_key = item.get(row_field)
            col_key = item.get(col_field)
            value = item.get(value_field)
            
            if row_key not in pivot_table:
                pivot_table[row_key] = {}
            
            if col_key not in pivot_table[row_key]:
                pivot_table[row_key][col_key] = []
            
            if value is not None:
                pivot_table[row_key][col_key].append(value)
        
        # 应用聚合函数
        for row_key in pivot_table:
            for col_key in pivot_table[row_key]:
                values = pivot_table[row_key][col_key]
                
                if agg_func == 'sum':
                    pivot_table[row_key][col_key] = sum(values)
                elif agg_func == 'avg':
                    pivot_table[row_key][col_key] = sum(values) / len(values) if values else 0
                elif agg_func == 'count':
                    pivot_table[row_key][col_key] = len(values)
                elif agg_func == 'min':
                    pivot_table[row_key][col_key] = min(values) if values else None
                elif agg_func == 'max':
                    pivot_table[row_key][col_key] = max(values) if values else None
        
        return pivot_table
    
    # 基础转换函数实现
    def _to_string(self, value: Any, **kwargs) -> str:
        """转换为字符串"""
        return str(value)
    
    def _to_int(self, value: Any, **kwargs) -> int:
        """转换为整数"""
        if isinstance(value, str):
            # 清理字符串中的非数字字符
            cleaned = re.sub(r'[^\d.-]', '', value)
            return int(float(cleaned)) if cleaned else 0
        return int(value)
    
    def _to_float(self, value: Any, **kwargs) -> float:
        """转换为浮点数"""
        if isinstance(value, str):
            # 清理字符串中的非数字字符（保留小数点）
            cleaned = re.sub(r'[^\d.-]', '', value)
            return float(cleaned) if cleaned else 0.0
        return float(value)
    
    def _to_bool(self, value: Any, **kwargs) -> bool:
        """转换为布尔值"""
        if isinstance(value, str):
            return value.lower() in ['true', '1', 'yes', '是', 'y', 'on']
        return bool(value)
    
    def _to_uppercase(self, value: str, **kwargs) -> str:
        """转换为大写"""
        return str(value).upper()
    
    def _to_lowercase(self, value: str, **kwargs) -> str:
        """转换为小写"""
        return str(value).lower()
    
    def _to_title_case(self, value: str, **kwargs) -> str:
        """转换为标题格式"""
        return str(value).title()
    
    def _trim(self, value: str, **kwargs) -> str:
        """去除首尾空白字符"""
        return str(value).strip()
    
    def _remove_spaces(self, value: str, **kwargs) -> str:
        """去除所有空格"""
        return str(value).replace(' ', '')
    
    def _normalize_spaces(self, value: str, **kwargs) -> str:
        """标准化空白字符"""
        return re.sub(r'\s+', ' ', str(value)).strip()
    
    def _round_number(self, value: Union[int, float], decimals: int = 2, **kwargs) -> float:
        """数字四舍五入"""
        return round(float(value), decimals)
    
    def _abs_value(self, value: Union[int, float], **kwargs) -> Union[int, float]:
        """绝对值"""
        return abs(value)
    
    def _format_currency(self, value: Union[int, float], currency: str = '¥', **kwargs) -> str:
        """格式化货币"""
        return f"{currency}{value:,.2f}"
    
    def _format_percentage(self, value: Union[int, float], decimals: int = 2, **kwargs) -> str:
        """格式化百分比"""
        return f"{value:.{decimals}f}%"
    
    def _parse_date(self, value: str, input_format: Optional[str] = None, **kwargs) -> str:
        """解析日期"""
        if input_format:
            try:
                parsed = datetime.strptime(str(value), input_format)
                return parsed.isoformat()
            except ValueError:
                pass
        
        # 尝试常见格式
        formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%m/%d/%Y',
            '%d/%m/%Y',
            '%Y年%m月%d日',
            '%Y-%m-%d %H:%M:%S'
        ]
        
        for fmt in formats:
            try:
                parsed = datetime.strptime(str(value), fmt)
                return parsed.isoformat()
            except ValueError:
                continue
        
        return str(value)  # 如果无法解析，返回原字符串
    
    def _format_date(self, value: str, output_format: str = '%Y-%m-%d', **kwargs) -> str:
        """格式化日期"""
        try:
            # 尝试解析ISO格式
            if 'T' in str(value):
                dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            else:
                dt = datetime.fromisoformat(str(value))
            return dt.strftime(output_format)
        except ValueError:
            return str(value)
    
    def _date_add_days(self, value: str, days: int = 0, **kwargs) -> str:
        """日期加减天数"""
        try:
            if 'T' in str(value):
                dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            else:
                dt = datetime.fromisoformat(str(value))
            new_dt = dt + timedelta(days=days)
            return new_dt.isoformat()
        except ValueError:
            return str(value)
    
    def _split_string(self, value: str, delimiter: str = ',', **kwargs) -> List[str]:
        """分割字符串"""
        return [item.strip() for item in str(value).split(delimiter)]
    
    def _join_list(self, value: List, delimiter: str = ',', **kwargs) -> str:
        """连接列表"""
        return delimiter.join(str(item) for item in value)
    
    def _unique_list(self, value: List, **kwargs) -> List:
        """去重列表"""
        return list(dict.fromkeys(value))  # 保持顺序的去重
    
    def _sort_list(self, value: List, reverse: bool = False, **kwargs) -> List:
        """排序列表"""
        try:
            return sorted(value, reverse=reverse)
        except TypeError:
            # 如果无法直接排序，转换为字符串后排序
            return sorted(value, key=str, reverse=reverse)
    
    def _extract_keys(self, value: Dict, **kwargs) -> List:
        """提取字典键"""
        return list(value.keys())
    
    def _extract_values(self, value: Dict, **kwargs) -> List:
        """提取字典值"""
        return list(value.values())
    
    def _flatten_dict(self, value: Dict, separator: str = '.', **kwargs) -> Dict:
        """扁平化字典"""
        def _flatten(obj, parent_key=''):
            items = []
            if isinstance(obj, dict):
                for k, v in obj.items():
                    new_key = f"{parent_key}{separator}{k}" if parent_key else k
                    items.extend(_flatten(v, new_key).items())
            else:
                return {parent_key: obj}
            return dict(items)
        
        return _flatten(value)
    
    def _remove_html_tags(self, value: str, **kwargs) -> str:
        """去除HTML标签"""
        return re.sub(r'<[^>]+>', '', str(value))
    
    def _extract_numbers(self, value: str, **kwargs) -> List[float]:
        """提取数字"""
        numbers = re.findall(r'-?\d+\.?\d*', str(value))
        return [float(num) for num in numbers]
    
    def _mask_sensitive(self, value: str, mask_char: str = '*', keep_start: int = 2, keep_end: int = 2, **kwargs) -> str:
        """敏感信息脱敏"""
        value_str = str(value)
        if len(value_str) <= keep_start + keep_end:
            return mask_char * len(value_str)
        
        start = value_str[:keep_start]
        end = value_str[-keep_end:] if keep_end > 0 else ''
        middle = mask_char * (len(value_str) - keep_start - keep_end)
        
        return start + middle + end
    
    def _clean_text(self, value: str, **kwargs) -> str:
        """清理文本"""
        text = str(value)
        
        # 去除多余空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 去除特殊字符（可选）
        if kwargs.get('remove_special_chars', False):
            text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', text)
        
        # 去除HTML标签
        if kwargs.get('remove_html', True):
            text = re.sub(r'<[^>]+>', '', text)
        
        return text.strip()
    
    def _apply_normalization_rule(self, value: Any, rule: Dict[str, Any]) -> Any:
        """应用标准化规则"""
        rule_type = rule.get('type')
        
        if rule_type == 'range':
            min_val = rule.get('min')
            max_val = rule.get('max')
            if min_val is not None and value < min_val:
                return min_val
            if max_val is not None and value > max_val:
                return max_val
            return value
        
        elif rule_type == 'enum':
            allowed_values = rule.get('values', [])
            default_value = rule.get('default')
            return value if value in allowed_values else default_value
        
        elif rule_type == 'regex':
            pattern = rule.get('pattern')
            replacement = rule.get('replacement', '')
            if pattern:
                return re.sub(pattern, replacement, str(value))
            return value
        
        elif rule_type == 'transform':
            transformations = rule.get('transformations', [])
            return self.transform_data(value, transformations)
        
        else:
            return value
    
    def create_transformation_pipeline(self, config: Dict[str, Any]) -> Callable:
        """创建转换管道"""
        transformations = config.get('transformations', [])
        
        def pipeline(data):
            return self.transform_data(data, transformations)
        
        return pipeline
    
    def validate_transformations(self, transformations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证转换配置"""
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        for i, transformation in enumerate(transformations):
            transform_type = transformation.get('type')
            
            if not transform_type:
                validation_result['errors'].append(f"转换 {i}: 缺少 'type' 字段")
                validation_result['valid'] = False
            elif transform_type not in self.transformation_functions:
                validation_result['errors'].append(f"转换 {i}: 未知的转换类型 '{transform_type}'")
                validation_result['valid'] = False
            
            # 检查必需参数
            params = transformation.get('params', {})
            if transform_type == 'round_number' and 'decimals' not in params:
                validation_result['warnings'].append(f"转换 {i}: 建议指定 'decimals' 参数")
        
        return validation_result