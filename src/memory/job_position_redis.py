"""
基于Redis的职位存储系统
利用Redis的高性能和丰富数据结构实现职位管理
"""
import json
import uuid
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from dataclasses import asdict

from src.memory.redis_client import get_redis_client
from src.tools.job_position_manager import JobPosition

logger = logging.getLogger(__name__)

class JobPositionRedisStore:
    """基于Redis的职位存储类"""
    
    def __init__(self):
        self.redis = get_redis_client()
        self.key_prefix = "job_positions"
        self._ensure_indexes()
    
    def _ensure_indexes(self):
        """确保索引集合存在"""
        try:
            # 确保基础索引集合存在
            indexes = ['index', 'published', 'draft', 'archived']
            for index in indexes:
                key = f"{self.key_prefix}:{index}"
                if not self.redis.exists(key):
                    self.redis.sadd(key, "")  # 创建空集合
                    self.redis.srem(key, "")  # 移除占位符
            logger.info("Redis职位索引初始化完成")
        except Exception as e:
            logger.error(f"Redis索引初始化失败: {str(e)}")
    
    def _serialize_position(self, position: JobPosition) -> Dict[str, str]:
        """序列化职位对象为字典"""
        data = asdict(position)
        # 处理特殊字段
        serialized = {}
        for key, value in data.items():
            if value is None:
                serialized[key] = ""
            elif isinstance(value, (datetime, list, dict)):
                serialized[key] = json.dumps(value, default=str, ensure_ascii=False)
            else:
                serialized[key] = str(value)
        return serialized
    
    def _safe_json_dumps(self, obj) -> str:
        """安全的JSON序列化，避免双重序列化"""
        if isinstance(obj, str):
            # 如果已经是字符串，检查是否为有效的JSON
            try:
                json.loads(obj)  # 验证是否为有效JSON
                return obj  # 如果是有效JSON，直接返回
            except:
                # 如果不是有效JSON，进行序列化
                return json.dumps(obj, ensure_ascii=False)
        else:
            # 如果不是字符串，直接序列化
            return json.dumps(obj, ensure_ascii=False)
    
    def _deserialize_position(self, data: Dict[str, str]) -> Optional[JobPosition]:
        """反序列化字典为职位对象"""
        if not data:
            return None
        
        try:
            # 提取所有可用字段
            required_fields = {
                'id': data.get('id'),
                'title': data.get('title', ''),
                'status': data.get('status', 'draft'),
                'department': data.get('department', ''),
                'location': data.get('location', ''),
                'employment_type': data.get('employment_type', '全职'),
                'experience_required': data.get('experience_required', ''),
                'education_required': data.get('education_required', ''),
                'salary_range': data.get('salary_range', ''),
                'jd_content': data.get('jd_content', ''),
                'skills_required': data.get('skills_required', ''),
                'created_by': data.get('created_by', 'admin')
            }
            
            # 处理JSON序列化的字段
            try:
                requirements_raw = data.get('requirements', '')
                if isinstance(requirements_raw, str) and requirements_raw.startswith('[') and requirements_raw.endswith(']'):
                    # 处理单引号问题，替换为双引号
                    json_string = requirements_raw.replace("'", '"')
                    required_fields['requirements'] = json.loads(json_string)
                else:
                    required_fields['requirements'] = requirements_raw
            except:
                required_fields['requirements'] = data.get('requirements', '')
            
            try:
                benefits_raw = data.get('benefits', '')
                print(f"DEBUG: benefits_raw = {repr(benefits_raw)}, type = {type(benefits_raw)}")
                print(f"DEBUG: startswith [ = {benefits_raw.startswith('[') if isinstance(benefits_raw, str) else 'Not string'}")
                print(f"DEBUG: endswith ] = {benefits_raw.endswith(']') if isinstance(benefits_raw, str) else 'Not string'}")
                if isinstance(benefits_raw, str) and benefits_raw.startswith('[') and benefits_raw.endswith(']'):
                    # 处理单引号问题，替换为双引号
                    json_string = benefits_raw.replace("'", '"')
                    parsed_benefits = json.loads(json_string)
                    print(f"DEBUG: json.loads result = {parsed_benefits}, type = {type(parsed_benefits)}")
                    required_fields['benefits'] = parsed_benefits
                else:
                    print(f"DEBUG: Using raw benefits")
                    required_fields['benefits'] = benefits_raw
            except Exception as e:
                print(f"DEBUG: Benefits parsing exception: {e}")
                required_fields['benefits'] = data.get('benefits', '')
            
            try:
                skills_raw = data.get('skills_required', '')
                if isinstance(skills_raw, str) and skills_raw.startswith('[') and skills_raw.endswith(']'):
                    # 处理单引号问题，替换为双引号
                    json_string = skills_raw.replace("'", '"')
                    required_fields['skills_required'] = json.loads(json_string)
                else:
                    required_fields['skills_required'] = skills_raw
            except:
                required_fields['skills_required'] = data.get('skills_required', '')
            
            # 处理时间字段
            try:
                required_fields['created_at'] = datetime.fromisoformat(data.get('created_at')) if data.get('created_at') else datetime.now()
                required_fields['updated_at'] = datetime.fromisoformat(data.get('updated_at')) if data.get('updated_at') else datetime.now()
                published_at_str = data.get('published_at')
                required_fields['published_at'] = datetime.fromisoformat(published_at_str) if published_at_str else None
            except Exception:
                required_fields['created_at'] = datetime.now()
                required_fields['updated_at'] = datetime.now()
                required_fields['published_at'] = None
            
            return JobPosition(**required_fields)
        except Exception as e:
            logger.error(f"职位数据反序列化失败: {str(e)}")
            # 返回最小化的职位对象用于调试
            try:
                return JobPosition(
                    id=data.get('id'),
                    title=data.get('title', '未知职位'),
                    requirements=data.get('requirements', ''),
                    benefits=data.get('benefits', ''),
                    status=data.get('status', 'draft'),
                    created_at=datetime.now(),
                    updated_at=datetime.now(),
                    published_at=None
                )
            except Exception as fallback_error:
                logger.error(f"回退职位创建也失败: {str(fallback_error)}")
                return None
    
    def create_position(self, **kwargs) -> str:
        """
        创建新职位
        
        Args:
            **kwargs: 职位信息参数
            
        Returns:
            str: 职位ID
        """
        try:
            position_id = str(uuid.uuid4())
            now = datetime.now().isoformat()
            
            # 调试信息：显示接收到的参数
            print(f"DEBUG create_position - 接收到的参数:")
            for key, value in kwargs.items():
                print(f"  {key}: {value} (类型: {type(value).__name__})")
            
            # 构建职位数据
            position_data = {
                "id": position_id,
                "title": kwargs.get("title", ""),
                "department": kwargs.get("department", ""),
                "location": kwargs.get("location", ""),
                "employment_type": kwargs.get("employment_type", "全职"),
                "experience_required": kwargs.get("experience_required", ""),
                "education_required": kwargs.get("education_required", ""),
                "salary_range": kwargs.get("salary_range", ""),
                "jd_content": kwargs.get("jd_content", ""),
                "requirements": self._safe_json_dumps(kwargs.get("requirements", [])),
                "benefits": self._safe_json_dumps(kwargs.get("benefits", [])),
                "skills_required": self._safe_json_dumps(kwargs.get("skills_required", [])),
                "created_by": kwargs.get("created_by", "admin"),
                "status": kwargs.get("status", "draft"),
                "created_at": now,
                "updated_at": now
            }
            
            # 调试信息：显示构建的职位数据
            print(f"DEBUG create_position - 构建的职位数据:")
            for key, value in position_data.items():
                print(f"  {key}: {value} (类型: {type(value).__name__})")
            
            # 存储职位数据到Hash
            position_key = f"{self.key_prefix}:{position_id}"
            if not self.redis.hmset(position_key, position_data):
                raise Exception("职位数据存储失败")
            
            # 添加到索引集合
            self.redis.sadd(f"{self.key_prefix}:index", position_id)
            self.redis.sadd(f"{self.key_prefix}:draft", position_id)
            
            logger.info(f"Redis职位创建成功: ID={position_id}, 标题={position_data['title']}")
            return position_id
            
        except Exception as e:
            logger.error(f"Redis职位创建失败: {str(e)}")
            raise
    
    def get_position_by_id(self, position_id: str) -> Optional[JobPosition]:
        """
        根据ID获取职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            Optional[JobPosition]: 职位对象或None
        """
        try:
            position_key = f"{self.key_prefix}:{position_id}"
            data = self.redis.hgetall(position_key)
            
            # 调试信息：显示从Redis获取的原始数据
            print(f"DEBUG: Redis原始数据 for {position_id}:")
            for key, value in data.items():
                print(f"  {key}: {value} (类型: {type(value).__name__})")
            
            if not data:
                return None
            
            deserialized = self._deserialize_position(data)
            
            # 调试信息：显示反序列化后的对象属性
            if deserialized:
                print(f"DEBUG: 反序列化后的对象属性:")
                print(f"  department: {getattr(deserialized, 'department', 'NOT_FOUND')}")
                print(f"  location: {getattr(deserialized, 'location', 'NOT_FOUND')}")
                print(f"  experience_required: {getattr(deserialized, 'experience_required', 'NOT_FOUND')}")
                print(f"  education_required: {getattr(deserialized, 'education_required', 'NOT_FOUND')}")
                print(f"  salary_range: {getattr(deserialized, 'salary_range', 'NOT_FOUND')}")
            
            return deserialized
            
        except Exception as e:
            logger.error(f"Redis获取职位失败: {position_id}, {str(e)}")
            return None
    
    def get_all_positions(self) -> List[JobPosition]:
        """
        获取所有职位
        
        Returns:
            List[JobPosition]: 职位列表
        """
        try:
            position_ids = self.redis.smembers(f"{self.key_prefix}:index")
            positions = []
            
            for pid in position_ids:
                if pid:  # 跳过空字符串
                    position = self.get_position_by_id(pid)
                    if position:
                        positions.append(position)
            
            return positions
            
        except Exception as e:
            logger.error(f"Redis获取所有职位失败: {str(e)}")
            return []
    
    def get_published_positions(self) -> List[JobPosition]:
        """
        获取已发布职位
        
        Returns:
            List[JobPosition]: 已发布职位列表
        """
        try:
            published_ids = self.redis.smembers(f"{self.key_prefix}:published")
            positions = []
            
            for pid in published_ids:
                if pid:  # 跳过空字符串
                    position = self.get_position_by_id(pid)
                    if position and position.status == 'published':
                        positions.append(position)
            
            return positions
            
        except Exception as e:
            logger.error(f"Redis获取已发布职位失败: {str(e)}")
            return []

    def update_position(self, position_id: str, **kwargs) -> bool:
        """
        更新职位信息
        
        Args:
            position_id: 职位ID
            **kwargs: 要更新的字段
            
        Returns:
            bool: 是否更新成功
        """
        try:
            position_key = f"{self.key_prefix}:{position_id}"
            
            # 检查职位是否存在
            if not self.redis.exists(position_key):
                logger.error(f"职位不存在: {position_id}")
                return False
            
            # 准备更新数据
            update_data = {}
            now = datetime.now().isoformat()
            
            # 处理各个字段
            field_mapping = {
                'title': 'title',
                'requirements': 'requirements',
                'benefits': 'benefits',
                'department': 'department',
                'location': 'location',
                'employment_type': 'employment_type',
                'experience_required': 'experience_required',
                'education_required': 'education_required',
                'salary_range': 'salary_range'
            }
            
            for field, redis_field in field_mapping.items():
                if field in kwargs:
                    value = kwargs[field]
                    # 处理None值和空字符串
                    if value is None or (isinstance(value, str) and not value.strip()):
                        # 如果是None或空字符串，设置为空字符串
                        update_data[redis_field] = ""
                    elif isinstance(value, (list, dict)):
                        # 对于列表类型的数据进行JSON序列化
                        update_data[redis_field] = json.dumps(value, ensure_ascii=False)
                    else:
                        update_data[redis_field] = str(value)
            
            # 更新时间戳
            update_data['updated_at'] = now
            
            # 执行更新
            if update_data:
                result = self.redis.hmset(position_key, update_data)
                if not result:
                    logger.error(f"Redis更新职位失败: {position_id}")
                    return False
                
                logger.info(f"职位更新成功: {position_id}")
                return True
            else:
                logger.warning(f"没有要更新的字段: {position_id}")
                return True
                
        except Exception as e:
            logger.error(f"Redis更新职位失败: {position_id}, {str(e)}")
            return False
    
    def publish_position(self, position_id: str) -> bool:
        """
        发布职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            bool: 是否发布成功
        """
        try:
            position_key = f"{self.key_prefix}:{position_id}"
            if not self.redis.exists(position_key):
                return False
            
            now = datetime.now().isoformat()
            
            # 更新职位状态
            success = self.redis.hmset(position_key, {
                "status": "published",
                "published_at": now,
                "updated_at": now
            })
            
            if success:
                # 移动到发布集合
                moved = self.redis.smove(f"{self.key_prefix}:draft", f"{self.key_prefix}:published", position_id)
                if moved:
                    logger.info(f"Redis职位发布成功: ID={position_id}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Redis发布职位失败: {position_id}, {str(e)}")
            return False
    
    def archive_position(self, position_id: str) -> bool:
        """
        归档职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            bool: 是否归档成功
        """
        try:
            position_key = f"{self.key_prefix}:{position_id}"
            if not self.redis.exists(position_key):
                return False
            
            now = datetime.now().isoformat()
            
            # 更新职位状态
            success = self.redis.hmset(position_key, {
                "status": "archived",
                "updated_at": now
            })
            
            if success:
                # 获取当前状态并移动到归档集合
                current_status = self.redis.hget(position_key, "status") or "draft"
                if current_status != "archived":
                    moved = self.redis.smove(f"{self.key_prefix}:{current_status}", f"{self.key_prefix}:archived", position_id)
                    if moved:
                        logger.info(f"Redis职位归档成功: ID={position_id}")
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Redis归档职位失败: {position_id}, {str(e)}")
            return False
    
    def delete_position(self, position_id: str) -> bool:
        """
        删除职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            position_key = f"{self.key_prefix}:{position_id}"
            
            # 获取职位当前状态
            status = self.redis.hget(position_key, "status") or "draft"
            
            # 删除职位数据
            deleted = self.redis.delete(position_key)
            if not deleted:
                return False
            
            # 从所有相关集合中删除
            self.redis.srem(f"{self.key_prefix}:index", position_id)
            self.redis.srem(f"{self.key_prefix}:{status}", position_id)
            
            logger.info(f"Redis职位删除成功: ID={position_id}")
            return True
            
        except Exception as e:
            logger.error(f"Redis删除职位失败: {position_id}, {str(e)}")
            return False
    
    def export_to_json(self, file_path: str) -> bool:
        """
        导出职位数据到JSON文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否导出成功
        """
        try:
            published_positions = self.get_published_positions()
            
            # 转换为可序列化的格式
            export_data = []
            for position in published_positions:
                position_dict = asdict(position)
                # 处理datetime对象
                for key, value in position_dict.items():
                    if isinstance(value, datetime):
                        position_dict[key] = value.isoformat()
                export_data.append(position_dict)
            
            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Redis职位数据导出成功: {file_path}, 数量={len(export_data)}")
            return True
            
        except Exception as e:
            logger.error(f"Redis职位数据导出失败: {file_path}, {str(e)}")
            return False
    
    def get_statistics(self) -> Dict[str, int]:
        """
        获取职位统计信息
        
        Returns:
            Dict[str, int]: 统计信息
        """
        try:
            stats = {
                'total': len(self.redis.smembers(f"{self.key_prefix}:index")),
                'published': len(self.redis.smembers(f"{self.key_prefix}:published")),
                'draft': len(self.redis.smembers(f"{self.key_prefix}:draft")),
                'archived': len(self.redis.smembers(f"{self.key_prefix}:archived"))
            }
            return stats
        except Exception as e:
            logger.error(f"Redis获取统计信息失败: {str(e)}")
            return {'total': 0, 'published': 0, 'draft': 0, 'archived': 0}

# 全局Redis职位存储实例
_redis_job_position_store: Optional[JobPositionRedisStore] = None

def get_redis_job_position_store() -> JobPositionRedisStore:
    """获取Redis职位存储实例"""
    global _redis_job_position_store
    if _redis_job_position_store is None:
        _redis_job_position_store = JobPositionRedisStore()
    return _redis_job_position_store

# 便捷函数
def create_job_position(**kwargs) -> str:
    """便捷函数：创建职位"""
    store = JobPositionRedisStore()
    return store.create_position(**kwargs)

def get_published_job_positions() -> List[JobPosition]:
    """便捷函数：获取已发布职位"""
    store = JobPositionRedisStore()
    return store.get_published_positions()

def export_job_positions_to_json(file_path: str) -> bool:
    """便捷函数：导出职位到JSON"""
    store = JobPositionRedisStore()
    return store.export_to_json(file_path)