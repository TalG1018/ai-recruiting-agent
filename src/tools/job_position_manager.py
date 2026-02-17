"""
Job Position Management Module
职位管理模块
"""
import json
import sqlite3
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class JobPosition:
    """职位信息数据结构"""
    id: Optional[str] = None
    title: str = ""
    department: str = ""
    location: str = ""
    employment_type: str = "全职"  # 全职/兼职/实习
    experience_required: str = ""
    education_required: str = ""
    salary_range: str = ""
    jd_content: str = ""
    requirements: List[str] = None
    benefits: List[str] = None
    skills_required: List[str] = None
    created_by: str = ""
    created_at: datetime = None
    updated_at: datetime = None
    published_at: Optional[datetime] = None
    status: str = "draft"  # draft, published, archived
    is_active: bool = True
    
    def __post_init__(self):
        if self.requirements is None:
            self.requirements = []
        if self.benefits is None:
            self.benefits = []
        if self.skills_required is None:
            self.skills_required = []
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()

class JobPositionManager:
    """职位管理器"""
    
    def __init__(self, db_path: str = "data/job_positions.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """初始化数据库"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建职位表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS job_positions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    department TEXT,
                    location TEXT,
                    employment_type TEXT DEFAULT '全职',
                    experience_required TEXT,
                    education_required TEXT,
                    salary_range TEXT,
                    jd_content TEXT,
                    requirements TEXT,  -- JSON格式存储
                    benefits TEXT,      -- JSON格式存储
                    skills_required TEXT, -- JSON格式存储
                    created_by TEXT,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            ''')
            
            # 创建索引
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_job_active 
                ON job_positions(is_active)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_job_department 
                ON job_positions(department)
            ''')
            
            conn.commit()
            conn.close()
            logger.info("职位数据库初始化完成")
            
        except Exception as e:
            logger.error(f"数据库初始化失败: {str(e)}")
            raise
    
    def add_position(self, position: JobPosition) -> str:
        """添加新职位"""
        try:
            if position.id is None:
                position.id = f"job_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO job_positions 
                (id, title, department, location, employment_type,
                 experience_required, education_required, salary_range,
                 jd_content, requirements, benefits, skills_required,
                 created_by, created_at, updated_at, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                position.id,
                position.title,
                position.department,
                position.location,
                position.employment_type,
                position.experience_required,
                position.education_required,
                position.salary_range,
                position.jd_content,
                json.dumps(position.requirements, ensure_ascii=False),
                json.dumps(position.benefits, ensure_ascii=False),
                json.dumps(position.skills_required, ensure_ascii=False),
                position.created_by,
                position.created_at,
                position.updated_at,
                position.is_active
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"职位添加成功: {position.title}")
            return position.id
            
        except Exception as e:
            logger.error(f"添加职位失败: {str(e)}")
            raise
    
    def update_position(self, position: JobPosition) -> bool:
        """更新职位信息"""
        try:
            position.updated_at = datetime.now()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE job_positions SET
                    title = ?, department = ?, location = ?,
                    employment_type = ?, experience_required = ?,
                    education_required = ?, salary_range = ?,
                    jd_content = ?, requirements = ?, benefits = ?,
                    skills_required = ?, updated_at = ?
                WHERE id = ?
            ''', (
                position.title,
                position.department,
                position.location,
                position.employment_type,
                position.experience_required,
                position.education_required,
                position.salary_range,
                position.jd_content,
                json.dumps(position.requirements, ensure_ascii=False),
                json.dumps(position.benefits, ensure_ascii=False),
                json.dumps(position.skills_required, ensure_ascii=False),
                position.updated_at,
                position.id
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"职位更新成功: {position.title}")
            return True
            
        except Exception as e:
            logger.error(f"更新职位失败: {str(e)}")
            return False
    
    def get_all_positions(self, include_inactive: bool = False) -> List[JobPosition]:
        """获取所有职位"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if include_inactive:
                cursor.execute('SELECT * FROM job_positions ORDER BY created_at DESC')
            else:
                cursor.execute('SELECT * FROM job_positions WHERE is_active = 1 ORDER BY created_at DESC')
            
            rows = cursor.fetchall()
            conn.close()
            
            positions = []
            for row in rows:
                position = JobPosition(
                    id=row[0],
                    title=row[1],
                    department=row[2],
                    location=row[3],
                    employment_type=row[4],
                    experience_required=row[5],
                    education_required=row[6],
                    salary_range=row[7],
                    jd_content=row[8],
                    requirements=json.loads(row[9]) if row[9] else [],
                    benefits=json.loads(row[10]) if row[10] else [],
                    skills_required=json.loads(row[11]) if row[11] else [],
                    created_by=row[12],
                    created_at=datetime.fromisoformat(row[13]) if row[13] else None,
                    updated_at=datetime.fromisoformat(row[14]) if row[14] else None,
                    is_active=bool(row[15])
                )
                positions.append(position)
            
            return positions
            
        except Exception as e:
            logger.error(f"获取职位列表失败: {str(e)}")
            return []
    
    def get_position_by_id(self, position_id: str) -> Optional[JobPosition]:
        """根据ID获取职位"""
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
                    department=row[2],
                    location=row[3],
                    employment_type=row[4],
                    experience_required=row[5],
                    education_required=row[6],
                    salary_range=row[7],
                    jd_content=row[8],
                    requirements=json.loads(row[9]) if row[9] else [],
                    benefits=json.loads(row[10]) if row[10] else [],
                    skills_required=json.loads(row[11]) if row[11] else [],
                    created_by=row[12],
                    created_at=datetime.fromisoformat(row[13]) if row[13] else None,
                    updated_at=datetime.fromisoformat(row[14]) if row[14] else None,
                    is_active=bool(row[15])
                )
            
            return None
            
        except Exception as e:
            logger.error(f"获取职位失败: {str(e)}")
            return None
    
    def delete_position(self, position_id: str) -> bool:
        """删除职位（软删除）"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('UPDATE job_positions SET is_active = 0 WHERE id = ?', (position_id,))
            
            conn.commit()
            conn.close()
            
            logger.info(f"职位已删除: {position_id}")
            return True
            
        except Exception as e:
            logger.error(f"删除职位失败: {str(e)}")
            return False
    
    def get_positions_by_department(self, department: str) -> List[JobPosition]:
        """根据部门获取职位"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM job_positions 
                WHERE department = ? AND is_active = 1 
                ORDER BY created_at DESC
            ''', (department,))
            
            rows = cursor.fetchall()
            conn.close()
            
            positions = []
            for row in rows:
                position = JobPosition(
                    id=row[0],
                    title=row[1],
                    department=row[2],
                    location=row[3],
                    employment_type=row[4],
                    experience_required=row[5],
                    education_required=row[6],
                    salary_range=row[7],
                    jd_content=row[8],
                    requirements=json.loads(row[9]) if row[9] else [],
                    benefits=json.loads(row[10]) if row[10] else [],
                    skills_required=json.loads(row[11]) if row[11] else [],
                    created_by=row[12],
                    created_at=datetime.fromisoformat(row[13]) if row[13] else None,
                    updated_at=datetime.fromisoformat(row[14]) if row[14] else None,
                    is_active=bool(row[15])
                )
                positions.append(position)
            
            return positions
            
        except Exception as e:
            logger.error(f"按部门获取职位失败: {str(e)}")
            return []

# 全局职位管理实例
_job_position_manager: Optional[JobPositionManager] = None

def get_job_position_manager() -> JobPositionManager:
    """获取全局职位管理实例"""
    global _job_position_manager
    if _job_position_manager is None:
        _job_position_manager = JobPositionManager()
    return _job_position_manager

# 便捷函数
def add_new_position(position_data: Dict[str, Any], created_by: str = "admin") -> str:
    """添加新职位的便捷函数"""
    manager = get_job_position_manager()
    
    position = JobPosition(
        title=position_data.get("title", ""),
        department=position_data.get("department", ""),
        location=position_data.get("location", ""),
        employment_type=position_data.get("employment_type", "全职"),
        experience_required=position_data.get("experience_required", ""),
        education_required=position_data.get("education_required", ""),
        salary_range=position_data.get("salary_range", ""),
        jd_content=position_data.get("jd_content", ""),
        requirements=position_data.get("requirements", []),
        benefits=position_data.get("benefits", []),
        skills_required=position_data.get("skills_required", []),
        created_by=created_by
    )
    
    return manager.add_position(position)

def get_all_active_positions() -> List[JobPosition]:
    """获取所有活跃职位"""
    manager = get_job_position_manager()
    return manager.get_all_positions(include_inactive=False)

def get_position_details(position_id: str) -> Optional[JobPosition]:
    """获取职位详情"""
    manager = get_job_position_manager()
    return manager.get_position_by_id(position_id)
