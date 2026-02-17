"""
Calendar API Module
日历集成功能模块，使用Google Calendar API
"""
import os
import logging
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from dotenv import load_dotenv
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

# Google Calendar API权限范围
SCOPES = ['https://www.googleapis.com/auth/calendar']


@dataclass
class CalendarEvent:
    """日历事件数据结构"""
    summary: str
    start_time: datetime
    end_time: datetime
    location: Optional[str] = None
    description: Optional[str] = None
    attendees: Optional[List[str]] = None
    event_id: Optional[str] = None


class CalendarAPI:
    """Google Calendar API封装类"""
    
    def __init__(
        self,
        credentials_path: Optional[str] = None,
        token_path: str = "token.pickle"
    ):
        """
        初始化日历API
        
        Args:
            credentials_path: 凭据文件路径
            token_path: Token文件路径
        """
        self.credentials_path = credentials_path or os.getenv(
            "GOOGLE_CALENDAR_CREDENTIALS_PATH",
            "./credentials/google_calendar_credentials.json"
        )
        self.token_path = token_path
        self.service = None
        self.calendar_id = "primary"  # 使用主日历
        
        # 初始化认证
        self._authenticate()
    
    def _authenticate(self):
        """进行Google OAuth认证"""
        creds = None
        
        # 读取已保存的token
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        # 如果没有有效凭据，进行认证流程
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"Google Calendar凭据文件不存在: {self.credentials_path}"
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # 保存凭据供下次使用
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        # 构建服务对象
        try:
            self.service = build('calendar', 'v3', credentials=creds)
            logger.info("Google Calendar API认证成功")
        except Exception as e:
            logger.error(f"Google Calendar API认证失败: {str(e)}")
            raise
    
    def create_event(self, event: CalendarEvent) -> Optional[str]:
        """
        创建日历事件
        
        Args:
            event: 事件对象
            
        Returns:
            Optional[str]: 事件ID或None
        """
        try:
            event_body = {
                'summary': event.summary,
                'location': event.location,
                'description': event.description,
                'start': {
                    'dateTime': event.start_time.isoformat(),
                    'timeZone': 'Asia/Shanghai',
                },
                'end': {
                    'dateTime': event.end_time.isoformat(),
                    'timeZone': 'Asia/Shanghai',
                },
            }
            
            # 添加参与者
            if event.attendees:
                event_body['attendees'] = [{'email': email} for email in event.attendees]
            
            created_event = self.service.events().insert(
                calendarId=self.calendar_id,
                body=event_body
            ).execute()
            
            event_id = created_event.get('id')
            logger.info(f"成功创建日历事件: {event_id}")
            return event_id
            
        except HttpError as error:
            logger.error(f"创建日历事件失败: {error}")
            return None
        except Exception as e:
            logger.error(f"创建日历事件时出错: {str(e)}")
            return None
    
    def create_interview_event(
        self,
        candidate_name: str,
        interviewer: str,
        position: str,
        start_time: datetime,
        duration_minutes: int = 60,
        location: str = "会议室",
        candidate_email: Optional[str] = None,
        interviewer_email: Optional[str] = None
    ) -> Optional[str]:
        """
        创建面试事件
        
        Args:
            candidate_name: 候选人姓名
            interviewer: 面试官姓名
            position: 职位名称
            start_time: 开始时间
            duration_minutes: 持续分钟数
            location: 地点
            candidate_email: 候选人邮箱
            interviewer_email: 面试官邮箱
            
        Returns:
            Optional[str]: 事件ID或None
        """
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        summary = f"面试: {candidate_name} - {position}"
        description = f"""面试安排
候选人: {candidate_name}
面试官: {interviewer}
职位: {position}
        
请准时参加。"""
        
        attendees = []
        if candidate_email:
            attendees.append(candidate_email)
        if interviewer_email:
            attendees.append(interviewer_email)
        
        event = CalendarEvent(
            summary=summary,
            start_time=start_time,
            end_time=end_time,
            location=location,
            description=description,
            attendees=attendees
        )
        
        return self.create_event(event)
    
    def get_events(
        self,
        time_min: Optional[datetime] = None,
        time_max: Optional[datetime] = None,
        max_results: int = 100
    ) -> List[CalendarEvent]:
        """
        获取日历事件
        
        Args:
            time_min: 最早时间
            time_max: 最晚时间
            max_results: 最大结果数
            
        Returns:
            List[CalendarEvent]: 事件列表
        """
        try:
            if time_min is None:
                time_min = datetime.utcnow()
            
            events_result = self.service.events().list(
                calendarId=self.calendar_id,
                timeMin=time_min.isoformat() + 'Z',
                timeMax=time_max.isoformat() + 'Z' if time_max else None,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            calendar_events = []
            
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                
                calendar_event = CalendarEvent(
                    summary=event.get('summary', ''),
                    start_time=datetime.fromisoformat(start.replace('Z', '+00:00')),
                    end_time=datetime.fromisoformat(end.replace('Z', '+00:00')),
                    location=event.get('location'),
                    description=event.get('description'),
                    attendees=[attendee['email'] for attendee in event.get('attendees', [])],
                    event_id=event.get('id')
                )
                calendar_events.append(calendar_event)
            
            logger.info(f"获取到 {len(calendar_events)} 个日历事件")
            return calendar_events
            
        except HttpError as error:
            logger.error(f"获取日历事件失败: {error}")
            return []
        except Exception as e:
            logger.error(f"获取日历事件时出错: {str(e)}")
            return []
    
    def delete_event(self, event_id: str) -> bool:
        """
        删除日历事件
        
        Args:
            event_id: 事件ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            self.service.events().delete(
                calendarId=self.calendar_id,
                eventId=event_id
            ).execute()
            
            logger.info(f"成功删除日历事件: {event_id}")
            return True
            
        except HttpError as error:
            if error.resp.status == 404:
                logger.warning(f"事件不存在: {event_id}")
            else:
                logger.error(f"删除日历事件失败: {error}")
            return False
        except Exception as e:
            logger.error(f"删除日历事件时出错: {str(e)}")
            return False
    
    def update_event(self, event_id: str, event: CalendarEvent) -> bool:
        """
        更新日历事件
        
        Args:
            event_id: 事件ID
            event: 新的事件对象
            
        Returns:
            bool: 是否更新成功
        """
        try:
            event_body = {
                'summary': event.summary,
                'location': event.location,
                'description': event.description,
                'start': {
                    'dateTime': event.start_time.isoformat(),
                    'timeZone': 'Asia/Shanghai',
                },
                'end': {
                    'dateTime': event.end_time.isoformat(),
                    'timeZone': 'Asia/Shanghai',
                },
            }
            
            if event.attendees:
                event_body['attendees'] = [{'email': email} for email in event.attendees]
            
            self.service.events().update(
                calendarId=self.calendar_id,
                eventId=event_id,
                body=event_body
            ).execute()
            
            logger.info(f"成功更新日历事件: {event_id}")
            return True
            
        except HttpError as error:
            logger.error(f"更新日历事件失败: {error}")
            return False
        except Exception as e:
            logger.error(f"更新日历事件时出错: {str(e)}")
            return False
    
    def find_free_time_slots(
        self,
        start_date: datetime,
        end_date: datetime,
        duration_hours: float = 1.0,
        timezone: str = "Asia/Shanghai"
    ) -> List[Dict[str, datetime]]:
        """
        查找空闲时间段
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            duration_hours: 持续小时数
            timezone: 时区
            
        Returns:
            List[Dict[str, datetime]]: 空闲时间段列表
        """
        try:
            body = {
                "timeMin": start_date.isoformat() + 'Z',
                "timeMax": end_date.isoformat() + 'Z',
                "timeZone": timezone,
                "items": [{"id": self.calendar_id}]
            }
            
            freebusy_result = self.service.freebusy().query(body=body).execute()
            
            # 解析忙碌时间
            busy_times = freebusy_result['calendars'][self.calendar_id]['busy']
            
            # 生成可能的时间段（这里简化处理）
            free_slots = []
            current_time = start_date
            
            while current_time < end_date:
                slot_end = current_time + timedelta(hours=duration_hours)
                
                # 检查是否与忙碌时间冲突
                is_free = True
                for busy_time in busy_times:
                    busy_start = datetime.fromisoformat(busy_time['start'].replace('Z', '+00:00'))
                    busy_end = datetime.fromisoformat(busy_time['end'].replace('Z', '+00:00'))
                    
                    if not (slot_end <= busy_start or current_time >= busy_end):
                        is_free = False
                        break
                
                if is_free:
                    free_slots.append({
                        'start': current_time,
                        'end': slot_end
                    })
                
                current_time = slot_end
            
            logger.info(f"找到 {len(free_slots)} 个空闲时间段")
            return free_slots
            
        except Exception as e:
            logger.error(f"查找空闲时间段失败: {str(e)}")
            return []


# 全局日历API实例
_calendar_api: Optional[CalendarAPI] = None


def get_calendar_api() -> CalendarAPI:
    """获取全局日历API实例"""
    global _calendar_api
    if _calendar_api is None:
        _calendar_api = CalendarAPI()
    return _calendar_api


# 便捷函数
def schedule_interview(
    candidate_name: str,
    interviewer: str,
    position: str,
    start_time: datetime,
    candidate_email: Optional[str] = None
) -> Optional[str]:
    """便捷函数：安排面试"""
    calendar = get_calendar_api()
    return calendar.create_interview_event(
        candidate_name, interviewer, position, start_time,
        candidate_email=candidate_email
    )


def get_upcoming_events(days_ahead: int = 7) -> List[CalendarEvent]:
    """便捷函数：获取即将到来的事件"""
    calendar = get_calendar_api()
    end_time = datetime.utcnow() + timedelta(days=days_ahead)
    return calendar.get_events(time_max=end_time)