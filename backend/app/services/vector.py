"""
向量服务模块
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from loguru import logger

from app.tools.vector.milvus_client import MilvusClient
from app.tools.vector.embeddings import EmbeddingProcessor
from app.models.file import File
from app.services.file import FileService


class VectorService:
    """向量服务类"""
    
    def __init__(self, db: Session):
        self.db = db
        self.milvus_client = MilvusClient()
        self.embedding_processor = EmbeddingProcessor()
        self.file_service = FileService(db)
    
    async def process_file_for_vector_search(self, file_id: int) -> bool:
        """处理文件并建立向量索引"""
        try:
            # 获取文件记录
            file_record = self.db.query(File).filter(File.id == file_id).first()
            if not file_record:
                logger.error(f"文件不存在: {file_id}")
                return False
            
            # 获取文件文本内容
            text_content = file_record.ocr_text or file_record.extracted_text
            if not text_content:
                logger.warning(f"文件 {file_id} 没有可用的文本内容")
                return False
            
            # 处理文档生成向量
            result = self.embedding_processor.process_document(
                text=text_content,
                file_id=file_id,
                file_name=file_record.original_name,
                file_type=file_record.file_type.value
            )
            
            if not result["success"]:
                logger.error(f"文档处理失败: {result['message']}")
                return False
            
            # 准备元数据
            metadata_list = []
            for chunk in result["chunks"]:
                metadata_list.append({
                    **chunk["metadata"],
                    "file_name": file_record.original_name,
                    "file_type": file_record.file_type.value,
                    "file_size": file_record.file_size
                })
            
            # 插入向量数据到Milvus
            success = self.milvus_client.insert_vectors(
                file_id=file_id,
                text_chunks=result["chunk_texts"],
                vectors=result["vectors"],
                metadata_list=metadata_list
            )
            
            if success:
                # 更新文件状态
                self.file_service.update_file_processing_status(
                    file_id=file_id,
                    vector_indexed=True
                )
                logger.info(f"文件 {file_id} 向量索引建立成功")
                return True
            else:
                logger.error(f"文件 {file_id} 向量数据插入失败")
                return False
                
        except Exception as e:
            logger.error(f"处理文件向量索引失败: {e}")
            return False
    
    def search_documents(
        self,
        query: str,
        top_k: int = 10,
        file_ids: Optional[List[int]] = None,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """搜索相关文档"""
        try:
            # 生成查询向量
            query_vector = self.embedding_processor.generate_query_embedding(query)
            if not query_vector:
                logger.error("生成查询向量失败")
                return []
            
            # 构建过滤条件
            filter_expr = None
            if file_ids:
                file_ids_str = ",".join(map(str, file_ids))
                filter_expr = f"file_id in [{file_ids_str}]"
            
            # 搜索相似向量
            search_results = self.milvus_client.search_similar(
                query_vector=query_vector,
                top_k=top_k,
                filter_expr=filter_expr
            )
            
            # 过滤低相似度结果
            filtered_results = [
                result for result in search_results
                if result["score"] >= similarity_threshold
            ]
            
            # 获取文件信息并enriching结果
            enriched_results = []
            for result in filtered_results:
                file_record = self.db.query(File).filter(
                    File.id == result["file_id"]
                ).first()
                
                if file_record:
                    enriched_result = {
                        **result,
                        "file_name": file_record.original_name,
                        "file_type": file_record.file_type.value,
                        "created_at": file_record.created_at.isoformat()
                    }
                    enriched_results.append(enriched_result)
            
            logger.info(f"搜索完成，返回 {len(enriched_results)} 个结果")
            return enriched_results
            
        except Exception as e:
            logger.error(f"文档搜索失败: {e}")
            return []
    
    def get_document_chunks(self, file_id: int) -> List[Dict[str, Any]]:
        """获取文档的所有文本块"""
        try:
            filter_expr = f"file_id == {file_id}"
            
            # 使用一个dummy查询向量来获取所有chunks
            # 这里我们需要一个有效的向量，所以使用零向量
            dummy_vector = [0.0] * 1536
            
            results = self.milvus_client.search_similar(
                query_vector=dummy_vector,
                top_k=10000,  # 大数量以获取所有chunks
                filter_expr=filter_expr
            )
            
            # 按chunk_id排序
            results.sort(key=lambda x: x["chunk_id"])
            
            return results
            
        except Exception as e:
            logger.error(f"获取文档块失败: {e}")
            return []
    
    def delete_file_vectors(self, file_id: int) -> bool:
        """删除文件的向量数据"""
        try:
            success = self.milvus_client.delete_by_file_id(file_id)
            
            if success:
                # 更新文件状态
                self.file_service.update_file_processing_status(
                    file_id=file_id,
                    vector_indexed=False
                )
                logger.info(f"文件 {file_id} 向量数据删除成功")
            
            return success
            
        except Exception as e:
            logger.error(f"删除文件向量数据失败: {e}")
            return False
    
    def get_similar_documents(
        self,
        file_id: int,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """获取与指定文件相似的文档"""
        try:
            # 获取文件的第一个文本块作为查询
            chunks = self.get_document_chunks(file_id)
            if not chunks:
                logger.warning(f"文件 {file_id} 没有找到文本块")
                return []
            
            # 使用第一个chunk的向量作为查询向量
            query_vector = chunks[0].get("vector")
            if not query_vector:
                logger.warning(f"文件 {file_id} 的文本块没有向量数据")
                return []
            
            # 搜索相似文档，排除自身
            filter_expr = f"file_id != {file_id}"
            
            results = self.milvus_client.search_similar(
                query_vector=query_vector,
                top_k=top_k,
                filter_expr=filter_expr
            )
            
            # 按文件ID分组，只保留每个文件的最高分chunk
            file_results = {}
            for result in results:
                file_id_key = result["file_id"]
                if file_id_key not in file_results or result["score"] > file_results[file_id_key]["score"]:
                    file_results[file_id_key] = result
            
            # 转换为列表并按分数排序
            similar_docs = list(file_results.values())
            similar_docs.sort(key=lambda x: x["score"], reverse=True)
            
            return similar_docs[:top_k]
            
        except Exception as e:
            logger.error(f"获取相似文档失败: {e}")
            return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取向量集合统计信息"""
        return self.milvus_client.get_collection_stats()
    
    def close(self):
        """关闭连接"""
        self.milvus_client.close()