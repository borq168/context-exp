"""
文本嵌入处理模块
"""
import re
from typing import List, Dict, Any, Optional
from loguru import logger
from config.settings import settings

try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_openai import OpenAIEmbeddings
    LANGCHAIN_AVAILABLE = True
except ImportError as e:
    logger.warning(f"LangChain相关依赖未安装: {e}")
    LANGCHAIN_AVAILABLE = False


class EmbeddingProcessor:
    """文本嵌入处理器"""
    
    def __init__(self):
        self.embeddings = None
        self.text_splitter = None
        
        if LANGCHAIN_AVAILABLE:
            try:
                # 初始化OpenAI嵌入模型
                self.embeddings = OpenAIEmbeddings(
                    openai_api_key=settings.openai_api_key,
                    openai_api_base=settings.openai_base_url,
                    model="text-embedding-ada-002"
                )
                
                # 初始化文本分割器
                self.text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1000,
                    chunk_overlap=200,
                    length_function=len,
                    separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""]
                )
                
                logger.info("文本嵌入处理器初始化成功")
                
            except Exception as e:
                logger.error(f"文本嵌入处理器初始化失败: {e}")
                self.embeddings = None
                self.text_splitter = None
    
    def split_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """分割文本为块"""
        if not self.text_splitter:
            logger.error("文本分割器未初始化")
            return []
        
        try:
            # 预处理文本
            cleaned_text = self._preprocess_text(text)
            
            # 分割文本
            chunks = self.text_splitter.split_text(cleaned_text)
            
            # 构建带元数据的文本块
            text_chunks = []
            for i, chunk in enumerate(chunks):
                chunk_metadata = {
                    "chunk_index": i,
                    "chunk_size": len(chunk),
                    "original_length": len(text)
                }
                
                if metadata:
                    chunk_metadata.update(metadata)
                
                text_chunks.append({
                    "text": chunk,
                    "metadata": chunk_metadata
                })
            
            logger.info(f"文本分割完成，生成 {len(text_chunks)} 个文本块")
            return text_chunks
            
        except Exception as e:
            logger.error(f"文本分割失败: {e}")
            return []
    
    def _preprocess_text(self, text: str) -> str:
        """预处理文本"""
        if not text:
            return ""
        
        # 去除多余空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 去除特殊字符（保留中文、英文、数字、基本标点）
        text = re.sub(r'[^\u4e00-\u9fff\w\s.,!?;:()【】""''「」\-\+\=\*\/\%\$￥]', '', text)
        
        # 去除首尾空白
        text = text.strip()
        
        return text
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """生成文本嵌入向量"""
        if not self.embeddings:
            logger.error("嵌入模型未初始化")
            return []
        
        try:
            # 过滤空文本
            valid_texts = [text for text in texts if text.strip()]
            
            if not valid_texts:
                logger.warning("没有有效的文本用于生成嵌入")
                return []
            
            # 生成嵌入向量
            vectors = self.embeddings.embed_documents(valid_texts)
            
            logger.info(f"成功生成 {len(vectors)} 个嵌入向量")
            return vectors
            
        except Exception as e:
            logger.error(f"生成嵌入向量失败: {e}")
            return []
    
    def generate_query_embedding(self, query: str) -> Optional[List[float]]:
        """生成查询文本的嵌入向量"""
        if not self.embeddings:
            logger.error("嵌入模型未初始化")
            return None
        
        try:
            # 预处理查询文本
            cleaned_query = self._preprocess_text(query)
            
            if not cleaned_query:
                logger.warning("查询文本为空")
                return None
            
            # 生成嵌入向量
            vector = self.embeddings.embed_query(cleaned_query)
            
            logger.info("成功生成查询嵌入向量")
            return vector
            
        except Exception as e:
            logger.error(f"生成查询嵌入向量失败: {e}")
            return None
    
    def process_document(
        self,
        text: str,
        file_id: int,
        file_name: str,
        file_type: str
    ) -> Dict[str, Any]:
        """处理完整文档"""
        try:
            # 文档元数据
            doc_metadata = {
                "file_id": file_id,
                "file_name": file_name,
                "file_type": file_type,
                "processed_at": None
            }
            
            # 分割文本
            text_chunks = self.split_text(text, doc_metadata)
            
            if not text_chunks:
                return {
                    "success": False,
                    "message": "文本分割失败",
                    "chunks": [],
                    "vectors": []
                }
            
            # 提取纯文本
            chunk_texts = [chunk["text"] for chunk in text_chunks]
            
            # 生成嵌入向量
            vectors = self.generate_embeddings(chunk_texts)
            
            if len(vectors) != len(chunk_texts):
                logger.warning(f"嵌入向量数量({len(vectors)})与文本块数量({len(chunk_texts)})不匹配")
            
            return {
                "success": True,
                "message": f"成功处理文档，生成 {len(text_chunks)} 个文本块",
                "chunks": text_chunks,
                "vectors": vectors,
                "chunk_texts": chunk_texts
            }
            
        except Exception as e:
            logger.error(f"处理文档失败: {e}")
            return {
                "success": False,
                "message": f"处理文档失败: {str(e)}",
                "chunks": [],
                "vectors": []
            }
    
    def calculate_similarity(self, vector1: List[float], vector2: List[float]) -> float:
        """计算两个向量的余弦相似度"""
        try:
            import numpy as np
            
            # 转换为numpy数组
            v1 = np.array(vector1)
            v2 = np.array(vector2)
            
            # 计算余弦相似度
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            
            if norm_v1 == 0 or norm_v2 == 0:
                return 0.0
            
            similarity = dot_product / (norm_v1 * norm_v2)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"计算相似度失败: {e}")
            return 0.0