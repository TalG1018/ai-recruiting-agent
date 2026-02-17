"""
Feedback Store Module
长期记忆和反馈存储系统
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
class FeedbackRecord:
    """反馈记录数据结构"""
    id: Optional[int]
    session_id: str
    candidate_id: str
    action_type: str
    feedback_type: str  # positive, negative, neutral
    rating: Optional[float]  # 1-5分
    comments: Optional[str]
    context: Dict[str, Any]
    created_at: datetime
    reviewer: Optional[str] = None


@dataclass
class LearningPattern:
    """学习模式数据结构"""
    id: Optional[int]
    pattern_type: str
    description: str
    frequency: int
    success_rate: float
    last_seen: datetime
    metadata: Dict[str, Any]


class FeedbackStore:
    """反馈存储和学习系统"""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        初始化反馈存储
        
        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path or os.getenv(
            "FEEDBACK_STORE_PATH", 
            "./data/feedback.db"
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
            
            # 创建反馈记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS feedback_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    candidate_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    feedback_type TEXT NOT NULL,
                    rating REAL,
                    comments TEXT,
                    context TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reviewer TEXT
                )
            ''')
            
            # 创建学习模式表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS learning_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    frequency INTEGER DEFAULT 1,
                    success_rate REAL DEFAULT 0.0,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    metadata TEXT,
                    UNIQUE(pattern_type, description)
                )
            ''')
            
            # 创建索引
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_feedback_session 
                ON feedback_records(session_id)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_feedback_candidate 
                ON feedback_records(candidate_id)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_feedback_type 
                ON feedback_records(feedback_type)
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info(f"反馈存储数据库初始化完成: {self.db_path}")
            
        except Exception as e:
            logger.error(f"数据库初始化失败: {str(e)}")
            raise
    
    def add_feedback_record(self, record: FeedbackRecord) -> int:
        """
        添加反馈记录
        
        Args:
            record: 反馈记录对象
            
        Returns:
            int: 记录ID
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 序列化上下文和元数据
            context_json = json.dumps(record.context, ensure_ascii=False)
            
            cursor.execute('''
                INSERT INTO feedback_records 
                (session_id, candidate_id, action_type, feedback_type, 
                 rating, comments, context, reviewer)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                record.session_id,
                record.candidate_id,
                record.action_type,
                record.feedback_type,
                record.rating,
                record.comments,
                context_json,
                record.reviewer
            ))
            
            record_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"添加反馈记录: ID={record_id}, 类型={record.feedback_type}")
            return record_id
            
        except Exception as e:
            logger.error(f"添加反馈记录失败: {str(e)}")
            raise
    
    def get_feedback_records(
        self,
        session_id: Optional[str] = None,
        candidate_id: Optional[str] = None,
        feedback_type: Optional[str] = None,
        limit: int = 100
    ) -> List[FeedbackRecord]:
        """
        获取反馈记录
        
        Args:
            session_id: 会话ID
            candidate_id: 候选人ID
            feedback_type: 反馈类型
            limit: 限制数量
            
        Returns:
            List[FeedbackRecord]: 反馈记录列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 构建查询条件
            query = "SELECT * FROM feedback_records WHERE 1=1"
            params = []
            
            if session_id:
                query += " AND session_id = ?"
                params.append(session_id)
            
            if candidate_id:
                query += " AND candidate_id = ?"
                params.append(candidate_id)
            
            if feedback_type:
                query += " AND feedback_type = ?"
                params.append(feedback_type)
            
            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            records = []
            for row in rows:
                # 反序列化上下文
                context = json.loads(row[7]) if row[7] else {}
                
                record = FeedbackRecord(
                    id=row[0],
                    session_id=row[1],
                    candidate_id=row[2],
                    action_type=row[3],
                    feedback_type=row[4],
                    rating=row[5],
                    comments=row[6],
                    context=context,
                    created_at=datetime.fromisoformat(row[8]),
                    reviewer=row[9]
                )
                records.append(record)
            
            conn.close()
            return records
            
        except Exception as e:
            logger.error(f"获取反馈记录失败: {str(e)}")
            return []
    
    def get_feedback_statistics(self) -> Dict[str, Any]:
        """
        获取反馈统计信息
        
        Returns:
            Dict: 统计信息
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 总记录数
            cursor.execute("SELECT COUNT(*) FROM feedback_records")
            total_records = cursor.fetchone()[0]
            
            # 按类型统计
            cursor.execute('''
                SELECT feedback_type, COUNT(*) 
                FROM feedback_records 
                GROUP BY feedback_type
            ''')
            type_counts = dict(cursor.fetchall())
            
            # 平均评分
            cursor.execute('''
                SELECT AVG(rating) 
                FROM feedback_records 
                WHERE rating IS NOT NULL
            ''')
            avg_rating = cursor.fetchone()[0]
            
            # 最近反馈
            cursor.execute('''
                SELECT created_at 
                FROM feedback_records 
                ORDER BY created_at DESC 
                LIMIT 1
            ''')
            last_feedback = cursor.fetchone()
            last_feedback_time = datetime.fromisoformat(last_feedback[0]) if last_feedback else None
            
            conn.close()
            
            return {
                "total_records": total_records,
                "type_distribution": type_counts,
                "average_rating": avg_rating,
                "last_feedback_time": last_feedback_time,
                "db_path": self.db_path
            }
            
        except Exception as e:
            logger.error(f"获取反馈统计失败: {str(e)}")
            return {"error": str(e)}
    
    def add_learning_pattern(self, pattern: LearningPattern) -> int:
        """
        添加学习模式
        
        Args:
            pattern: 学习模式对象
            
        Returns:
            int: 模式ID
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            metadata_json = json.dumps(pattern.metadata, ensure_ascii=False)
            
            # 使用UPSERT避免重复
            cursor.execute('''
                INSERT INTO learning_patterns 
                (pattern_type, description, frequency, success_rate, metadata)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(pattern_type, description) 
                DO UPDATE SET 
                    frequency = frequency + 1,
                    success_rate = ((success_rate * (frequency - 1)) + ?) / frequency,
                    last_seen = CURRENT_TIMESTAMP,
                    metadata = ?
            ''', (
                pattern.pattern_type,
                pattern.description,
                pattern.frequency,
                pattern.success_rate,
                metadata_json,
                pattern.success_rate,
                metadata_json
            ))
            
            pattern_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"添加学习模式: {pattern.pattern_type} - {pattern.description}")
            return pattern_id
            
        except Exception as e:
            logger.error(f"添加学习模式失败: {str(e)}")
            raise
    
    def get_learning_patterns(
        self,
        pattern_type: Optional[str] = None,
        min_frequency: int = 1
    ) -> List[LearningPattern]:
        """
        获取学习模式
        
        Args:
            pattern_type: 模式类型
            min_frequency: 最小频率
            
        Returns:
            List[LearningPattern]: 学习模式列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = "SELECT * FROM learning_patterns WHERE frequency >= ?"
            params = [min_frequency]
            
            if pattern_type:
                query += " AND pattern_type = ?"
                params.append(pattern_type)
            
            query += " ORDER BY frequency DESC, success_rate DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            patterns = []
            for row in rows:
                metadata = json.loads(row[6]) if row[6] else {}
                
                pattern = LearningPattern(
                    id=row[0],
                    pattern_type=row[1],
                    description=row[2],
                    frequency=row[3],
                    success_rate=row[4],
                    last_seen=datetime.fromisoformat(row[5]),
                    metadata=metadata
                )
                patterns.append(pattern)
            
            conn.close()
            return patterns
            
        except Exception as e:
            logger.error(f"获取学习模式失败: {str(e)}")
            return []
    
    def update_pattern_success_rate(
        self,
        pattern_type: str,
        description: str,
        success: bool
    ):
        """
        更新模式成功率
        
        Args:
            pattern_type: 模式类型
            description: 描述
            success: 是否成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取当前统计数据
            cursor.execute('''
                SELECT frequency, success_rate 
                FROM learning_patterns 
                WHERE pattern_type = ? AND description = ?
            ''', (pattern_type, description))
            
            result = cursor.fetchone()
            if result:
                current_freq, current_rate = result
                new_freq = current_freq + 1
                new_rate = ((current_rate * current_freq) + (1 if success else 0)) / new_freq
                
                cursor.execute('''
                    UPDATE learning_patterns 
                    SET frequency = ?, success_rate = ?, last_seen = CURRENT_TIMESTAMP
                    WHERE pattern_type = ? AND description = ?
                ''', (new_freq, new_rate, pattern_type, description))
                
                conn.commit()
                logger.info(f"更新模式统计: {pattern_type} - {description}, 成功率: {new_rate:.2f}")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"更新模式成功率失败: {str(e)}")
    
    def learn_from_feedback(self, feedback_record: FeedbackRecord):
        """
        从反馈中学习模式
        
        Args:
            feedback_record: 反馈记录
        """
        try:
            # 基于反馈类型和上下文提取学习模式
            patterns = self._extract_patterns_from_feedback(feedback_record)
            
            for pattern in patterns:
                self.add_learning_pattern(pattern)
                
        except Exception as e:
            logger.error(f"从反馈学习失败: {str(e)}")
    
    def _extract_patterns_from_feedback(self, feedback_record: FeedbackRecord) -> List[LearningPattern]:
        """
        从反馈记录中提取学习模式
        
        Args:
            feedback_record: 反馈记录
            
        Returns:
            List[LearningPattern]: 提取的模式列表
        """
        patterns = []
        
        # 基于动作类型的学习模式
        action_pattern = LearningPattern(
            id=None,
            pattern_type="action_effectiveness",
            description=f"{feedback_record.action_type}_{feedback_record.feedback_type}",
            frequency=1,
            success_rate=1.0 if feedback_record.feedback_type == "positive" else 0.0,
            last_seen=feedback_record.created_at,
            metadata={
                "action_type": feedback_record.action_type,
                "feedback_type": feedback_record.feedback_type,
                "rating": feedback_record.rating
            }
        )
        patterns.append(action_pattern)
        
        # 基于评分的学习模式
        if feedback_record.rating is not None:
            rating_pattern = LearningPattern(
                id=None,
                pattern_type="rating_pattern",
                description=f"rating_{feedback_record.rating}",
                frequency=1,
                success_rate=feedback_record.rating / 5.0,  # 转换为0-1范围
                last_seen=feedback_record.created_at,
                metadata={
                    "rating": feedback_record.rating,
                    "action_type": feedback_record.action_type
                }
            )
            patterns.append(rating_pattern)
        
        return patterns
    
    def get_improvement_suggestions(self) -> List[Dict[str, Any]]:
        """
        获取改进建议
        
        Returns:
            List[Dict]: 改进建议列表
        """
        try:
            suggestions = []
            
            # 获取低成功率的模式
            low_success_patterns = self.get_learning_patterns(min_frequency=3)
            low_success_patterns = [
                p for p in low_success_patterns if p.success_rate < 0.5
            ]
            
            for pattern in low_success_patterns:
                suggestions.append({
                    "type": "low_success_rate",
                    "pattern": pattern.description,
                    "success_rate": pattern.success_rate,
                    "frequency": pattern.frequency,
                    "suggestion": f"考虑调整 '{pattern.description}' 的处理策略"
                })
            
            # 获取负面反馈较多的动作
            negative_feedback = self.get_feedback_records(
                feedback_type="negative",
                limit=10
            )
            
            action_counter = {}
            for feedback in negative_feedback:
                action = feedback.action_type
                action_counter[action] = action_counter.get(action, 0) + 1
            
            for action, count in action_counter.items():
                if count >= 3:  # 至少3次负面反馈
                    suggestions.append({
                        "type": "frequent_negative_feedback",
                        "action": action,
                        "count": count,
                        "suggestion": f"动作 '{action}' 收到较多负面反馈，建议审查处理逻辑"
                    })
            
            return suggestions
            
        except Exception as e:
            logger.error(f"获取改进建议失败: {str(e)}")
            return []


# 全局反馈存储实例
_feedback_store: Optional[FeedbackStore] = None


def get_feedback_store() -> FeedbackStore:
    """获取全局反馈存储实例"""
    global _feedback_store
    if _feedback_store is None:
        _feedback_store = FeedbackStore()
    return _feedback_store


# 便捷函数
def add_feedback(
    session_id: str,
    candidate_id: str,
    action_type: str,
    feedback_type: str,
    rating: Optional[float] = None,
    comments: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None
) -> int:
    """便捷函数：添加反馈"""
    store = get_feedback_store()
    record = FeedbackRecord(
        id=None,
        session_id=session_id,
        candidate_id=candidate_id,
        action_type=action_type,
        feedback_type=feedback_type,
        rating=rating,
        comments=comments,
        context=context or {},
        created_at=datetime.now()
    )
    return store.add_feedback_record(record)