"""
Milvus向量数据库客户端
"""
import json
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger
from config.settings import settings

try:
    from pymilvus import (
        connections, Collection, CollectionSchema, FieldSchema, DataType,
        utility, MilvusException
    )
    MILVUS_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Milvus相关依赖未安装: {e}")
    MILVUS_AVAILABLE = False


class MilvusClient:
    """Milvus向量数据库客户端"""
    
    def __init__(self):
        self.connection_alias = "default"
        self.collection_name = "audit_documents"
        self.collection = None
        self.is_connected = False
        
        if MILVUS_AVAILABLE:
            self._connect()
            self._setup_collection()
    
    def _connect(self):
        """连接到Milvus数据库"""
        try:
            connections.connect(
                alias=self.connection_alias,
                host=settings.milvus_host,
                port=settings.milvus_port,
                user=settings.milvus_user or "",
                password=settings.milvus_password or ""
            )
            self.is_connected = True
            logger.info(f"成功连接到Milvus: {settings.milvus_host}:{settings.milvus_port}")
            
        except Exception as e:
            logger.error(f"连接Milvus失败: {e}")
            self.is_connected = False
    
    def _setup_collection(self):
        """设置集合"""
        if not self.is_connected:
            return
        
        try:
            # 检查集合是否存在
            if utility.has_collection(self.collection_name):
                self.collection = Collection(self.collection_name)
                logger.info(f"使用现有集合: {self.collection_name}")
            else:
                # 创建新集合
                self._create_collection()
                
        except Exception as e:
            logger.error(f"设置集合失败: {e}")
    
    def _create_collection(self):
        """创建新集合"""
        try:
            # 定义集合schema
            fields = [
                FieldSchema(
                    name="id",
                    dtype=DataType.INT64,
                    is_primary=True,
                    auto_id=True
                ),
                FieldSchema(
                    name="file_id",
                    dtype=DataType.INT64,
                    description="文件ID"
                ),
                FieldSchema(
                    name="chunk_id",
                    dtype=DataType.INT64,
                    description="文本块ID"
                ),
                FieldSchema(
                    name="text",
                    dtype=DataType.VARCHAR,
                    max_length=65535,
                    description="文本内容"
                ),
                FieldSchema(
                    name="vector",
                    dtype=DataType.FLOAT_VECTOR,
                    dim=1536,  # OpenAI embedding维度
                    description="文本向量"
                ),
                FieldSchema(
                    name="metadata",
                    dtype=DataType.VARCHAR,
                    max_length=65535,
                    description="元数据JSON"
                )
            ]
            
            schema = CollectionSchema(
                fields=fields,
                description="审计文档向量集合"
            )
            
            # 创建集合
            self.collection = Collection(
                name=self.collection_name,
                schema=schema
            )
            
            # 创建索引
            index_params = {
                "metric_type": "COSINE",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 1024}
            }
            
            self.collection.create_index(
                field_name="vector",
                index_params=index_params
            )
            
            logger.info(f"成功创建集合: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"创建集合失败: {e}")
            raise
    
    def insert_vectors(
        self,
        file_id: int,
        text_chunks: List[str],
        vectors: List[List[float]],
        metadata_list: List[Dict[str, Any]]
    ) -> bool:
        """插入向量数据"""
        if not self.is_connected or not self.collection:
            logger.error("Milvus未连接或集合未初始化")
            return False
        
        try:
            # 准备数据
            data = []
            for i, (text, vector, metadata) in enumerate(zip(text_chunks, vectors, metadata_list)):
                data.append({
                    "file_id": file_id,
                    "chunk_id": i,
                    "text": text[:65535],  # 确保不超过长度限制
                    "vector": vector,
                    "metadata": json.dumps(metadata, ensure_ascii=False)[:65535]
                })
            
            # 插入数据
            insert_result = self.collection.insert(data)
            
            # 刷新集合以确保数据持久化
            self.collection.flush()
            
            logger.info(f"成功插入 {len(data)} 条向量记录，文件ID: {file_id}")
            return True
            
        except Exception as e:
            logger.error(f"插入向量数据失败: {e}")
            return False
    
    def search_similar(
        self,
        query_vector: List[float],
        top_k: int = 10,
        filter_expr: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """搜索相似向量"""
        if not self.is_connected or not self.collection:
            logger.error("Milvus未连接或集合未初始化")
            return []
        
        try:
            # 加载集合到内存
            self.collection.load()
            
            # 设置搜索参数
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 10}
            }
            
            # 执行搜索
            search_result = self.collection.search(
                data=[query_vector],
                anns_field="vector",
                param=search_params,
                limit=top_k,
                expr=filter_expr,
                output_fields=["file_id", "chunk_id", "text", "metadata"]
            )
            
            # 处理结果
            results = []
            for hits in search_result:
                for hit in hits:
                    result = {
                        "id": hit.id,
                        "file_id": hit.entity.get("file_id"),
                        "chunk_id": hit.entity.get("chunk_id"),
                        "text": hit.entity.get("text"),
                        "metadata": json.loads(hit.entity.get("metadata", "{}")),
                        "distance": hit.distance,
                        "score": 1 - hit.distance  # 转换为相似度分数
                    }
                    results.append(result)
            
            logger.info(f"搜索到 {len(results)} 条相似记录")
            return results
            
        except Exception as e:
            logger.error(f"向量搜索失败: {e}")
            return []
    
    def delete_by_file_id(self, file_id: int) -> bool:
        """根据文件ID删除向量"""
        if not self.is_connected or not self.collection:
            logger.error("Milvus未连接或集合未初始化")
            return False
        
        try:
            # 删除指定文件的所有向量
            delete_expr = f"file_id == {file_id}"
            self.collection.delete(delete_expr)
            
            # 刷新集合
            self.collection.flush()
            
            logger.info(f"成功删除文件 {file_id} 的向量数据")
            return True
            
        except Exception as e:
            logger.error(f"删除向量数据失败: {e}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        if not self.is_connected or not self.collection:
            return {"error": "Milvus未连接或集合未初始化"}
        
        try:
            stats = self.collection.get_stats()
            return {
                "collection_name": self.collection_name,
                "total_entities": stats.get("row_count", 0),
                "index_status": "indexed" if self.collection.has_index() else "not_indexed"
            }
            
        except Exception as e:
            logger.error(f"获取集合统计信息失败: {e}")
            return {"error": str(e)}
    
    def close(self):
        """关闭连接"""
        try:
            if self.is_connected:
                connections.disconnect(self.connection_alias)
                self.is_connected = False
                logger.info("Milvus连接已关闭")
        except Exception as e:
            logger.error(f"关闭Milvus连接失败: {e}")