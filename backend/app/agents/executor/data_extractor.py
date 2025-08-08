"""
数据提取Executor Agent
"""
import re
import json
from typing import Dict, Any, List, Optional
from loguru import logger

from .base_executor import BaseExecutor
from app.agents.base import AgentTask


class DataExtractionExecutor(BaseExecutor):
    """数据提取执行器"""
    
    def __init__(self):
        super().__init__("Data Extraction Executor")
        self._setup_tools()
    
    def _setup_tools(self):
        """设置数据提取工具"""
        self.register_tool("extract_structured_data", self._extract_structured_data)
        self.register_tool("extract_patterns", self._extract_patterns)
        self.register_tool("extract_entities", self._extract_entities)
        self.register_tool("extract_tables", self._extract_tables)
        self.register_tool("extract_key_values", self._extract_key_values)
        self.register_tool("validate_extracted_data", self._validate_extracted_data)
        self.register_tool("transform_data", self._transform_data)
        self.register_tool("merge_data_sources", self._merge_data_sources)
    
    def get_capabilities(self) -> List[str]:
        """获取数据提取能力"""
        base_capabilities = super().get_capabilities()
        return base_capabilities + [
            "structured_data_extraction",
            "pattern_extraction",
            "entity_extraction",
            "table_extraction",
            "key_value_extraction",
            "data_validation",
            "data_transformation",
            "data_merging"
        ]
    
    async def _do_execute(self, task: AgentTask) -> Dict[str, Any]:
        """执行数据提取任务"""
        task_type = task.task_type
        parameters = task.parameters
        
        if task_type == "extract_from_text":
            return await self._handle_text_extraction(parameters)
        elif task_type == "extract_from_document":
            return await self._handle_document_extraction(parameters)
        elif task_type == "extract_structured":
            return await self._handle_structured_extraction(parameters)
        elif task_type == "batch_extract":
            return await self._handle_batch_extraction(parameters)
        else:
            raise ValueError(f"不支持的数据提取任务类型: {task_type}")
    
    async def _handle_text_extraction(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理文本数据提取任务"""
        text_content = parameters.get("text", "")
        extraction_rules = parameters.get("rules", {})
        output_format = parameters.get("format", "json")
        
        results = {
            "extracted_data": {},
            "patterns": [],
            "entities": [],
            "metadata": {
                "source_length": len(text_content),
                "extraction_rules": extraction_rules
            }
        }
        
        # 提取模式
        if extraction_rules.get("patterns"):
            pattern_result = await self.call_tool("extract_patterns", {
                "text": text_content,
                "patterns": extraction_rules["patterns"]
            })
            if pattern_result["success"]:
                results["patterns"] = pattern_result["result"]
        
        # 提取实体
        if extraction_rules.get("entities"):
            entity_result = await self.call_tool("extract_entities", {
                "text": text_content,
                "entity_types": extraction_rules["entities"]
            })
            if entity_result["success"]:
                results["entities"] = entity_result["result"]
        
        # 提取键值对
        if extraction_rules.get("key_values"):
            kv_result = await self.call_tool("extract_key_values", {
                "text": text_content,
                "key_patterns": extraction_rules["key_values"]
            })
            if kv_result["success"]:
                results["extracted_data"].update(kv_result["result"])
        
        # 数据验证
        if extraction_rules.get("validation"):
            validation_result = await self.call_tool("validate_extracted_data", {
                "data": results["extracted_data"],
                "validation_rules": extraction_rules["validation"]
            })
            if validation_result["success"]:
                results["validation"] = validation_result["result"]
        
        return results
    
    async def _handle_document_extraction(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理文档数据提取任务"""
        document_content = parameters.get("content", "")
        document_type = parameters.get("type", "general")
        extraction_config = parameters.get("config", {})
        
        results = {
            "document_type": document_type,
            "extracted_data": {},
            "tables": [],
            "structured_data": {},
            "metadata": {}
        }
        
        # 根据文档类型选择提取策略
        if document_type == "financial":
            # 财务文档提取
            financial_patterns = {
                "amounts": r"[\$￥€£]\s*[\d,]+\.?\d*",
                "dates": r"\d{4}[-/]\d{1,2}[-/]\d{1,2}",
                "percentages": r"\d+\.?\d*%"
            }
            pattern_result = await self.call_tool("extract_patterns", {
                "text": document_content,
                "patterns": financial_patterns
            })
            if pattern_result["success"]:
                results["extracted_data"]["financial_data"] = pattern_result["result"]
        
        elif document_type == "contract":
            # 合同文档提取
            contract_entities = ["party_names", "dates", "amounts", "terms"]
            entity_result = await self.call_tool("extract_entities", {
                "text": document_content,
                "entity_types": contract_entities
            })
            if entity_result["success"]:
                results["extracted_data"]["contract_data"] = entity_result["result"]
        
        # 提取表格数据
        if extraction_config.get("extract_tables", True):
            table_result = await self.call_tool("extract_tables", {
                "content": document_content,
                "table_config": extraction_config.get("table_config", {})
            })
            if table_result["success"]:
                results["tables"] = table_result["result"]
        
        # 提取结构化数据
        if extraction_config.get("structured_rules"):
            structured_result = await self.call_tool("extract_structured_data", {
                "content": document_content,
                "rules": extraction_config["structured_rules"]
            })
            if structured_result["success"]:
                results["structured_data"] = structured_result["result"]
        
        return results
    
    async def _handle_structured_extraction(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理结构化数据提取任务"""
        source_data = parameters.get("source", {})
        schema = parameters.get("schema", {})
        transformation_rules = parameters.get("transformations", [])
        
        # 提取结构化数据
        extraction_result = await self.call_tool("extract_structured_data", {
            "source": source_data,
            "schema": schema
        })
        
        if not extraction_result["success"]:
            raise Exception(f"结构化数据提取失败: {extraction_result.get('error')}")
        
        extracted_data = extraction_result["result"]
        
        # 应用数据转换
        if transformation_rules:
            transform_result = await self.call_tool("transform_data", {
                "data": extracted_data,
                "transformations": transformation_rules
            })
            if transform_result["success"]:
                extracted_data = transform_result["result"]
        
        return {
            "extracted_data": extracted_data,
            "schema": schema,
            "transformations_applied": len(transformation_rules)
        }
    
    async def _handle_batch_extraction(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理批量数据提取任务"""
        sources = parameters.get("sources", [])
        extraction_config = parameters.get("config", {})
        merge_strategy = parameters.get("merge_strategy", "append")
        
        extraction_results = []
        
        for i, source in enumerate(sources):
            try:
                # 为每个数据源执行提取
                if source.get("type") == "text":
                    result = await self._handle_text_extraction({
                        "text": source.get("content", ""),
                        "rules": extraction_config
                    })
                elif source.get("type") == "document":
                    result = await self._handle_document_extraction({
                        "content": source.get("content", ""),
                        "type": source.get("document_type", "general"),
                        "config": extraction_config
                    })
                else:
                    result = {"error": f"不支持的数据源类型: {source.get('type')}"}
                
                extraction_results.append({
                    "source_index": i,
                    "source_id": source.get("id", f"source_{i}"),
                    "success": "error" not in result,
                    "result": result
                })
                
            except Exception as e:
                extraction_results.append({
                    "source_index": i,
                    "source_id": source.get("id", f"source_{i}"),
                    "success": False,
                    "error": str(e)
                })
        
        # 合并结果
        if merge_strategy != "none":
            merge_result = await self.call_tool("merge_data_sources", {
                "results": extraction_results,
                "strategy": merge_strategy
            })
            merged_data = merge_result["result"] if merge_result["success"] else None
        else:
            merged_data = None
        
        # 统计结果
        successful_extractions = sum(1 for r in extraction_results if r["success"])
        
        return {
            "total_sources": len(sources),
            "successful_extractions": successful_extractions,
            "failed_extractions": len(sources) - successful_extractions,
            "extraction_results": extraction_results,
            "merged_data": merged_data,
            "merge_strategy": merge_strategy
        }
    
    # 工具实现
    async def _extract_structured_data(self, source: Any, schema: Dict[str, Any] = None, **kwargs) -> Dict[str, Any]:
        """提取结构化数据工具"""
        try:
            if isinstance(source, str):
                # 从文本中提取结构化数据
                structured_data = {}
                
                if schema:
                    for field_name, field_config in schema.items():
                        field_type = field_config.get("type", "string")
                        pattern = field_config.get("pattern")
                        
                        if pattern:
                            matches = re.findall(pattern, source)
                            if matches:
                                if field_type == "number":
                                    structured_data[field_name] = [float(m) for m in matches if m.replace('.', '').isdigit()]
                                elif field_type == "list":
                                    structured_data[field_name] = matches
                                else:
                                    structured_data[field_name] = matches[0] if len(matches) == 1 else matches
                
                return structured_data
            
            elif isinstance(source, dict):
                # 从字典中提取数据
                extracted = {}
                
                if schema:
                    for field_name, field_config in schema.items():
                        source_key = field_config.get("source_key", field_name)
                        if source_key in source:
                            extracted[field_name] = source[source_key]
                
                return extracted
            
            else:
                return {"error": "不支持的数据源类型"}
                
        except Exception as e:
            logger.error(f"结构化数据提取失败: {e}")
            raise
    
    async def _extract_patterns(self, text: str, patterns: Dict[str, str]) -> List[Dict[str, Any]]:
        """提取模式工具"""
        extracted_patterns = []
        
        for pattern_name, pattern_regex in patterns.items():
            try:
                matches = re.finditer(pattern_regex, text, re.IGNORECASE)
                for match in matches:
                    extracted_patterns.append({
                        "pattern": pattern_name,
                        "value": match.group(),
                        "position": {
                            "start": match.start(),
                            "end": match.end()
                        },
                        "groups": match.groups() if match.groups() else []
                    })
            except re.error as e:
                logger.warning(f"正则表达式错误 {pattern_name}: {e}")
        
        return extracted_patterns
    
    async def _extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, List[str]]:
        """提取实体工具"""
        entities = {}
        
        # 简单的实体提取实现
        for entity_type in entity_types:
            if entity_type == "dates":
                date_pattern = r"\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4}"
                entities[entity_type] = re.findall(date_pattern, text)
            
            elif entity_type == "emails":
                email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
                entities[entity_type] = re.findall(email_pattern, text)
            
            elif entity_type == "phone_numbers":
                phone_pattern = r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b|\b\d{11}\b"
                entities[entity_type] = re.findall(phone_pattern, text)
            
            elif entity_type == "amounts":
                amount_pattern = r"[\$￥€£]\s*[\d,]+\.?\d*|\d+\.?\d*\s*[元美元欧元英镑]"
                entities[entity_type] = re.findall(amount_pattern, text)
            
            elif entity_type == "percentages":
                percentage_pattern = r"\d+\.?\d*%"
                entities[entity_type] = re.findall(percentage_pattern, text)
            
            else:
                # 通用命名实体（简化实现）
                entities[entity_type] = []
        
        return entities
    
    async def _extract_tables(self, content: str, table_config: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """提取表格工具"""
        tables = []
        
        # 简单的表格检测 - 查找多行制表符分隔的内容
        lines = content.split('\n')
        current_table = []
        
        for line in lines:
            # 检测可能的表格行（包含多个制表符或多个空格分隔的内容）
            if '\t' in line or len(line.split()) > 2:
                columns = line.split('\t') if '\t' in line else line.split()
                if len(columns) > 1:
                    current_table.append(columns)
            else:
                # 如果当前表格有内容，保存它
                if len(current_table) > 1:  # 至少要有标题行和一行数据
                    tables.append({
                        "headers": current_table[0],
                        "rows": current_table[1:],
                        "row_count": len(current_table) - 1,
                        "column_count": len(current_table[0])
                    })
                current_table = []
        
        # 处理最后一个表格
        if len(current_table) > 1:
            tables.append({
                "headers": current_table[0],
                "rows": current_table[1:],
                "row_count": len(current_table) - 1,
                "column_count": len(current_table[0])
            })
        
        return tables
    
    async def _extract_key_values(self, text: str, key_patterns: Dict[str, str]) -> Dict[str, Any]:
        """提取键值对工具"""
        extracted_kv = {}
        
        for key_name, pattern in key_patterns.items():
            try:
                matches = re.search(pattern, text, re.IGNORECASE)
                if matches:
                    # 如果有分组，使用第一个分组作为值
                    value = matches.group(1) if matches.groups() else matches.group()
                    extracted_kv[key_name] = value.strip()
            except re.error as e:
                logger.warning(f"键值提取错误 {key_name}: {e}")
        
        return extracted_kv
    
    async def _validate_extracted_data(self, data: Dict[str, Any], validation_rules: Dict[str, Any]) -> Dict[str, Any]:
        """验证提取的数据工具"""
        validation_results = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        for field_name, rules in validation_rules.items():
            if field_name not in data:
                if rules.get("required", False):
                    validation_results["errors"].append(f"必需字段缺失: {field_name}")
                    validation_results["valid"] = False
                continue
            
            value = data[field_name]
            
            # 检查数据类型
            expected_type = rules.get("type")
            if expected_type:
                if expected_type == "number" and not isinstance(value, (int, float)):
                    try:
                        float(value)
                    except ValueError:
                        validation_results["errors"].append(f"字段 {field_name} 应为数字类型")
                        validation_results["valid"] = False
                
                elif expected_type == "string" and not isinstance(value, str):
                    validation_results["warnings"].append(f"字段 {field_name} 应为字符串类型")
            
            # 检查值范围
            if "min_value" in rules and isinstance(value, (int, float)) and value < rules["min_value"]:
                validation_results["errors"].append(f"字段 {field_name} 值过小: {value} < {rules['min_value']}")
                validation_results["valid"] = False
            
            if "max_value" in rules and isinstance(value, (int, float)) and value > rules["max_value"]:
                validation_results["errors"].append(f"字段 {field_name} 值过大: {value} > {rules['max_value']}")
                validation_results["valid"] = False
            
            # 检查字符串长度
            if "min_length" in rules and isinstance(value, str) and len(value) < rules["min_length"]:
                validation_results["errors"].append(f"字段 {field_name} 长度过短")
                validation_results["valid"] = False
            
            if "max_length" in rules and isinstance(value, str) and len(value) > rules["max_length"]:
                validation_results["errors"].append(f"字段 {field_name} 长度过长")
                validation_results["valid"] = False
        
        return validation_results
    
    async def _transform_data(self, data: Dict[str, Any], transformations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """数据转换工具"""
        transformed_data = data.copy()
        
        for transformation in transformations:
            transform_type = transformation.get("type")
            field = transformation.get("field")
            
            if field not in transformed_data:
                continue
            
            value = transformed_data[field]
            
            if transform_type == "to_number":
                try:
                    transformed_data[field] = float(value) if '.' in str(value) else int(value)
                except ValueError:
                    pass
            
            elif transform_type == "to_string":
                transformed_data[field] = str(value)
            
            elif transform_type == "to_uppercase":
                if isinstance(value, str):
                    transformed_data[field] = value.upper()
            
            elif transform_type == "to_lowercase":
                if isinstance(value, str):
                    transformed_data[field] = value.lower()
            
            elif transform_type == "trim":
                if isinstance(value, str):
                    transformed_data[field] = value.strip()
            
            elif transform_type == "replace":
                if isinstance(value, str):
                    old_value = transformation.get("old", "")
                    new_value = transformation.get("new", "")
                    transformed_data[field] = value.replace(old_value, new_value)
            
            elif transform_type == "format_date":
                # 简单的日期格式化
                if isinstance(value, str):
                    # 这里可以添加更复杂的日期解析和格式化逻辑
                    transformed_data[field] = value
        
        return transformed_data
    
    async def _merge_data_sources(self, results: List[Dict[str, Any]], strategy: str) -> Dict[str, Any]:
        """合并数据源工具"""
        if strategy == "append":
            # 追加策略 - 将所有数据放入列表
            merged_data = {
                "sources": [],
                "all_extracted_data": [],
                "combined_patterns": [],
                "combined_entities": {}
            }
            
            for result in results:
                if result.get("success") and "result" in result:
                    source_data = result["result"]
                    merged_data["sources"].append(result["source_id"])
                    
                    if "extracted_data" in source_data:
                        merged_data["all_extracted_data"].append(source_data["extracted_data"])
                    
                    if "patterns" in source_data:
                        merged_data["combined_patterns"].extend(source_data["patterns"])
                    
                    if "entities" in source_data:
                        for entity_type, entities in source_data["entities"].items():
                            if entity_type not in merged_data["combined_entities"]:
                                merged_data["combined_entities"][entity_type] = []
                            merged_data["combined_entities"][entity_type].extend(entities)
            
            return merged_data
        
        elif strategy == "merge":
            # 合并策略 - 尝试智能合并相同字段
            merged_data = {}
            
            for result in results:
                if result.get("success") and "result" in result:
                    source_data = result["result"]
                    
                    if "extracted_data" in source_data:
                        for key, value in source_data["extracted_data"].items():
                            if key not in merged_data:
                                merged_data[key] = value
                            elif isinstance(merged_data[key], list) and isinstance(value, list):
                                merged_data[key].extend(value)
                            elif isinstance(merged_data[key], dict) and isinstance(value, dict):
                                merged_data[key].update(value)
            
            return merged_data
        
        else:
            return {"error": f"不支持的合并策略: {strategy}"}