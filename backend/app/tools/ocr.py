"""
OCR处理工具模块
"""
import os
import asyncio
from typing import Optional, List
from loguru import logger
from app.models.file import FileType
from config.settings import settings
import threading
from concurrent.futures import ThreadPoolExecutor

try:
    import paddleocr
    from PIL import Image
    import PyPDF2
    import docx
    import openpyxl
    OCR_AVAILABLE = True
except ImportError as e:
    logger.warning(f"OCR相关依赖未安装: {e}")
    OCR_AVAILABLE = False


class OCRProcessor:
    """OCR处理器（单例模式）"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(OCRProcessor, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.ocr_engine = None
        self._ocr_lock = threading.Lock()  # OCR操作锁，防止并发问题
        self._executor = ThreadPoolExecutor(max_workers=settings.ocr_max_workers)  # 线程池
        
        if OCR_AVAILABLE:
            try:
                # 延迟初始化PaddleOCR，只在第一次使用时初始化
                logger.info(f"OCR处理器初始化成功，线程池大小: {settings.ocr_max_workers}，PaddleOCR将在首次使用时加载")
            except Exception as e:
                logger.error(f"OCR处理器初始化失败: {e}")
        
        self._initialized = True
    
    def _ensure_ocr_engine(self):
        """确保OCR引擎已初始化"""
        if self.ocr_engine is None and OCR_AVAILABLE:
            with self._ocr_lock:
                if self.ocr_engine is None:
                    try:
                        logger.info("正在初始化PaddleOCR引擎...")
                        self.ocr_engine = paddleocr.PaddleOCR(
                            use_angle_cls=True,
                            lang=settings.ocr_lang if isinstance(settings.ocr_lang, str) else 'ch',
                            use_gpu=settings.use_gpu,
                            show_log=False  # 减少日志输出
                        )
                        logger.info("PaddleOCR引擎初始化成功")
                    except Exception as e:
                        logger.error(f"PaddleOCR引擎初始化失败: {e}")
                        self.ocr_engine = None
    
    async def process_file(self, file_path: str, file_type: FileType) -> Optional[str]:
        """处理文件并提取文本"""
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return None
        
        try:
            if file_type == FileType.PDF:
                return await self._process_pdf(file_path)
            elif file_type == FileType.DOCX:
                return await self._process_docx(file_path)
            elif file_type == FileType.XLSX:
                return await self._process_xlsx(file_path)
            elif file_type == FileType.IMAGE:
                return await self._process_image(file_path)
            else:
                logger.warning(f"不支持的文件类型: {file_type}")
                return None
                
        except Exception as e:
            logger.error(f"文件处理失败 {file_path}: {e}")
            return None
    
    async def _process_pdf(self, file_path: str) -> Optional[str]:
        """处理PDF文件"""
        if not OCR_AVAILABLE:
            return "OCR功能不可用"
        
        try:
            text_content = []
            
            # 首先尝试直接提取文本
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    page_text = page.extract_text()
                    if page_text.strip():
                        text_content.append(f"第{page_num + 1}页:\n{page_text}")
                    else:
                        # 如果无法直接提取文本，使用OCR
                        # 这里需要将PDF页面转换为图像后进行OCR
                        # 为简化实现，暂时跳过OCR处理
                        text_content.append(f"第{page_num + 1}页: [需要OCR处理]")
            
            return "\n\n".join(text_content)
            
        except Exception as e:
            logger.error(f"PDF处理失败: {e}")
            return None
    
    async def _process_docx(self, file_path: str) -> Optional[str]:
        """处理DOCX文件"""
        if not OCR_AVAILABLE:
            return "OCR功能不可用"
        
        try:
            doc = docx.Document(file_path)
            text_content = []
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # 处理表格
            for table in doc.tables:
                table_text = []
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        row_text.append(cell.text.strip())
                    table_text.append(" | ".join(row_text))
                text_content.append("\n表格:\n" + "\n".join(table_text))
            
            return "\n".join(text_content)
            
        except Exception as e:
            logger.error(f"DOCX处理失败: {e}")
            return None
    
    async def _process_xlsx(self, file_path: str) -> Optional[str]:
        """处理XLSX文件"""
        if not OCR_AVAILABLE:
            return "OCR功能不可用"
        
        try:
            workbook = openpyxl.load_workbook(file_path)
            text_content = []
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                text_content.append(f"工作表: {sheet_name}")
                
                # 获取有数据的区域
                max_row = sheet.max_row
                max_col = sheet.max_column
                
                if max_row > 1000 or max_col > 100:
                    # 如果数据量过大，只处理前1000行和前100列
                    max_row = min(max_row, 1000)
                    max_col = min(max_col, 100)
                
                for row in range(1, max_row + 1):
                    row_data = []
                    for col in range(1, max_col + 1):
                        cell_value = sheet.cell(row=row, column=col).value
                        if cell_value is not None:
                            row_data.append(str(cell_value))
                        else:
                            row_data.append("")
                    
                    if any(cell.strip() for cell in row_data):
                        text_content.append(" | ".join(row_data))
            
            return "\n".join(text_content)
            
        except Exception as e:
            logger.error(f"XLSX处理失败: {e}")
            return None
    
    async def _process_image(self, file_path: str) -> Optional[str]:
        """处理图像文件"""
        if not OCR_AVAILABLE:
            return "OCR功能不可用"
        
        # 确保OCR引擎已初始化
        self._ensure_ocr_engine()
        
        if not self.ocr_engine:
            return "OCR引擎初始化失败"
        
        try:
            logger.info(f"开始OCR处理图像: {file_path}")
            
            # 在线程池中执行OCR处理，避免阻塞事件循环
            def _ocr_sync():
                with self._ocr_lock:
                    return self.ocr_engine.ocr(file_path, cls=True)
            
            # 使用asyncio.wait_for添加超时控制
            result = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(self._executor, _ocr_sync),
                timeout=settings.ocr_timeout
            )
            
            if not result or not result[0]:
                return "未识别到文字内容"
            
            text_content = []
            for line_result in result[0]:
                if len(line_result) >= 2:
                    text = line_result[1][0]  # 获取识别的文字
                    confidence = line_result[1][1]  # 获取置信度
                    
                    # 只保留置信度较高的文字
                    if confidence > 0.6:  # 提高置信度阈值
                        text_content.append(text)
            
            logger.info(f"OCR处理完成，提取到 {len(text_content)} 行文字")
            return "\n".join(text_content)
            
        except asyncio.TimeoutError:
            logger.error(f"图像OCR处理超时: {file_path}")
            return "OCR处理超时"
        except Exception as e:
            logger.error(f"图像OCR处理失败: {e}")
            return None
    
    def extract_structured_data(self, text: str, file_type: FileType) -> Optional[dict]:
        """从文本中提取结构化数据"""
        # 这里可以根据不同文件类型实现特定的结构化数据提取逻辑
        # 例如：表格数据、关键字段、数值信息等
        
        if not text:
            return None
        
        structured_data = {
            "raw_text": text,
            "word_count": len(text.split()),
            "char_count": len(text),
            "file_type": file_type.value
        }
        
        # 简单的关键信息提取
        lines = text.split('\n')
        structured_data["line_count"] = len(lines)
        structured_data["non_empty_lines"] = len([line for line in lines if line.strip()])
        
        # 可以根据需要添加更复杂的提取逻辑
        return structured_data


# 全局OCR处理器实例
_ocr_processor = None

def get_ocr_processor() -> OCRProcessor:
    """获取全局OCR处理器实例"""
    global _ocr_processor
    if _ocr_processor is None:
        _ocr_processor = OCRProcessor()
    return _ocr_processor