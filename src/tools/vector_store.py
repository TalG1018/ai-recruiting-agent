"""
Vector Store Module
向量数据库集成模块，使用Weaviate进行向量存储和检索
"""
import os
import logging
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
from uuid import uuid4
import numpy as np
from dotenv import load_dotenv
import weaviate
from weaviate.classes.config import Configure, Property, DataType
from weaviate.classes.query import Filter, MetadataQuery
from weaviate.collections.classes.data import DataObject

from .llm_client import get_llm_client

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)


@dataclass
class VectorRecord:
    """向量记录数据结构"""
    id: str
    content: str
    vector: List[float]
    metadata: Dict[str, Any]
    score: Optional[float] = None


class VectorStore:
    """向量数据库存储类"""
    
    def __init__(
        self,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        collection_name: str = "Resumes"
    ):
        """
        初始化向量存储
        
        Args:
            url: Weaviate服务器URL
            api_key: Weaviate API密钥
            collection_name: 集合名称
        """
        self.url = url or os.getenv("WEAVIATE_URL", "http://localhost:8080")
        self.api_key = api_key or os.getenv("WEAVIATE_API_KEY")
        self.collection_name = collection_name
        self.llm_client = get_llm_client()
        
        # 初始化Weaviate客户端
        auth_config = weaviate.auth.AuthApiKey(api_key=self.api_key) if self.api_key else None
        
        self.client = weaviate.connect_to_local(
            host=self.url.replace("http://", "").replace("https://", "").split(":")[0],
            port=int(self.url.split(":")[-1]) if ":" in self.url else 8080,
            auth_credentials=auth_config
        ) if "localhost" in self.url else weaviate.connect_to_wcs(
            cluster_url=self.url,
            auth_credentials=auth_config
        )
        
        # 确保集合存在
        self._ensure_collection_exists()
    
    def _ensure_collection_exists(self):
        """确保集合存在，如果不存在则创建"""
        if not self.client.collections.exists(self.collection_name):
            self.client.collections.create(
                name=self.collection_name,
                properties=[
                    Property(name="content", data_type=DataType.TEXT),
                    Property(name="file_name", data_type=DataType.TEXT),
                    Property(name="candidate_name", data_type=DataType.TEXT),
                    Property(name="skills", data_type=DataType.TEXT_ARRAY),
                    Property(name="experience_years", data_type=DataType.NUMBER),
                    Property(name="created_at", data_type=DataType.DATE),
                ],
                vectorizer_config=Configure.Vectorizer.none(),  # 使用自定义向量
            )
            logger.info(f"创建集合: {self.collection_name}")
        else:
            logger.info(f"集合已存在: {self.collection_name}")
    
    def add_resume(
        self,
        content: str,
        file_name: str,
        metadata: Optional[Dict[str, Any]] = None,
        candidate_name: Optional[str] = None,
        skills: Optional[List[str]] = None,
        experience_years: Optional[int] = None
    ) -> str:
        """
        添加简历到向量数据库
        
        Args:
            content: 简历内容
            file_name: 文件名
            metadata: 元数据
            candidate_name: 候选人姓名
            skills: 技能列表
            experience_years: 工作经验年数
            
        Returns:
            str: 记录ID
        """
        try:
            # 生成向量嵌入
            vector = self.llm_client.get_embedding(content)
            
            # 准备属性数据
            properties = {
                "content": content,
                "file_name": file_name,
                "candidate_name": candidate_name or "Unknown",
                "skills": skills or [],
                "experience_years": experience_years or 0,
                "created_at": weaviate.date.today()
            }
            
            # 添加额外的元数据
            if metadata:
                properties.update(metadata)
            
            # 插入数据
            collection = self.client.collections.get(self.collection_name)
            record_id = str(uuid4())
            
            collection.data.insert(
                uuid=record_id,
                properties=properties,
                vector=vector
            )
            
            logger.info(f"成功添加简历记录: {record_id}")
            return record_id
            
        except Exception as e:
            logger.error(f"添加简历失败: {str(e)}")
            raise
    
    def search_similar_resumes(
        self,
        query_text: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        min_score: float = 0.0
    ) -> List[VectorRecord]:
        """
        搜索相似的简历
        
        Args:
            query_text: 查询文本
            top_k: 返回结果数量
            filters: 过滤条件
            min_score: 最小相似度分数
            
        Returns:
            List[VectorRecord]: 相似简历列表
        """
        try:
            # 生成查询向量
            query_vector = self.llm_client.get_embedding(query_text)
            
            # 构建过滤条件
            where_filter = None
            if filters:
                where_conditions = []
                for key, value in filters.items():
                    if isinstance(value, (list, tuple)):
                        where_conditions.append(Filter.by_property(key).contains_any(value))
                    else:
                        where_conditions.append(Filter.by_property(key).equal(value))
                
                if len(where_conditions) == 1:
                    where_filter = where_conditions[0]
                else:
                    # TODO: 支持复合过滤条件
                    where_filter = where_conditions[0]
            
            # 执行向量搜索
            collection = self.client.collections.get(self.collection_name)
            response = collection.query.near_vector(
                near_vector=query_vector,
                limit=top_k,
                filters=where_filter,
                return_metadata=MetadataQuery(distance=True, certainty=True),
                return_properties=["content", "file_name", "candidate_name", "skills", "experience_years"]
            )
            
            # 处理结果
            results = []
            for obj in response.objects:
                # 计算相似度分数（基于距离）
                distance = obj.metadata.distance or 1.0
                similarity_score = max(0, 1 - distance)  # 转换为相似度分数
                
                if similarity_score >= min_score:
                    record = VectorRecord(
                        id=str(obj.uuid),
                        content=obj.properties.get("content", ""),
                        vector=[],  # 向量通常不返回
                        metadata={
                            "file_name": obj.properties.get("file_name", ""),
                            "candidate_name": obj.properties.get("candidate_name", ""),
                            "skills": obj.properties.get("skills", []),
                            "experience_years": obj.properties.get("experience_years", 0),
                        },
                        score=similarity_score
                    )
                    results.append(record)
            
            # 按分数排序
            results.sort(key=lambda x: x.score or 0, reverse=True)
            
            logger.info(f"找到 {len(results)} 个相似简历")
            return results
            
        except Exception as e:
            logger.error(f"搜索相似简历失败: {str(e)}")
            raise
    
    def batch_add_resumes(self, resumes_data: List[Dict[str, Any]]) -> List[str]:
        """
        批量添加简历
        
        Args:
            resumes_data: 简历数据列表，每个元素包含content和其他字段
            
        Returns:
            List[str]: 记录ID列表
        """
        record_ids = []
        
        for resume_data in resumes_data:
            try:
                record_id = self.add_resume(**resume_data)
                record_ids.append(record_id)
            except Exception as e:
                logger.warning(f"批量添加中跳过简历: {str(e)}")
                continue
        
        logger.info(f"批量添加完成，成功 {len(record_ids)} 个简历")
        return record_ids
    
    def delete_resume(self, record_id: str) -> bool:
        """
        删除简历记录
        
        Args:
            record_id: 记录ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            collection = self.client.collections.get(self.collection_name)
            collection.data.delete_by_id(record_id)
            logger.info(f"成功删除简历记录: {record_id}")
            return True
        except Exception as e:
            logger.error(f"删除简历记录失败: {str(e)}")
            return False
    
    def update_resume(
        self,
        record_id: str,
        content: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        更新简历记录
        
        Args:
            record_id: 记录ID
            content: 新的内容（如果提供，会重新生成向量）
            metadata: 新的元数据
            
        Returns:
            bool: 是否更新成功
        """
        try:
            collection = self.client.collections.get(self.collection_name)
            
            # 获取现有记录
            existing_obj = collection.query.fetch_object_by_id(record_id)
            if not existing_obj:
                logger.warning(f"记录不存在: {record_id}")
                return False
            
            # 准备更新数据
            update_data = {}
            vector = None
            
            if content:
                update_data["content"] = content
                # 重新生成向量
                vector = self.llm_client.get_embedding(content)
            
            if metadata:
                update_data.update(metadata)
            
            # 执行更新
            collection.data.update(
                uuid=record_id,
                properties=update_data,
                vector=vector
            )
            
            logger.info(f"成功更新简历记录: {record_id}")
            return True
            
        except Exception as e:
            logger.error(f"更新简历记录失败: {str(e)}")
            return False
    
    def get_resume_by_id(self, record_id: str) -> Optional[VectorRecord]:
        """
        根据ID获取简历记录
        
        Args:
            record_id: 记录ID
            
        Returns:
            Optional[VectorRecord]: 简历记录或None
        """
        try:
            collection = self.client.collections.get(self.collection_name)
            obj = collection.query.fetch_object_by_id(record_id)
            
            if obj:
                return VectorRecord(
                    id=str(obj.uuid),
                    content=obj.properties.get("content", ""),
                    vector=[],
                    metadata={
                        "file_name": obj.properties.get("file_name", ""),
                        "candidate_name": obj.properties.get("candidate_name", ""),
                        "skills": obj.properties.get("skills", []),
                        "experience_years": obj.properties.get("experience_years", 0),
                    }
                )
            return None
            
        except Exception as e:
            logger.error(f"获取简历记录失败: {str(e)}")
            return None
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        获取集合统计信息
        
        Returns:
            Dict: 统计信息
        """
        try:
            collection = self.client.collections.get(self.collection_name)
            aggregate_result = collection.aggregate.over_all()
            
            return {
                "collection_name": self.collection_name,
                "total_objects": aggregate_result.total_count,
                "properties": [prop.name for prop in collection.config.get().properties]
            }
        except Exception as e:
            logger.error(f"获取集合统计失败: {str(e)}")
            return {"error": str(e)}
    
    def close(self):
        """关闭连接"""
        if self.client:
            self.client.close()
            logger.info("向量数据库连接已关闭")


# 全局向量存储实例
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """获取全局向量存储实例"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store


# 便捷函数
def add_resume_to_store(
    content: str,
    file_name: str,
    candidate_name: Optional[str] = None,
    skills: Optional[List[str]] = None
) -> str:
    """便捷函数：添加简历到存储"""
    store = get_vector_store()
    return store.add_resume(content, file_name, candidate_name=candidate_name, skills=skills)


def search_similar(query_text: str, top_k: int = 10) -> List[VectorRecord]:
    """便捷函数：搜索相似简历"""
    store = get_vector_store()
    return store.search_similar_resumes(query_text, top_k)