"""
State Management Module
LangGraph工作流状态管理模块
"""
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid


class CandidateStatus(Enum):
    """候选人状态枚举"""
    NEW = "new"                    # 新收到的简历
    PARSED = "parsed"              # 已解析
    UNDERSTOOD = "understood"      # 已理解JD要求
    MATCHED = "matched"            # 已匹配评分
    HIGH_MATCH = "high_match"      # 高匹配度
    REVIEW_NEEDED = "review_needed" # 需要人工审核
    LOW_MATCH = "low_match"        # 低匹配度
    INTERVIEW_SCHEDULED = "interview_scheduled"  # 已安排面试
    REJECTED = "rejected"          # 已拒绝
    ARCHIVED = "archived"          # 已归档


class ActionType(Enum):
    """操作类型枚举"""
    PARSE_RESUME = "parse_resume"
    ANALYZE_JD = "analyze_jd"
    MATCH_CANDIDATE = "match_candidate"
    SCHEDULE_INTERVIEW = "schedule_interview"
    SEND_REJECTION = "send_rejection"
    MANUAL_REVIEW = "manual_review"
    ARCHIVE_RESULT = "archive_result"


@dataclass
class ResumeData:
    """简历数据结构"""
    file_name: str
    content: str
    raw_chunks: List[str]
    extracted_info: Dict[str, Union[str, List[str]]]
    metadata: Dict[str, str]
    vector_id: Optional[str] = None


@dataclass
class JobDescription:
    """职位描述数据结构"""
    content: str
    analysis: Dict[str, Any]
    vector_id: Optional[str] = None


@dataclass
class MatchResult:
    """匹配结果数据结构"""
    skill_match: float
    experience_match: float
    education_match: float
    overall_match: float
    strengths: List[str]
    areas_for_improvement: List[str]
    recommendations: List[str]
    bias_analysis: Optional[Dict[str, Any]] = None


@dataclass
class ActionLog:
    """操作日志数据结构"""
    action_type: ActionType
    timestamp: datetime
    actor: str  # "system" 或具体用户名
    details: Dict[str, Any]
    success: bool
    error_message: Optional[str] = None


@dataclass
class Candidate:
    """候选人数据结构"""
    id: str
    resume_data: ResumeData
    status: CandidateStatus
    match_results: Optional[MatchResult] = None
    jd_alignment: Optional[float] = None
    assigned_reviewer: Optional[str] = None
    interview_details: Optional[Dict[str, Any]] = None
    rejection_reason: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class WorkflowState:
    """
    LangGraph工作流状态类
    这是整个工作流的核心状态管理器
    """
    # 基本信息
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.now)
    
    # 输入数据
    job_description: Optional[JobDescription] = None
    resumes: List[ResumeData] = field(default_factory=list)
    
    # 处理中的候选人
    candidates: List[Candidate] = field(default_factory=list)
    current_candidate_index: int = 0
    
    # 处理结果
    processed_candidates: List[Candidate] = field(default_factory=list)
    high_match_candidates: List[Candidate] = field(default_factory=list)
    review_needed_candidates: List[Candidate] = field(default_factory=list)
    low_match_candidates: List[Candidate] = field(default_factory=list)
    
    # 统计信息
    processing_stats: Dict[str, int] = field(default_factory=lambda: {
        "total_resumes": 0,
        "processed": 0,
        "high_matches": 0,
        "needs_review": 0,
        "low_matches": 0,
        "errors": 0
    })
    
    # 配置参数
    thresholds: Dict[str, float] = field(default_factory=lambda: {
        "high_match": 0.85,
        "review_threshold": 0.7,
        "low_match": 0.5
    })
    
    # 操作日志
    action_logs: List[ActionLog] = field(default_factory=list)
    
    # 系统状态
    is_processing: bool = False
    current_step: Optional[str] = None
    error_messages: List[str] = field(default_factory=list)
    
    def add_candidate(self, resume_data: ResumeData) -> Candidate:
        """添加候选人"""
        candidate = Candidate(
            id=str(uuid.uuid4()),
            resume_data=resume_data,
            status=CandidateStatus.NEW
        )
        self.candidates.append(candidate)
        self.processing_stats["total_resumes"] += 1
        return candidate
    
    def update_candidate_status(self, candidate_id: str, new_status: CandidateStatus):
        """更新候选人状态"""
        for candidate in self.candidates:
            if candidate.id == candidate_id:
                candidate.status = new_status
                candidate.updated_at = datetime.now()
                break
    
    def get_current_candidate(self) -> Optional[Candidate]:
        """获取当前处理的候选人"""
        if 0 <= self.current_candidate_index < len(self.candidates):
            return self.candidates[self.current_candidate_index]
        return None
    
    def move_to_next_candidate(self) -> bool:
        """移动到下一个候选人"""
        if self.current_candidate_index < len(self.candidates) - 1:
            self.current_candidate_index += 1
            return True
        return False
    
    def log_action(
        self,
        action_type: ActionType,
        actor: str,
        details: Dict[str, Any],
        success: bool,
        error_message: Optional[str] = None
    ):
        """记录操作日志"""
        log_entry = ActionLog(
            action_type=action_type,
            timestamp=datetime.now(),
            actor=actor,
            details=details,
            success=success,
            error_message=error_message
        )
        self.action_logs.append(log_entry)
        
        # 更新统计信息
        if not success:
            self.processing_stats["errors"] += 1
        elif action_type == ActionType.MATCH_CANDIDATE:
            self.processing_stats["processed"] += 1
    
    def classify_candidates(self):
        """对候选人进行分类"""
        self.high_match_candidates = [
            c for c in self.candidates 
            if c.status == CandidateStatus.HIGH_MATCH
        ]
        self.review_needed_candidates = [
            c for c in self.candidates 
            if c.status == CandidateStatus.REVIEW_NEEDED
        ]
        self.low_match_candidates = [
            c for c in self.candidates 
            if c.status == CandidateStatus.LOW_MATCH
        ]
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """获取摘要统计信息"""
        return {
            "session_id": self.session_id,
            "total_candidates": len(self.candidates),
            "processed": self.processing_stats["processed"],
            "high_matches": len(self.high_match_candidates),
            "needs_review": len(self.review_needed_candidates),
            "low_matches": len(self.low_match_candidates),
            "errors": self.processing_stats["errors"],
            "completion_rate": (
                self.processing_stats["processed"] / 
                max(self.processing_stats["total_resumes"], 1)
            )
        }
    
    def reset_processing_state(self):
        """重置处理状态"""
        self.current_candidate_index = 0
        self.is_processing = False
        self.current_step = None
        self.error_messages.clear()
    
    def add_error(self, error_message: str):
        """添加错误信息"""
        self.error_messages.append(error_message)
        self.log_action(
            action_type=ActionType.PARSE_RESUME,  # 使用通用的错误类型
            actor="system",
            details={"error": error_message},
            success=False,
            error_message=error_message
        )


# 状态更新函数（用于LangGraph）
def update_candidate_status(state: WorkflowState, candidate_id: str, new_status: CandidateStatus) -> WorkflowState:
    """更新候选人状态的状态转换函数"""
    state.update_candidate_status(candidate_id, new_status)
    return state


def add_processing_log(
    state: WorkflowState, 
    action_type: ActionType, 
    details: Dict[str, Any], 
    success: bool = True,
    error_message: Optional[str] = None
) -> WorkflowState:
    """添加处理日志的状态转换函数"""
    state.log_action(
        action_type=action_type,
        actor="system",
        details=details,
        success=success,
        error_message=error_message
    )
    return state


def increment_processed_count(state: WorkflowState) -> WorkflowState:
    """增加已处理计数"""
    state.processing_stats["processed"] += 1
    return state