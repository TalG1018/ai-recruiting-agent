"""
Redis客户端连接管理模块
提供Redis连接池和基本操作封装
"""
import redis
import json
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class RedisClient:
    """Redis客户端管理类"""
    
    def __init__(self, host='localhost', port=6379, db=0, password=None):
        """
        初始化Redis客户端
        
        Args:
            host: Redis服务器地址
            port: Redis服务器端口
            db: 数据库编号
            password: 密码（如有）
        """
        try:
            self.client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            # 测试连接
            self.client.ping()
            logger.info(f"Redis客户端连接成功: {host}:{port}/{db}")
        except Exception as e:
            logger.error(f"Redis客户端连接失败: {str(e)}")
            raise
    
    def ping(self) -> bool:
        """测试Redis连接"""
        try:
            return self.client.ping()
        except Exception as e:
            logger.error(f"Redis连接测试失败: {str(e)}")
            return False
    
    def get(self, key: str) -> Optional[str]:
        """获取字符串值"""
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"Redis GET操作失败: {key}, {str(e)}")
            return None
    
    def set(self, key: str, value: str, ex: int = None) -> bool:
        """设置字符串值"""
        try:
            return self.client.set(key, value, ex=ex)
        except Exception as e:
            logger.error(f"Redis SET操作失败: {key}, {str(e)}")
            return False
    
    def hgetall(self, key: str) -> Optional[Dict[str, str]]:
        """获取哈希表所有字段"""
        try:
            return self.client.hgetall(key)
        except Exception as e:
            logger.error(f"Redis HGETALL操作失败: {key}, {str(e)}")
            return None
    
    def hmset(self, key: str, mapping: Dict[str, Any]) -> bool:
        """设置哈希表多个字段"""
        try:
            # 转换所有值为字符串
            str_mapping = {k: str(v) if v is not None else '' for k, v in mapping.items()}
            return self.client.hmset(key, str_mapping)
        except Exception as e:
            logger.error(f"Redis HMSET操作失败: {key}, {str(e)}")
            return False
    
    def hget(self, key: str, field: str) -> Optional[str]:
        """获取哈希表指定字段"""
        try:
            return self.client.hget(key, field)
        except Exception as e:
            logger.error(f"Redis HGET操作失败: {key}.{field}, {str(e)}")
            return None
    
    def sadd(self, key: str, *values) -> int:
        """向集合添加成员"""
        try:
            return self.client.sadd(key, *values)
        except Exception as e:
            logger.error(f"Redis SADD操作失败: {key}, {str(e)}")
            return 0
    
    def smembers(self, key: str) -> set:
        """获取集合所有成员"""
        try:
            return self.client.smembers(key)
        except Exception as e:
            logger.error(f"Redis SMEMBERS操作失败: {key}, {str(e)}")
            return set()
    
    def srem(self, key: str, *values) -> int:
        """从集合移除成员"""
        try:
            return self.client.srem(key, *values)
        except Exception as e:
            logger.error(f"Redis SREM操作失败: {key}, {str(e)}")
            return 0
    
    def smove(self, src: str, dst: str, member: str) -> bool:
        """移动集合成员"""
        try:
            return self.client.smove(src, dst, member)
        except Exception as e:
            logger.error(f"Redis SMOVE操作失败: {src}->{dst}, {member}, {str(e)}")
            return False
    
    def delete(self, *keys) -> int:
        """删除键"""
        try:
            return self.client.delete(*keys)
        except Exception as e:
            logger.error(f"Redis DELETE操作失败: {keys}, {str(e)}")
            return 0
    
    def exists(self, *keys) -> int:
        """检查键是否存在"""
        try:
            return self.client.exists(*keys)
        except Exception as e:
            logger.error(f"Redis EXISTS操作失败: {keys}, {str(e)}")
            return 0
    
    def expire(self, key: str, seconds: int) -> bool:
        """设置键过期时间"""
        try:
            return self.client.expire(key, seconds)
        except Exception as e:
            logger.error(f"Redis EXPIRE操作失败: {key}, {str(e)}")
            return False
    
    def keys(self, pattern: str = "*") -> List[str]:
        """查找匹配模式的键"""
        try:
            return self.client.keys(pattern)
        except Exception as e:
            logger.error(f"Redis KEYS操作失败: {pattern}, {str(e)}")
            return []
    
    def flushdb(self) -> bool:
        """清空当前数据库"""
        try:
            return self.client.flushdb()
        except Exception as e:
            logger.error(f"Redis FLUSHDB操作失败: {str(e)}")
            return False
    
    def info(self) -> Dict[str, Any]:
        """获取Redis服务器信息"""
        try:
            return self.client.info()
        except Exception as e:
            logger.error(f"Redis INFO操作失败: {str(e)}")
            return {}
    
    def close(self):
        """关闭连接"""
        try:
            self.client.close()
            logger.info("Redis客户端连接已关闭")
        except Exception as e:
            logger.error(f"Redis客户端关闭失败: {str(e)}")

# 全局Redis客户端实例
_redis_client = None

def get_redis_client() -> RedisClient:
    """获取全局Redis客户端实例"""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client

def init_redis_client(host='localhost', port=6379, db=0, password=None):
    """初始化全局Redis客户端"""
    global _redis_client
    _redis_client = RedisClient(host, port, db, password)
    return _redis_client