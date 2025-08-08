"""
数据提取工具
"""
import re
import json
from typing import Dict, Any, List, Optional, Pattern
from datetime import datetime
from loguru import logger


class DataExtractor:
    """数据提取工具类"""
    
    def __init__(self):
        self.predefined_patterns = self._load_predefined_patterns()
    
    def _load_predefined_patterns(self) -> Dict[str, Pattern]:
        """加载预定义的正则表达式模式"""
        patterns = {
            # 身份信息
            'id_card': re.compile(r'\b[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dX]\b'),
            'phone': re.compile(r'\b1[3-9]\d{9}\b'),
            'email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            
            # 金融信息
            'bank_card': re.compile(r'\b\d{16,19}\b'),
            'money_cny': re.compile(r'[￥¥]\s*[\d,]+\.?\d*|[\d,]+\.?\d*\s*[元]'),
            'money_usd': re.compile(r'\$\s*[\d,]+\.?\d*|[\d,]+\.?\d*\s*USD'),
            
            # 时间信息
            'date_ymd': re.compile(r'\b\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\b'),
            'date_mdy': re.compile(r'\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b'),
            'time': re.compile(r'\b\d{1,2}:\d{2}(:\d{2})?\b'),
            
            # 地址信息
            'postal_code': re.compile(r'\b\d{6}\b'),
            'ip_address': re.compile(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'),
            'url': re.compile(r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?'),
            
            # 证件信息
            'passport': re.compile(r'\b[GEP]\d{8}\b'),
            'license_plate': re.compile(r'\b[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领A-Z]{1}[A-Z]{1}[A-Z0-9]{4}[A-Z0-9挂学警港澳]{1}\b'),
            
            # 业务信息
            'contract_number': re.compile(r'\b[A-Z]{2,4}\d{6,12}\b'),
            'order_number': re.compile(r'\b[A-Z]{1,3}\d{8,15}\b'),
            'invoice_number': re.compile(r'\b\d{8,12}\b')
        }
        
        return patterns
    
    def extract_by_patterns(
        self, 
        text: str, 
        pattern_names: Optional[List[str]] = None,
        custom_patterns: Optional[Dict[str, str]] = None
    ) -> Dict[str, List[str]]:
        """根据模式提取数据"""
        results = {}
        
        # 使用预定义模式
        patterns_to_use = pattern_names or list(self.predefined_patterns.keys())
        
        for pattern_name in patterns_to_use:
            if pattern_name in self.predefined_patterns:
                pattern = self.predefined_patterns[pattern_name]
                matches = pattern.findall(text)
                results[pattern_name] = matches
        
        # 使用自定义模式
        if custom_patterns:
            for pattern_name, pattern_str in custom_patterns.items():
                try:
                    pattern = re.compile(pattern_str)
                    matches = pattern.findall(text)
                    results[pattern_name] = matches
                except re.error as e:
                    logger.warning(f"自定义模式 {pattern_name} 错误: {e}")
                    results[pattern_name] = []
        
        return results
    
    def extract_structured_data(
        self, 
        text: str, 
        schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """根据schema提取结构化数据"""
        extracted = {}
        
        for field_name, field_config in schema.items():
            field_type = field_config.get('type', 'string')
            pattern = field_config.get('pattern')
            required = field_config.get('required', False)
            multiple = field_config.get('multiple', False)
            
            if pattern:
                try:
                    regex = re.compile(pattern, re.IGNORECASE)
                    matches = regex.findall(text)
                    
                    if matches:
                        if multiple:
                            extracted[field_name] = self._convert_values(matches, field_type)
                        else:
                            extracted[field_name] = self._convert_value(matches[0], field_type)
                    elif required:
                        extracted[field_name] = None
                        logger.warning(f"必需字段 {field_name} 未找到匹配项")
                    
                except re.error as e:
                    logger.error(f"字段 {field_name} 的正则表达式错误: {e}")
                    if required:
                        extracted[field_name] = None
        
        return extracted
    
    def extract_table_data(
        self, 
        text: str, 
        table_config: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """提取表格数据"""
        table_config = table_config or {}
        
        # 检测表格分隔符
        separators = table_config.get('separators', ['\t', '|', ',', ' '])
        min_columns = table_config.get('min_columns', 2)
        
        lines = text.strip().split('\n')
        table_lines = []
        detected_separator = None
        
        # 检测最佳分隔符
        for separator in separators:
            separator_count = 0
            for line in lines:
                if line.count(separator) >= min_columns - 1:
                    separator_count += 1
            
            if separator_count > len(lines) * 0.3:  # 至少30%的行包含分隔符
                detected_separator = separator
                break
        
        if not detected_separator:
            # 如果没有检测到分隔符，尝试空格分割
            detected_separator = ' '
        
        # 提取表格行
        for line in lines:
            if detected_separator == ' ':
                # 空格分割需要特殊处理
                parts = line.split()
            else:
                parts = line.split(detected_separator)
            
            if len(parts) >= min_columns:
                parts = [part.strip() for part in parts]
                table_lines.append(parts)
        
        if not table_lines:
            return []
        
        # 假设第一行是标题行
        headers = table_lines[0]
        data_rows = table_lines[1:]
        
        # 转换为字典列表
        table_data = []
        for row in data_rows:
            row_dict = {}
            for i, header in enumerate(headers):
                if i < len(row):
                    row_dict[header] = row[i]
                else:
                    row_dict[header] = ""
            table_data.append(row_dict)
        
        return table_data
    
    def extract_key_value_pairs(
        self, 
        text: str, 
        kv_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, str]:
        """提取键值对"""
        kv_config = kv_config or {}
        
        # 常见的键值分隔符
        separators = kv_config.get('separators', [':', '=', '：', '＝'])
        key_pattern = kv_config.get('key_pattern', r'[\w\u4e00-\u9fff]+')
        value_pattern = kv_config.get('value_pattern', r'.+')
        
        key_values = {}
        
        for separator in separators:
            # 构建模式
            pattern = f'({key_pattern})\\s*{re.escape(separator)}\\s*({value_pattern})'
            
            matches = re.findall(pattern, text, re.MULTILINE)
            for key, value in matches:
                key = key.strip()
                value = value.strip()
                if key and value:
                    key_values[key] = value
        
        return key_values
    
    def extract_lists(
        self, 
        text: str, 
        list_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, List[str]]:
        """提取列表数据"""
        list_config = list_config or {}
        
        results = {}
        
        # 有序列表
        ordered_pattern = list_config.get('ordered_pattern', r'^\s*\d+[.)]\s*(.+)$')
        ordered_matches = re.findall(ordered_pattern, text, re.MULTILINE)
        if ordered_matches:
            results['ordered_list'] = [item.strip() for item in ordered_matches]
        
        # 无序列表
        unordered_pattern = list_config.get('unordered_pattern', r'^\s*[•\-\*]\s*(.+)$')
        unordered_matches = re.findall(unordered_pattern, text, re.MULTILINE)
        if unordered_matches:
            results['unordered_list'] = [item.strip() for item in unordered_matches]
        
        # 自定义列表模式
        custom_patterns = list_config.get('custom_patterns', {})
        for list_name, pattern in custom_patterns.items():
            try:
                matches = re.findall(pattern, text, re.MULTILINE)
                if matches:
                    results[list_name] = [item.strip() for item in matches]
            except re.error as e:
                logger.warning(f"自定义列表模式 {list_name} 错误: {e}")
        
        return results
    
    def extract_financial_data(
        self, 
        text: str, 
        financial_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """提取财务数据"""
        financial_config = financial_config or {}
        
        results = {}
        
        # 金额数据
        amounts = self.extract_by_patterns(text, ['money_cny', 'money_usd'])
        results['amounts'] = amounts
        
        # 财务指标
        indicators = {}
        
        # 收入相关
        revenue_patterns = [
            r'营业收入[：:\s]*([￥¥\d,.\s]+[万千百十亿元]*)',
            r'收入[：:\s]*([￥¥\d,.\s]+[万千百十亿元]*)',
            r'revenue[：:\s]*(\$?[\d,.\s]+)'
        ]
        
        for pattern in revenue_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                indicators['revenue'] = matches
                break
        
        # 成本相关
        cost_patterns = [
            r'营业成本[：:\s]*([￥¥\d,.\s]+[万千百十亿元]*)',
            r'成本[：:\s]*([￥¥\d,.\s]+[万千百十亿元]*)',
            r'cost[：:\s]*(\$?[\d,.\s]+)'
        ]
        
        for pattern in cost_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                indicators['cost'] = matches
                break
        
        # 利润相关
        profit_patterns = [
            r'净利润[：:\s]*([￥¥\d,.\s]+[万千百十亿元]*)',
            r'利润[：:\s]*([￥¥\d,.\s]+[万千百十亿元]*)',
            r'profit[：:\s]*(\$?[\d,.\s]+)'
        ]
        
        for pattern in profit_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                indicators['profit'] = matches
                break
        
        results['financial_indicators'] = indicators
        
        # 财务比率
        ratios = {}
        ratio_patterns = {
            'debt_ratio': r'资产负债率[：:\s]*(\d+\.?\d*%?)',
            'profit_margin': r'利润率[：:\s]*(\d+\.?\d*%?)',
            'roe': r'ROE[：:\s]*(\d+\.?\d*%?)',
            'roa': r'ROA[：:\s]*(\d+\.?\d*%?)'
        }
        
        for ratio_name, pattern in ratio_patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                ratios[ratio_name] = matches[0]
        
        results['financial_ratios'] = ratios
        
        return results
    
    def extract_contact_info(self, text: str) -> Dict[str, List[str]]:
        """提取联系信息"""
        contact_patterns = ['phone', 'email']
        results = self.extract_by_patterns(text, contact_patterns)
        
        # 地址提取（简化）
        address_pattern = r'([\u4e00-\u9fff]{2,}[省市区县][\u4e00-\u9fff\d\s]{5,})'
        addresses = re.findall(address_pattern, text)
        results['addresses'] = addresses
        
        # 邮编
        postal_codes = self.extract_by_patterns(text, ['postal_code'])
        results.update(postal_codes)
        
        return results
    
    def extract_dates_and_times(self, text: str) -> Dict[str, List[str]]:
        """提取日期和时间"""
        datetime_patterns = ['date_ymd', 'date_mdy', 'time']
        results = self.extract_by_patterns(text, datetime_patterns)
        
        # 中文日期
        chinese_date_pattern = r'\d{4}年\d{1,2}月\d{1,2}日'
        chinese_dates = re.findall(chinese_date_pattern, text)
        results['chinese_dates'] = chinese_dates
        
        # 相对时间
        relative_time_pattern = r'(今天|昨天|明天|前天|后天|上周|下周|上月|下月)'
        relative_times = re.findall(relative_time_pattern, text)
        results['relative_times'] = relative_times
        
        return results
    
    def extract_numbers_and_quantities(self, text: str) -> Dict[str, Any]:
        """提取数字和数量"""
        results = {}
        
        # 整数
        integers = re.findall(r'\b\d+\b', text)
        results['integers'] = [int(i) for i in integers]
        
        # 小数
        decimals = re.findall(r'\b\d+\.\d+\b', text)
        results['decimals'] = [float(d) for d in decimals]
        
        # 百分比
        percentages = re.findall(r'\d+\.?\d*%', text)
        results['percentages'] = percentages
        
        # 数量单位
        quantity_pattern = r'(\d+\.?\d*)\s*(个|只|件|台|辆|套|批|箱|包|袋|瓶|盒|张|本|份)'
        quantities = re.findall(quantity_pattern, text)
        results['quantities'] = [{'value': float(q[0]), 'unit': q[1]} for q in quantities]
        
        return results
    
    def extract_by_context(
        self, 
        text: str, 
        keywords: List[str], 
        context_window: int = 50
    ) -> Dict[str, List[str]]:
        """根据上下文关键词提取数据"""
        results = {}
        
        for keyword in keywords:
            contexts = []
            
            # 查找关键词位置
            for match in re.finditer(re.escape(keyword), text, re.IGNORECASE):
                start_pos = max(0, match.start() - context_window)
                end_pos = min(len(text), match.end() + context_window)
                context = text[start_pos:end_pos].strip()
                contexts.append(context)
            
            results[keyword] = contexts
        
        return results
    
    def _convert_value(self, value: str, value_type: str) -> Any:
        """转换单个值的类型"""
        try:
            if value_type == 'int':
                return int(value)
            elif value_type == 'float':
                return float(value)
            elif value_type == 'bool':
                return value.lower() in ['true', '1', 'yes', '是', '真']
            elif value_type == 'date':
                return self._parse_date(value)
            else:
                return value
        except (ValueError, TypeError):
            return value
    
    def _convert_values(self, values: List[str], value_type: str) -> List[Any]:
        """转换值列表的类型"""
        return [self._convert_value(value, value_type) for value in values]
    
    def _parse_date(self, date_str: str) -> Optional[str]:
        """解析日期字符串"""
        date_formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%m/%d/%Y',
            '%d/%m/%Y',
            '%Y年%m月%d日'
        ]
        
        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                return parsed_date.isoformat()
            except ValueError:
                continue
        
        return date_str  # 如果无法解析，返回原字符串
    
    def get_extraction_summary(self, text: str) -> Dict[str, Any]:
        """获取提取摘要"""
        summary = {
            "text_length": len(text),
            "extraction_timestamp": datetime.now().isoformat(),
            "patterns_detected": {},
            "data_types_found": []
        }
        
        # 检测各种模式
        all_patterns = self.extract_by_patterns(text)
        
        for pattern_name, matches in all_patterns.items():
            if matches:
                summary["patterns_detected"][pattern_name] = len(matches)
                summary["data_types_found"].append(pattern_name)
        
        # 统计信息
        summary["total_patterns"] = len(summary["patterns_detected"])
        summary["total_extractions"] = sum(summary["patterns_detected"].values())
        
        return summary