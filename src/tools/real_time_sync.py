"""
Real-time Data Sync Module
实时数据同步模块
"""
import json
import logging
import time
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
import threading

logger = logging.getLogger(__name__)

class RealTimeSyncManager:
    """实时同步管理器"""
    
    def __init__(self, sync_interval: float = 1.0):
        self.sync_interval = sync_interval
        self.shared_dir = Path("data/shared")
        self.shared_dir.mkdir(parents=True, exist_ok=True)
        self.running = False
        self.sync_thread = None
        
    def start_sync_service(self):
        """启动同步服务"""
        if not self.running:
            self.running = True
            self.sync_thread = threading.Thread(target=self._sync_worker, daemon=True)
            self.sync_thread.start()
            logger.info("实时同步服务已启动")
    
    def stop_sync_service(self):
        """停止同步服务"""
        self.running = False
        if self.sync_thread:
            self.sync_thread.join(timeout=2.0)
        logger.info("实时同步服务已停止")
    
    def _sync_worker(self):
        """同步工作线程"""
        while self.running:
            try:
                self._perform_sync_cycle()
                time.sleep(self.sync_interval)
            except Exception as e:
                logger.error(f"同步周期执行失败: {str(e)}")
                time.sleep(self.sync_interval)
    
    def _perform_sync_cycle(self):
        """执行同步周期"""
        # 这里可以添加具体的同步逻辑
        pass
    
    def save_shared_data(self, data: Any, filename: str) -> bool:
        """保存共享数据"""
        try:
            filepath = self.shared_dir / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            # 更新时间戳
            self._update_timestamp()
            logger.debug(f"数据已保存: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"保存共享数据失败 {filename}: {str(e)}")
            return False
    
    def load_shared_data(self, filename: str) -> Optional[Any]:
        """加载共享数据"""
        try:
            filepath = self.shared_dir / filename
            if not filepath.exists():
                return None
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.debug(f"数据已加载: {filename}")
            return data
            
        except Exception as e:
            logger.error(f"加载共享数据失败 {filename}: {str(e)}")
            return None
    
    def _update_timestamp(self):
        """更新时间戳"""
        try:
            timestamp_file = self.shared_dir / "last_update.txt"
            with open(timestamp_file, 'w') as f:
                f.write(datetime.now().isoformat())
        except Exception as e:
            logger.error(f"更新时间戳失败: {str(e)}")
    
    def get_last_update_time(self) -> Optional[datetime]:
        """获取最后更新时间"""
        try:
            timestamp_file = self.shared_dir / "last_update.txt"
            if timestamp_file.exists():
                with open(timestamp_file, 'r') as f:
                    timestamp_str = f.read().strip()
                    return datetime.fromisoformat(timestamp_str)
            return None
        except Exception as e:
            logger.error(f"获取更新时间失败: {str(e)}")
            return None

# 导入Redis存储模块
try:
    from src.memory.job_position_redis import get_published_job_positions
    REDIS_AVAILABLE = True
except ImportError:
    from src.memory.job_position_store import get_published_job_positions
    REDIS_AVAILABLE = False

class FrontendDataProvider:
    """前端数据提供者"""
    
    def __init__(self):
        self.sync_manager = RealTimeSyncManager()
        self.cache = {}
        self.cache_timestamps = {}
    
    def get_available_positions(self) -> List[Dict[str, Any]]:
        """获取可选职位列表"""
        # 优先使用Redis获取最新数据
        if REDIS_AVAILABLE:
            try:
                from src.memory.job_position_redis import get_published_job_positions
                positions = get_published_job_positions()
                
                # 转换为前端需要的格式
                result = []
                for position in positions:
                    # 处理JobPosition对象到字典的转换
                    position_dict = {
                        'id': getattr(position, 'id', ''),
                        'title': getattr(position, 'title', '未命名职位'),
                        'department': getattr(position, 'department', ''),
                        'location': getattr(position, 'location', ''),
                        'employment_type': getattr(position, 'employment_type', '全职'),
                        'experience_required': getattr(position, 'experience_required', ''),
                        'education_required': getattr(position, 'education_required', ''),
                        'salary_range': getattr(position, 'salary_range', ''),
                        'jd_content': getattr(position, 'jd_content', ''),
                        'requirements': getattr(position, 'requirements', ''),
                        'benefits': getattr(position, 'benefits', ''),
                        'skills_required': getattr(position, 'skills_required', ''),
                        'status': getattr(position, 'status', 'draft'),
                        'created_at': getattr(position, 'created_at', datetime.now()),
                        'updated_at': getattr(position, 'updated_at', datetime.now()),
                        'published_at': getattr(position, 'published_at', None)
                    }
                    result.append(position_dict)
                
                return result
            except Exception as e:
                logger.error(f"Redis获取职位失败，回退到文件系统: {str(e)}")
        
        # 回退到原来的文件系统方式
        cache_key = "available_positions"
        cached_data = self._get_cached_data(cache_key)
        if cached_data is not None:
            return cached_data
        
        # 从共享存储加载
        positions_data = self.sync_manager.load_shared_data("available_positions.json")
        if positions_data is None:
            positions_data = []
        
        # 缓存数据
        self._set_cached_data(cache_key, positions_data)
        return positions_data
    
    def get_position_details(self, position_id: str) -> Optional[Dict[str, Any]]:
        """获取职位详细信息"""
        cache_key = f"position_{position_id}"
        cached_data = self._get_cached_data(cache_key)
        if cached_data is not None:
            return cached_data
        
        # 优先从Redis获取数据
        if REDIS_AVAILABLE:
            try:
                from src.memory.job_position_redis import JobPositionRedisStore
                store = JobPositionRedisStore()
                position = store.get_position_by_id(position_id)
                
                if position:
                    # 转换为字典格式
                    position_dict = {
                        'id': position.id,
                        'title': position.title,
                        'department': getattr(position, 'department', ''),
                        'location': getattr(position, 'location', ''),
                        'employment_type': getattr(position, 'employment_type', '全职'),
                        'experience_required': getattr(position, 'experience_required', ''),
                        'education_required': getattr(position, 'education_required', ''),
                        'salary_range': getattr(position, 'salary_range', ''),
                        'jd_content': getattr(position, 'jd_content', ''),
                        'requirements': position.requirements,
                        'benefits': position.benefits,
                        'skills_required': getattr(position, 'skills_required', ''),
                        'status': position.status,
                        'created_at': position.created_at,
                        'updated_at': position.updated_at,
                        'published_at': getattr(position, 'published_at', None)
                    }
                    
                    self._set_cached_data(cache_key, position_dict)
                    return position_dict
                    
            except Exception as e:
                logger.error(f"Redis获取职位详情失败: {str(e)}")
        
        # 回退到原来的共享存储方式
        position_data = self.sync_manager.load_shared_data(f"position_{position_id}.json")
        if position_data:
            self._set_cached_data(cache_key, position_data)
        
        return position_data
    
    def get_job_requirements(self) -> Dict[str, Any]:
        """获取招聘要求"""
        cache_key = "job_requirements"
        cached_data = self._get_cached_data(cache_key)
        if cached_data is not None:
            return cached_data
        
        # 从共享存储加载
        requirements = self.sync_manager.load_shared_data("job_requirements.json")
        if requirements is None:
            requirements = self._get_default_requirements()
        
        self._set_cached_data(cache_key, requirements)
        return requirements
    
    def get_benefits_package(self) -> Dict[str, Any]:
        """获取福利待遇"""
        cache_key = "benefits_package"
        cached_data = self._get_cached_data(cache_key)
        if cached_data is not None:
            return cached_data
        
        # 从共享存储加载
        benefits = self.sync_manager.load_shared_data("benefits_package.json")
        if benefits is None:
            benefits = self._get_default_benefits()
        
        self._set_cached_data(cache_key, benefits)
        return benefits
    
    def _get_cached_data(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        if key in self.cache:
            # 检查缓存是否过期（5秒）
            last_update = self.sync_manager.get_last_update_time()
            if last_update and key in self.cache_timestamps:
                cache_time = self.cache_timestamps[key]
                if (last_update - cache_time).total_seconds() < 5:
                    return self.cache[key]
        return None
    
    def _set_cached_data(self, key: str, data: Any):
        """设置缓存数据"""
        self.cache[key] = data
        self.cache_timestamps[key] = datetime.now()
    
    def _get_default_requirements(self) -> Dict[str, Any]:
        """获取默认招聘要求"""
        return {
            "position": "软件工程师",
            "responsibilities": [
                "参与产品需求分析和技术方案设计",
                "负责后端系统开发和维护",
                "编写高质量、可维护的代码",
                "参与代码审查和技术分享"
            ],
            "requirements": [
                "计算机相关专业本科及以上学历",
                "3年以上后端开发经验",
                "精通Python/Java/Go等至少一种编程语言",
                "熟悉主流框架如Django/Spring Boot/gin"
            ],
            "skills": ["Python", "Java", "数据库", "Linux"],
            "experience": "3-5年",
            "education": "本科及以上"
        }
    
    def _get_default_benefits(self) -> Dict[str, Any]:
        """获取默认福利待遇"""
        return {
            "salary_range": "15K-25K/月",
            "bonus": "年终奖2-4个月",
            "insurance": ["五险一金", "补充医疗保险"],
            "vacation": "带薪年假15天",
            "training": "技术培训和职业发展",
            "other": ["弹性工作制", "免费午餐", "年度体检"]
        }

# 全局实例
_sync_manager: Optional[RealTimeSyncManager] = None
_frontend_provider: Optional[FrontendDataProvider] = None

def get_sync_manager() -> RealTimeSyncManager:
    """获取同步管理器实例"""
    global _sync_manager
    if _sync_manager is None:
        _sync_manager = RealTimeSyncManager()
    return _sync_manager

def get_frontend_provider() -> FrontendDataProvider:
    """获取前端数据提供者实例"""
    global _frontend_provider
    if _frontend_provider is None:
        _frontend_provider = FrontendDataProvider()
    return _frontend_provider

# 便捷函数
def start_real_time_sync():
    """启动实时同步"""
    sync_manager = get_sync_manager()
    sync_manager.start_sync_service()

def stop_real_time_sync():
    """停止实时同步"""
    sync_manager = get_sync_manager()
    sync_manager.stop_sync_service()

def get_latest_positions() -> List[Dict[str, Any]]:
    """获取最新职位列表"""
    provider = get_frontend_provider()
    return provider.get_available_positions()

def get_position_info(position_id: str) -> Optional[Dict[str, Any]]:
    """获取职位信息"""
    provider = get_frontend_provider()
    return provider.get_position_details(position_id)