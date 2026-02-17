"""
职位管理存储模块
Job Position Storage Module
"""
import os
import sqlite3
import json
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class JobPosition:
    """职位数据结构"""
    id: Optional[int]
    title: str
    requirements: str
    benefits: str
    status: str  # draft, published, archived
    created_at: datetime
    updated_at: datetime
    published_at: Optional[datetime] = None


class JobPositionStore:
    """职位存储管理类"""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        初始化职位存储
        
        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path or os.getenv(
            "JOB_POSITION_DB_PATH", 
            "./data/job_positions.db"
        )
        
        # 确保数据目录存在
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # 初始化数据库
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建职位表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS job_positions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    requirements TEXT NOT NULL,
                    benefits TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'draft',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    published_at TIMESTAMP NULL
                )
            ''')
            
            # 创建索引
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_job_status 
                ON job_positions(status)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_job_title 
                ON job_positions(title)
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info(f"职位存储数据库初始化完成: {self.db_path}")
            
        except Exception as e:
            logger.error(f"数据库初始化失败: {str(e)}")
            raise
    
    def create_position(self, title: str, requirements: str, benefits: str, 
                       department: str = "", location: str = "", 
                       employment_type: str = "全职", experience_required: str = "",
                       education_required: str = "", salary_range: str = "",
                       jd_content: str = "", skills_required: str = "",
                       created_by: str = "admin") -> str:
        """
        创建新职位
        
        Args:
            title: 职位标题
            requirements: 招聘要求
            benefits: 福利待遇
            department: 所属部门
            location: 工作地点
            employment_type: 工作类型
            experience_required: 经验要求
            education_required: 学历要求
            salary_range: 薪资范围
            jd_content: 职位详情
            skills_required: 技能要求
            created_by: 创建者
            
        Returns:
            str: 职位ID
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 生成唯一的职位ID
            import uuid
            position_id = str(uuid.uuid4())
            
            # 使用当前时间作为默认值
            now = datetime.now()
            
            cursor.execute('''
                INSERT INTO job_positions 
                (id, title, department, location, employment_type, 
                 experience_required, education_required, salary_range,
                 jd_content, requirements, benefits, skills_required,
                 created_by, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (position_id, title, department, location, employment_type,
                  experience_required, education_required, salary_range,
                  jd_content, requirements, benefits, skills_required,
                  created_by, 'draft', now, now))
            
            conn.commit()
            conn.close()
            
            logger.info(f"创建职位: ID={position_id}, 标题={title}")
            return position_id
            
        except Exception as e:
            logger.error(f"创建职位失败: {str(e)}")
            raise
    
    def update_position(self, position_id: int, **kwargs) -> bool:
        """
        更新职位信息
        
        Args:
            position_id: 职位ID
            **kwargs: 要更新的字段
            
        Returns:
            bool: 是否更新成功
        """
        try:
            if not kwargs:
                return False
                
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 构建更新语句
            set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
            values = list(kwargs.values())
            values.append(position_id)
            
            cursor.execute(f'''
                UPDATE job_positions 
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', values)
            
            affected_rows = cursor.rowcount
            conn.commit()
            conn.close()
            
            if affected_rows > 0:
                logger.info(f"更新职位: ID={position_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"更新职位失败: {str(e)}")
            return False
    
    def publish_position(self, position_id: int) -> bool:
        """
        发布职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            bool: 是否发布成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 使用更安全的更新方式，只更新存在的字段
            cursor.execute('''
                UPDATE job_positions 
                SET status = ?, published_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', ('published', position_id))
            
            affected_rows = cursor.rowcount
            conn.commit()
            conn.close()
            
            if affected_rows > 0:
                logger.info(f"职位已发布: ID={position_id}")
                return True
            else:
                logger.warning(f"未找到职位: ID={position_id}")
                return False
                
        except Exception as e:
            logger.error(f"发布职位失败: {str(e)}")
            import traceback
            logger.error(f"详细错误: {traceback.format_exc()}")
            return False
    
    def archive_position(self, position_id: int) -> bool:
        """
        归档职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            bool: 是否归档成功
        """
        return self.update_position(position_id, status='archived')
    
    def delete_position(self, position_id: int) -> bool:
        """
        删除职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM job_positions WHERE id = ?', (position_id,))
            
            affected_rows = cursor.rowcount
            conn.commit()
            conn.close()
            
            if affected_rows > 0:
                logger.info(f"删除职位: ID={position_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"删除职位失败: {str(e)}")
            return False
    
    def get_position(self, position_id: int) -> Optional[JobPosition]:
        """
        获取单个职位
        
        Args:
            position_id: 职位ID
            
        Returns:
            Optional[JobPosition]: 职位对象
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM job_positions WHERE id = ?', (position_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return JobPosition(
                    id=row[0],
                    title=row[1],
                    requirements=row[2],
                    benefits=row[3],
                    status=row[4],
                    created_at=datetime.fromisoformat(row[5]),
                    updated_at=datetime.fromisoformat(row[6]),
                    published_at=datetime.fromisoformat(row[7]) if row[7] else None
                )
            return None
            
        except Exception as e:
            logger.error(f"获取职位失败: {str(e)}")
            return None
    
    def get_positions(self, status: Optional[str] = None) -> List[JobPosition]:
        """
        获取职位列表
        
        Args:
            status: 状态过滤
            
        Returns:
            List[JobPosition]: 职位列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if status:
                cursor.execute('SELECT * FROM job_positions WHERE status = ? ORDER BY created_at DESC', (status,))
            else:
                cursor.execute('SELECT * FROM job_positions ORDER BY created_at DESC')
            
            rows = cursor.fetchall()
            conn.close()
            
            positions = []
            for row in rows:
                # 安全处理datetime字段
                def safe_datetime_parse(dt_value):
                    if dt_value is None or dt_value == '':
                        return datetime.now()
                    try:
                        if isinstance(dt_value, str):
                            return datetime.fromisoformat(dt_value)
                        elif isinstance(dt_value, datetime):
                            return dt_value
                        else:
                            return datetime.now()
                    except (ValueError, TypeError):
                        return datetime.now()
                
                position = JobPosition(
                    id=row[0],
                    title=row[1],
                    requirements=row[2],
                    benefits=row[3],
                    status=row[4] if len(row) > 4 else 'draft',
                    created_at=safe_datetime_parse(row[5] if len(row) > 5 else None),
                    updated_at=safe_datetime_parse(row[6] if len(row) > 6 else None),
                    published_at=safe_datetime_parse(row[7] if len(row) > 7 and row[7] else None)
                )
                positions.append(position)
            
            return positions
            
        except Exception as e:
            logger.error(f"获取职位列表失败: {str(e)}")
            import traceback
            logger.error(f"详细错误: {traceback.format_exc()}")
            return []
    
    def get_published_positions(self) -> List[JobPosition]:
        """
        获取已发布的职位
        
        Returns:
            List[JobPosition]: 已发布职位列表
        """
        return self.get_positions(status='published')
    
    def export_to_json(self, file_path: str) -> bool:
        """
        导出职位数据到JSON文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否导出成功
        """
        try:
            positions = self.get_published_positions()
            
            # 转换为字典格式
            data = {
                "positions": [
                    {
                        "title": pos.title,
                        "requirements": pos.requirements,
                        "benefits": pos.benefits,
                        "published_at": pos.published_at.isoformat() if pos.published_at else None
                    }
                    for pos in positions
                ],
                "last_update": datetime.now().isoformat(),
                "total_count": len(positions)
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"导出职位数据到: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出职位数据失败: {str(e)}")
            return False


# 全局职位存储实例
_job_position_store: Optional[JobPositionStore] = None


def get_job_position_store() -> JobPositionStore:
    """获取全局职位存储实例"""
    global _job_position_store
    if _job_position_store is None:
        _job_position_store = JobPositionStore()
    return _job_position_store


# 便捷函数
def create_job_position(title: str, requirements: str, benefits: str,
                       department: str = "", location: str = "", 
                       employment_type: str = "全职", experience_required: str = "",
                       education_required: str = "", salary_range: str = "",
                       jd_content: str = "", skills_required: str = "",
                       created_by: str = "admin") -> str:
    """便捷函数：创建职位"""
    store = get_job_position_store()
    return store.create_position(title, requirements, benefits,
                               department, location, employment_type,
                               experience_required, education_required,
                               salary_range, jd_content, skills_required,
                               created_by)


def get_published_job_positions() -> List[JobPosition]:
    """便捷函数：获取已发布职位"""
    store = get_job_position_store()
    return store.get_published_positions()


def export_job_positions_to_json(file_path: str) -> bool:
    """便捷函数：导出职位到JSON"""
    store = get_job_position_store()
    return store.export_to_json(file_path)