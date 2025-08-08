"""
文档解析工具
"""
import os
import json
from typing import Dict, Any, List, Optional, Union
from pathlib import Path
from loguru import logger


class DocumentParser:
    """文档解析工具类"""
    
    def __init__(self):
        self.supported_formats = {
            '.txt': self._parse_text,
            '.json': self._parse_json,
            '.csv': self._parse_csv,
            '.xml': self._parse_xml,
            '.html': self._parse_html,
            '.md': self._parse_markdown
        }
    
    def parse_document(
        self, 
        file_path: str, 
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """解析文档"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext not in self.supported_formats:
            raise ValueError(f"不支持的文件格式: {file_ext}")
        
        options = options or {}
        
        try:
            # 获取文件基本信息
            file_info = self._get_file_info(file_path)
            
            # 解析文档内容
            parse_func = self.supported_formats[file_ext]
            content_data = parse_func(file_path, options)
            
            return {
                "file_info": file_info,
                "content": content_data,
                "format": file_ext[1:],  # 去掉点号
                "parser": f"{file_ext[1:]}_parser",
                "parsed_at": file_info["modified_time"]
            }
            
        except Exception as e:
            logger.error(f"文档解析失败 {file_path}: {e}")
            raise
    
    def parse_content(
        self, 
        content: str, 
        format_type: str, 
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """解析内容字符串"""
        options = options or {}
        
        if format_type == "json":
            return self._parse_json_content(content, options)
        elif format_type == "csv":
            return self._parse_csv_content(content, options)
        elif format_type == "xml":
            return self._parse_xml_content(content, options)
        elif format_type == "html":
            return self._parse_html_content(content, options)
        elif format_type == "markdown":
            return self._parse_markdown_content(content, options)
        elif format_type == "text":
            return self._parse_text_content(content, options)
        else:
            raise ValueError(f"不支持的内容格式: {format_type}")
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """提取文档元数据"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        file_info = self._get_file_info(file_path)
        file_ext = Path(file_path).suffix.lower()
        
        metadata = {
            "basic_info": file_info,
            "format_specific": {}
        }
        
        # 格式特定的元数据提取
        try:
            if file_ext == '.json':
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    metadata["format_specific"] = {
                        "json_structure": self._analyze_json_structure(data),
                        "key_count": len(data) if isinstance(data, dict) else None,
                        "item_count": len(data) if isinstance(data, list) else None
                    }
            
            elif file_ext == '.csv':
                metadata["format_specific"] = self._analyze_csv_structure(file_path)
            
            elif file_ext in ['.xml', '.html']:
                metadata["format_specific"] = self._analyze_xml_structure(file_path)
            
        except Exception as e:
            logger.warning(f"提取格式特定元数据失败 {file_path}: {e}")
            metadata["format_specific"] = {"error": str(e)}
        
        return metadata
    
    def convert_format(
        self, 
        source_path: str, 
        target_format: str, 
        output_path: Optional[str] = None
    ) -> str:
        """转换文档格式"""
        # 解析源文档
        source_data = self.parse_document(source_path)
        
        # 确定输出路径
        if not output_path:
            source_path_obj = Path(source_path)
            output_path = str(source_path_obj.with_suffix(f'.{target_format}'))
        
        # 转换并保存
        if target_format == "json":
            self._save_as_json(source_data["content"], output_path)
        elif target_format == "csv":
            self._save_as_csv(source_data["content"], output_path)
        elif target_format == "txt":
            self._save_as_text(source_data["content"], output_path)
        else:
            raise ValueError(f"不支持的目标格式: {target_format}")
        
        logger.info(f"格式转换完成: {source_path} -> {output_path}")
        return output_path
    
    def _get_file_info(self, file_path: str) -> Dict[str, Any]:
        """获取文件基本信息"""
        stat = os.stat(file_path)
        
        return {
            "file_name": os.path.basename(file_path),
            "file_path": file_path,
            "file_size": stat.st_size,
            "created_time": stat.st_ctime,
            "modified_time": stat.st_mtime,
            "file_extension": Path(file_path).suffix.lower()
        }
    
    def _parse_text(self, file_path: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析文本文件"""
        encoding = options.get("encoding", "utf-8")
        
        with open(file_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        return self._parse_text_content(content, options)
    
    def _parse_text_content(self, content: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析文本内容"""
        lines = content.split('\n')
        
        return {
            "raw_text": content,
            "lines": lines,
            "line_count": len(lines),
            "character_count": len(content),
            "word_count": len(content.split()),
            "empty_lines": sum(1 for line in lines if not line.strip()),
            "encoding": options.get("encoding", "utf-8")
        }
    
    def _parse_json(self, file_path: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析JSON文件"""
        encoding = options.get("encoding", "utf-8")
        
        with open(file_path, 'r', encoding=encoding) as f:
            data = json.load(f)
        
        return self._parse_json_content(json.dumps(data, ensure_ascii=False), options)
    
    def _parse_json_content(self, content: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析JSON内容"""
        try:
            data = json.loads(content)
            
            return {
                "data": data,
                "structure": self._analyze_json_structure(data),
                "size_info": {
                    "key_count": len(data) if isinstance(data, dict) else None,
                    "item_count": len(data) if isinstance(data, list) else None,
                    "depth": self._calculate_json_depth(data)
                },
                "data_types": self._analyze_json_types(data)
            }
        except json.JSONDecodeError as e:
            return {
                "error": f"JSON解析错误: {e}",
                "raw_content": content
            }
    
    def _parse_csv(self, file_path: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析CSV文件"""
        import csv
        
        encoding = options.get("encoding", "utf-8")
        delimiter = options.get("delimiter", ",")
        
        with open(file_path, 'r', encoding=encoding) as f:
            # 检测方言
            sample = f.read(1024)
            f.seek(0)
            sniffer = csv.Sniffer()
            
            try:
                dialect = sniffer.sniff(sample, delimiters=",;\t")
                delimiter = dialect.delimiter
            except:
                pass
            
            reader = csv.DictReader(f, delimiter=delimiter)
            rows = list(reader)
        
        return self._parse_csv_data(rows, delimiter)
    
    def _parse_csv_content(self, content: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析CSV内容"""
        import csv
        import io
        
        delimiter = options.get("delimiter", ",")
        
        # 使用StringIO处理字符串
        f = io.StringIO(content)
        reader = csv.DictReader(f, delimiter=delimiter)
        rows = list(reader)
        
        return self._parse_csv_data(rows, delimiter)
    
    def _parse_csv_data(self, rows: List[Dict], delimiter: str) -> Dict[str, Any]:
        """解析CSV数据"""
        if not rows:
            return {"error": "CSV文件为空"}
        
        headers = list(rows[0].keys())
        
        # 分析列数据类型
        column_types = {}
        for header in headers:
            values = [row[header] for row in rows if row[header]]
            column_types[header] = self._infer_column_type(values)
        
        return {
            "data": rows,
            "headers": headers,
            "row_count": len(rows),
            "column_count": len(headers),
            "column_types": column_types,
            "delimiter": delimiter,
            "sample_rows": rows[:5]  # 前5行作为样本
        }
    
    def _parse_xml(self, file_path: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析XML文件"""
        encoding = options.get("encoding", "utf-8")
        
        with open(file_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        return self._parse_xml_content(content, options)
    
    def _parse_xml_content(self, content: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析XML内容"""
        try:
            import xml.etree.ElementTree as ET
            
            root = ET.fromstring(content)
            
            # 转换为字典结构
            xml_dict = self._xml_to_dict(root)
            
            return {
                "data": xml_dict,
                "root_tag": root.tag,
                "structure": self._analyze_xml_structure_from_element(root),
                "namespaces": self._extract_namespaces(content)
            }
            
        except ET.ParseError as e:
            return {
                "error": f"XML解析错误: {e}",
                "raw_content": content
            }
    
    def _parse_html(self, file_path: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析HTML文件"""
        encoding = options.get("encoding", "utf-8")
        
        with open(file_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        return self._parse_html_content(content, options)
    
    def _parse_html_content(self, content: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析HTML内容"""
        import re
        
        # 提取标题
        title_match = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE | re.DOTALL)
        title = title_match.group(1).strip() if title_match else ""
        
        # 提取文本内容
        text_content = re.sub(r'<[^>]+>', '', content)
        text_content = re.sub(r'\s+', ' ', text_content).strip()
        
        # 提取链接
        links = re.findall(r'<a[^>]*href=["\'](.*?)["\'][^>]*>(.*?)</a>', content, re.IGNORECASE)
        
        # 提取图片
        images = re.findall(r'<img[^>]*src=["\'](.*?)["\'][^>]*>', content, re.IGNORECASE)
        
        # 提取标题标签
        headings = {}
        for level in range(1, 7):
            headings[f'h{level}'] = re.findall(f'<h{level}[^>]*>(.*?)</h{level}>', content, re.IGNORECASE)
        
        return {
            "title": title,
            "text_content": text_content,
            "links": [{"url": url, "text": text} for url, text in links],
            "images": images,
            "headings": headings,
            "raw_html": content,
            "structure": {
                "has_head": bool(re.search(r'<head[^>]*>', content, re.IGNORECASE)),
                "has_body": bool(re.search(r'<body[^>]*>', content, re.IGNORECASE)),
                "doctype": bool(re.search(r'<!DOCTYPE', content, re.IGNORECASE))
            }
        }
    
    def _parse_markdown(self, file_path: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析Markdown文件"""
        encoding = options.get("encoding", "utf-8")
        
        with open(file_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        return self._parse_markdown_content(content, options)
    
    def _parse_markdown_content(self, content: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """解析Markdown内容"""
        import re
        
        lines = content.split('\n')
        
        # 提取标题
        headings = []
        for line in lines:
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line.strip())
            if heading_match:
                level = len(heading_match.group(1))
                title = heading_match.group(2)
                headings.append({"level": level, "title": title})
        
        # 提取链接
        links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
        
        # 提取图片
        images = re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', content)
        
        # 提取代码块
        code_blocks = re.findall(r'```(\w*)\n(.*?)\n```', content, re.DOTALL)
        
        # 提取列表
        unordered_lists = re.findall(r'^[\*\-\+]\s+(.+)$', content, re.MULTILINE)
        ordered_lists = re.findall(r'^\d+\.\s+(.+)$', content, re.MULTILINE)
        
        return {
            "raw_content": content,
            "headings": headings,
            "links": [{"text": text, "url": url} for text, url in links],
            "images": [{"alt": alt, "src": src} for alt, src in images],
            "code_blocks": [{"language": lang, "code": code} for lang, code in code_blocks],
            "lists": {
                "unordered": unordered_lists,
                "ordered": ordered_lists
            },
            "structure": {
                "line_count": len(lines),
                "heading_count": len(headings),
                "link_count": len(links),
                "image_count": len(images),
                "code_block_count": len(code_blocks)
            }
        }
    
    def _analyze_json_structure(self, data: Any, depth: int = 0) -> Dict[str, Any]:
        """分析JSON结构"""
        if isinstance(data, dict):
            return {
                "type": "object",
                "keys": list(data.keys()),
                "key_count": len(data),
                "nested_structures": {
                    key: self._analyze_json_structure(value, depth + 1) 
                    for key, value in data.items() 
                    if isinstance(value, (dict, list)) and depth < 2
                }
            }
        elif isinstance(data, list):
            return {
                "type": "array",
                "length": len(data),
                "item_types": list(set(type(item).__name__ for item in data)),
                "sample_structure": self._analyze_json_structure(data[0], depth + 1) if data and depth < 2 else None
            }
        else:
            return {
                "type": type(data).__name__,
                "value": str(data)[:100] if len(str(data)) > 100 else data
            }
    
    def _calculate_json_depth(self, data: Any, current_depth: int = 0) -> int:
        """计算JSON深度"""
        if isinstance(data, dict):
            if not data:
                return current_depth
            return max(self._calculate_json_depth(value, current_depth + 1) for value in data.values())
        elif isinstance(data, list):
            if not data:
                return current_depth
            return max(self._calculate_json_depth(item, current_depth + 1) for item in data)
        else:
            return current_depth
    
    def _analyze_json_types(self, data: Any) -> Dict[str, int]:
        """分析JSON中的数据类型分布"""
        type_count = {}
        
        def count_types(obj):
            obj_type = type(obj).__name__
            type_count[obj_type] = type_count.get(obj_type, 0) + 1
            
            if isinstance(obj, dict):
                for value in obj.values():
                    count_types(value)
            elif isinstance(obj, list):
                for item in obj:
                    count_types(item)
        
        count_types(data)
        return type_count
    
    def _analyze_csv_structure(self, file_path: str) -> Dict[str, Any]:
        """分析CSV结构"""
        import csv
        
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            first_row = next(reader, None)
            row_count = sum(1 for _ in reader) + (1 if first_row else 0)
        
        return {
            "column_count": len(first_row) if first_row else 0,
            "estimated_row_count": row_count,
            "sample_header": first_row
        }
    
    def _analyze_xml_structure(self, file_path: str) -> Dict[str, Any]:
        """分析XML结构"""
        import xml.etree.ElementTree as ET
        
        tree = ET.parse(file_path)
        root = tree.getroot()
        
        return self._analyze_xml_structure_from_element(root)
    
    def _analyze_xml_structure_from_element(self, element) -> Dict[str, Any]:
        """从XML元素分析结构"""
        children = list(element)
        
        return {
            "tag": element.tag,
            "attributes": element.attrib,
            "child_count": len(children),
            "child_tags": list(set(child.tag for child in children)),
            "has_text": bool(element.text and element.text.strip()),
            "text_preview": element.text[:100] if element.text else None
        }
    
    def _xml_to_dict(self, element) -> Dict[str, Any]:
        """将XML元素转换为字典"""
        result = {}
        
        # 添加属性
        if element.attrib:
            result['@attributes'] = element.attrib
        
        # 添加文本内容
        if element.text and element.text.strip():
            result['text'] = element.text.strip()
        
        # 添加子元素
        children = {}
        for child in element:
            child_dict = self._xml_to_dict(child)
            
            if child.tag in children:
                if not isinstance(children[child.tag], list):
                    children[child.tag] = [children[child.tag]]
                children[child.tag].append(child_dict)
            else:
                children[child.tag] = child_dict
        
        result.update(children)
        return result
    
    def _extract_namespaces(self, xml_content: str) -> Dict[str, str]:
        """提取XML命名空间"""
        import re
        
        namespaces = {}
        ns_pattern = r'xmlns:?(\w*)\s*=\s*["\']([^"\']+)["\']'
        
        for match in re.finditer(ns_pattern, xml_content):
            prefix = match.group(1) or 'default'
            uri = match.group(2)
            namespaces[prefix] = uri
        
        return namespaces
    
    def _infer_column_type(self, values: List[str]) -> str:
        """推断列数据类型"""
        if not values:
            return "unknown"
        
        # 尝试解析为数字
        numeric_count = 0
        date_count = 0
        
        for value in values[:min(100, len(values))]:  # 只检查前100个值
            value = value.strip()
            
            # 检查是否为数字
            try:
                float(value)
                numeric_count += 1
                continue
            except ValueError:
                pass
            
            # 检查是否为日期
            import re
            if re.match(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', value):
                date_count += 1
        
        total_values = len(values[:min(100, len(values))])
        
        if numeric_count / total_values > 0.8:
            return "numeric"
        elif date_count / total_values > 0.8:
            return "date"
        else:
            return "text"
    
    def _save_as_json(self, data: Dict[str, Any], output_path: str):
        """保存为JSON格式"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _save_as_csv(self, data: Dict[str, Any], output_path: str):
        """保存为CSV格式"""
        import csv
        
        # 如果数据包含表格数据，直接保存
        if isinstance(data.get("data"), list) and data["data"]:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                if isinstance(data["data"][0], dict):
                    writer = csv.DictWriter(f, fieldnames=data["data"][0].keys())
                    writer.writeheader()
                    writer.writerows(data["data"])
                else:
                    writer = csv.writer(f)
                    writer.writerows(data["data"])
        else:
            # 否则保存为简单的键值对
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Key', 'Value'])
                for key, value in data.items():
                    writer.writerow([key, str(value)])
    
    def _save_as_text(self, data: Dict[str, Any], output_path: str):
        """保存为文本格式"""
        with open(output_path, 'w', encoding='utf-8') as f:
            if "raw_text" in data:
                f.write(data["raw_text"])
            elif "text_content" in data:
                f.write(data["text_content"])
            else:
                f.write(json.dumps(data, ensure_ascii=False, indent=2))