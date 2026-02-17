"""面试安排系统 - 数据库和认证模块"""
import sqlite3
import hashlib
import datetime
from typing import Dict, List, Optional, Tuple
from datetime import timedelta
import bcrypt

class InterviewSchedulerDB:
    def __init__(self, db_path: str = "./data/interview_scheduler.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(20) DEFAULT 'candidate',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_login DATETIME,
                is_active BOOLEAN DEFAULT TRUE
            )
        ''')
        
        # 面试表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER NOT NULL,
                hr_id INTEGER NOT NULL,
                position_id VARCHAR(100) NOT NULL,
                scheduled_time DATETIME NOT NULL,
                duration INTEGER DEFAULT 60,
                interview_type VARCHAR(50) DEFAULT 'technical',
                meeting_link VARCHAR(500),
                location VARCHAR(200),
                status VARCHAR(20) DEFAULT 'scheduled',
                notes TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_id) REFERENCES users(id),
                FOREIGN KEY (hr_id) REFERENCES users(id)
            )
        ''')
        
        # 申请面试关联表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS applications_interviews (
                application_id VARCHAR(100) NOT NULL,
                interview_id INTEGER NOT NULL,
                PRIMARY KEY (application_id, interview_id),
                FOREIGN KEY (interview_id) REFERENCES interviews(id)
            )
        ''')
        
        # 创建索引提高查询性能
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_interviews_candidate ON interviews(candidate_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_interviews_scheduled_time ON interviews(scheduled_time)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_interviews_status ON interviews(status)')
        
        conn.commit()
        conn.close()
        
        # 创建默认HR账户（如果不存在）
        self.create_default_hr_accounts()
    
    def create_default_hr_accounts(self):
        """创建默认HR账户"""
        default_hrs = [
            {"username": "hr_admin", "email": "hr@admin.com", "password": "hr123"},
            {"username": "hr_manager", "email": "hr@manager.com", "password": "manager123"}
        ]
        
        for hr in default_hrs:
            if not self.get_user_by_username(hr["username"]):
                self.create_user(
                    username=hr["username"],
                    email=hr["email"],
                    password=hr["password"],
                    role="hr"
                )
    
    def hash_password(self, password: str) -> str:
        """密码加密"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """验证密码"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    def create_user(self, username: str, email: str, password: str, role: str = "candidate") -> bool:
        """创建用户"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            password_hash = self.hash_password(password)
            
            cursor.execute('''
                INSERT INTO users (username, email, password_hash, role)
                VALUES (?, ?, ?, ?)
            ''', (username, email, password_hash, role))
            
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False  # 用户名或邮箱已存在
        except Exception:
            return False
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """用户认证"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, email, password_hash, role, is_active
                FROM users WHERE username = ? AND is_active = 1
            ''', (username,))
            
            user = cursor.fetchone()
            conn.close()
            
            if user and self.verify_password(password, user[3]):
                # 更新最后登录时间
                self.update_last_login(user[0])
                
                return {
                    'id': user[0],
                    'username': user[1],
                    'email': user[2],
                    'role': user[4]
                }
            return None
        except Exception:
            return None
    
    def update_last_login(self, user_id: int):
        """更新最后登录时间"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
            ''', (user_id,))
            
            conn.commit()
            conn.close()
        except Exception:
            pass
    
    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """根据用户名获取用户"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, email, role, created_at, last_login
                FROM users WHERE username = ?
            ''', (username,))
            
            user = cursor.fetchone()
            conn.close()
            
            if user:
                return {
                    'id': user[0],
                    'username': user[1],
                    'email': user[2],
                    'role': user[3],
                    'created_at': user[4],
                    'last_login': user[5]
                }
            return None
        except Exception:
            return None
    
    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """根据邮箱获取用户"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, username, email, role, created_at, last_login
                FROM users WHERE email = ?
            ''', (email,))
            
            user = cursor.fetchone()
            conn.close()
            
            if user:
                return {
                    'id': user[0],
                    'username': user[1],
                    'email': user[2],
                    'role': user[3],
                    'created_at': user[4],
                    'last_login': user[5]
                }
            return None
        except Exception:
            return None
    
    def get_available_time_slots(self, days_ahead: int = 30) -> List[datetime.datetime]:
        """获取未来可选的时间槽"""
        now = datetime.datetime.now()
        start_date = now.date() + timedelta(days=1)  # 从明天开始
        end_date = start_date + timedelta(days=days_ahead)
        
        available_slots = []
        current_date = start_date
        
        while current_date <= end_date:
            # 工作时间：上午9点到下午6点，每小时一个时段
            for hour in range(9, 18):
                slot_time = datetime.datetime.combine(current_date, datetime.time(hour, 0))
                if slot_time > now:  # 确保不选择过去的时间
                    available_slots.append(slot_time)
            current_date += timedelta(days=1)
        
        return available_slots
    
    def schedule_interview(self, candidate_id: int, hr_id: int, position_id: str,
                          scheduled_time: datetime.datetime, duration: int = 60,
                          interview_type: str = "technical", meeting_link: str = None,
                          location: str = None, notes: str = None) -> Optional[int]:
        """安排面试"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO interviews 
                (candidate_id, hr_id, position_id, scheduled_time, duration, 
                 interview_type, meeting_link, location, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (candidate_id, hr_id, position_id, scheduled_time, duration,
                  interview_type, meeting_link, location, notes))
            
            interview_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return interview_id
        except Exception:
            return None
    
    def get_candidate_interviews(self, candidate_id: int) -> List[Dict]:
        """获取候选人的面试安排"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT i.id, i.position_id, i.scheduled_time, i.duration,
                       i.interview_type, i.meeting_link, i.location, i.status,
                       i.notes, i.created_at,
                       u.username as hr_name, u.email as hr_email
                FROM interviews i
                JOIN users u ON i.hr_id = u.id
                WHERE i.candidate_id = ?
                ORDER BY i.scheduled_time
            ''', (candidate_id,))
            
            interviews = cursor.fetchall()
            conn.close()
            
            return [{
                'id': row[0],
                'position_id': row[1],
                'scheduled_time': row[2],
                'duration': row[3],
                'interview_type': row[4],
                'meeting_link': row[5],
                'location': row[6],
                'status': row[7],
                'notes': row[8],
                'created_at': row[9],
                'hr_name': row[10],
                'hr_email': row[11]
            } for row in interviews]
        except Exception:
            return []
    
    def get_upcoming_interviews(self, hr_id: int = None) -> List[Dict]:
        """获取即将到来的面试"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if hr_id:
                cursor.execute('''
                    SELECT i.id, i.scheduled_time, i.duration, i.status,
                           u.username as candidate_name, u.email as candidate_email,
                           i.position_id
                    FROM interviews i
                    JOIN users u ON i.candidate_id = u.id
                    WHERE i.hr_id = ? AND i.scheduled_time > datetime('now')
                    ORDER BY i.scheduled_time
                ''', (hr_id,))
            else:
                cursor.execute('''
                    SELECT i.id, i.scheduled_time, i.duration, i.status,
                           u.username as candidate_name, u.email as candidate_email,
                           hr.username as hr_name,
                           i.position_id
                    FROM interviews i
                    JOIN users u ON i.candidate_id = u.id
                    JOIN users hr ON i.hr_id = hr.id
                    WHERE i.scheduled_time > datetime('now')
                    ORDER BY i.scheduled_time
                ''')
            
            interviews = cursor.fetchall()
            conn.close()
            
            return [{
                'id': row[0],
                'scheduled_time': row[1],
                'duration': row[2],
                'status': row[3],
                'candidate_name': row[4],
                'candidate_email': row[5],
                'hr_name': row[6] if len(row) > 6 else None,
                'position_id': row[7] if len(row) > 6 else row[6]
            } for row in interviews]
        except Exception:
            return []

# 全局数据库实例
scheduler_db = InterviewSchedulerDB()

def get_scheduler_db():
    """获取数据库实例"""
    return scheduler_db