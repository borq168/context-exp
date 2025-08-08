"""
文件处理Executor Agent
"""
import os
import asyncio
from typing import Dict, Any, List
from loguru import logger

from .base_executor import BaseExecutor
from app.agents.base import AgentTask
from app.services.file import FileService


class FileProcessorExecutor(BaseExecutor):
    """文件处理执行器"""
    
    def __init__(self):
        super().__init__("File Processor Executor")
        self._setup_tools()
    
    def _setup_tools(self):
        """设置文件处理工具"""
        self.register_tool("extract_text", self._extract_text)
        self.register_tool("process_pdf", self._process_pdf)
        self.register_tool("process_image", self._process_image)
        self.register_tool("process_excel", self._process_excel)
        self.register_tool("validate_file", self._validate_file)
        self.register_tool("generate_thumbnail", self._generate_thumbnail)
    
    def get_capabilities(self) -> List[str]:
        """获取文件处理能力"""
        base_capabilities = super().get_capabilities()
        return base_capabilities + [
            "text_extraction",
            "pdf_processing",
            "image_processing", 
            "excel_processing",
            "file_validation",
            "thumbnail_generation",
            "batch_processing"
        ]
    
    async def _do_execute(self, task: AgentTask) -> Dict[str, Any]:
        """执行文件处理任务"""
        task_type = task.task_type
        parameters = task.parameters
        
        if task_type == "extract_text":
            return await self._handle_text_extraction(parameters)
        elif task_type == "process_file":
            return await self._handle_file_processing(parameters)
        elif task_type == "batch_process":
            return await self._handle_batch_processing(parameters)
        elif task_type == "validate_files":
            return await self._handle_file_validation(parameters)
        else:
            raise ValueError(f"不支持的任务类型: {task_type}")
    
    async def _handle_text_extraction(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理文本提取任务"""
        file_path = parameters.get("file_path")
        file_type = parameters.get("file_type", "auto")
        extract_options = parameters.get("options", {})
        
        if not file_path or not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 根据文件类型选择提取方法
        if file_type == "pdf" or file_path.lower().endswith('.pdf'):
            result = await self.call_tool("process_pdf", {
                "file_path": file_path,
                "extract_text": True,
                "options": extract_options
            })
        elif file_type == "image" or any(file_path.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']):
            result = await self.call_tool("process_image", {
                "file_path": file_path,
                "ocr_enabled": True,
                "options": extract_options
            })
        elif file_type == "excel" or any(file_path.lower().endswith(ext) for ext in ['.xlsx', '.xls']):
            result = await self.call_tool("process_excel", {
                "file_path": file_path,
                "extract_data": True,
                "options": extract_options
            })
        else:
            # 通用文本提取
            result = await self.call_tool("extract_text", {
                "file_path": file_path,
                "options": extract_options
            })
        
        if not result.get("success"):
            raise Exception(f"文本提取失败: {result.get('error')}")
        
        return {
            "extracted_text": result["result"].get("text", ""),
            "metadata": result["result"].get("metadata", {}),
            "file_info": {
                "path": file_path,
                "type": file_type,
                "size": os.path.getsize(file_path) if os.path.exists(file_path) else 0
            }
        }
    
    async def _handle_file_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理文件加工任务"""
        file_id = parameters.get("file_id")
        processing_tasks = parameters.get("tasks", [])
        
        results = {}
        
        for task_name in processing_tasks:
            if task_name == "extract_text":
                results[task_name] = await self._handle_text_extraction(parameters)
            elif task_name == "generate_thumbnail":
                thumbnail_result = await self.call_tool("generate_thumbnail", parameters)
                results[task_name] = thumbnail_result["result"] if thumbnail_result["success"] else None
            elif task_name == "validate":
                validation_result = await self.call_tool("validate_file", parameters)
                results[task_name] = validation_result["result"] if validation_result["success"] else None
        
        return {
            "file_id": file_id,
            "processing_results": results,
            "completed_tasks": list(results.keys()),
            "status": "completed"
        }
    
    async def _handle_batch_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理批量文件处理任务"""
        file_list = parameters.get("files", [])
        task_type = parameters.get("batch_task", "extract_text")
        max_concurrent = parameters.get("max_concurrent", 5)
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_single_file(file_info):
            async with semaphore:
                try:
                    if task_type == "extract_text":
                        return await self._handle_text_extraction(file_info)
                    elif task_type == "process_file":
                        return await self._handle_file_processing(file_info)
                    else:
                        return {"error": f"不支持的批量任务类型: {task_type}"}
                except Exception as e:
                    return {"error": str(e), "file": file_info}
        
        # 并发处理文件
        tasks = [process_single_file(file_info) for file_info in file_list]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 统计结果
        successful = sum(1 for r in results if isinstance(r, dict) and not r.get("error"))
        failed = len(results) - successful
        
        return {
            "total_files": len(file_list),
            "successful": successful,
            "failed": failed,
            "results": results,
            "batch_task": task_type
        }
    
    async def _handle_file_validation(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """处理文件验证任务"""
        files = parameters.get("files", [])
        validation_rules = parameters.get("rules", {})
        
        validation_results = []
        
        for file_info in files:
            result = await self.call_tool("validate_file", {
                "file_path": file_info.get("path"),
                "rules": validation_rules
            })
            
            validation_results.append({
                "file": file_info,
                "valid": result["success"] and result["result"].get("valid", False),
                "issues": result["result"].get("issues", []) if result["success"] else [result.get("error")]
            })
        
        total_files = len(files)
        valid_files = sum(1 for r in validation_results if r["valid"])
        
        return {
            "total_files": total_files,
            "valid_files": valid_files,
            "invalid_files": total_files - valid_files,
            "validation_results": validation_results
        }
    
    # 工具实现
    async def _extract_text(self, file_path: str, options: Dict[str, Any] = None) -> Dict[str, Any]:
        """通用文本提取工具"""
        try:
            # 这里应该调用实际的文本提取服务
            # 暂时返回模拟结果
            return {
                "text": f"从文件 {file_path} 提取的文本内容（模拟）",
                "metadata": {
                    "encoding": "utf-8",
                    "char_count": 100,
                    "word_count": 20
                }
            }
        except Exception as e:
            logger.error(f"文本提取失败: {e}")
            raise
    
    async def _process_pdf(self, file_path: str, extract_text: bool = True, options: Dict[str, Any] = None) -> Dict[str, Any]:
        """PDF处理工具"""
        try:
            # 这里应该调用实际的PDF处理服务
            return {
                "text": f"从PDF文件 {file_path} 提取的内容（模拟）",
                "page_count": 5,
                "metadata": {
                    "title": "示例PDF",
                    "author": "未知",
                    "creation_date": "2024-01-01"
                }
            }
        except Exception as e:
            logger.error(f"PDF处理失败: {e}")
            raise
    
    async def _process_image(self, file_path: str, ocr_enabled: bool = True, options: Dict[str, Any] = None) -> Dict[str, Any]:
        """图像处理工具"""
        try:
            # 这里应该调用实际的OCR服务
            return {
                "text": f"从图像 {file_path} 识别的文字（模拟）" if ocr_enabled else "",
                "image_info": {
                    "width": 800,
                    "height": 600,
                    "format": "PNG"
                },
                "ocr_confidence": 0.95 if ocr_enabled else None
            }
        except Exception as e:
            logger.error(f"图像处理失败: {e}")
            raise
    
    async def _process_excel(self, file_path: str, extract_data: bool = True, options: Dict[str, Any] = None) -> Dict[str, Any]:
        """Excel处理工具"""
        try:
            # 这里应该调用实际的Excel处理服务
            return {
                "data": [
                    {"列1": "值1", "列2": "值2"},
                    {"列1": "值3", "列2": "值4"}
                ] if extract_data else [],
                "sheet_info": {
                    "sheet_count": 1,
                    "row_count": 2,
                    "column_count": 2
                }
            }
        except Exception as e:
            logger.error(f"Excel处理失败: {e}")
            raise
    
    async def _validate_file(self, file_path: str, rules: Dict[str, Any] = None) -> Dict[str, Any]:
        """文件验证工具"""
        try:
            issues = []
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                issues.append("文件不存在")
            
            # 检查文件大小
            if rules and "max_size" in rules:
                file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                if file_size > rules["max_size"]:
                    issues.append(f"文件大小超过限制: {file_size} > {rules['max_size']}")
            
            # 检查文件类型
            if rules and "allowed_types" in rules:
                file_ext = os.path.splitext(file_path)[1].lower()
                if file_ext not in rules["allowed_types"]:
                    issues.append(f"文件类型不被允许: {file_ext}")
            
            return {
                "valid": len(issues) == 0,
                "issues": issues,
                "file_info": {
                    "path": file_path,
                    "size": os.path.getsize(file_path) if os.path.exists(file_path) else 0,
                    "extension": os.path.splitext(file_path)[1].lower()
                }
            }
        except Exception as e:
            logger.error(f"文件验证失败: {e}")
            raise
    
    async def _generate_thumbnail(self, file_path: str, options: Dict[str, Any] = None) -> Dict[str, Any]:
        """缩略图生成工具"""
        try:
            # 这里应该调用实际的缩略图生成服务
            thumbnail_path = file_path.replace(os.path.splitext(file_path)[1], "_thumb.jpg")
            
            return {
                "thumbnail_path": thumbnail_path,
                "thumbnail_size": options.get("size", "200x200") if options else "200x200",
                "generated": True
            }
        except Exception as e:
            logger.error(f"缩略图生成失败: {e}")
            raise