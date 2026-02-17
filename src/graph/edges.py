"""
Workflow Edges Module
LangGraph工作流边缘逻辑模块
"""
import logging
from typing import Dict, Any
from .state import WorkflowState, CandidateStatus

logger = logging.getLogger(__name__)


def should_continue_parsing(state: WorkflowState) -> bool:
    """
    判断是否继续解析
    
    Args:
        state: 工作流状态
        
    Returns:
        bool: 是否继续
    """
    try:
        # 如果还有未解析的简历且没有错误，则继续
        unparsed_count = sum(1 for r in state.resumes if hasattr(r, 'file_name'))
        has_errors = len(state.error_messages) > 0
        
        should_continue = unparsed_count > 0 and not has_errors
        logger.debug(f"解析继续判断: 未解析数量={unparsed_count}, 有错误={has_errors}, 继续={should_continue}")
        
        return should_continue
    except Exception as e:
        logger.error(f"解析继续判断出错: {str(e)}")
        return False


def should_analyze_jd(state: WorkflowState) -> bool:
    """
    判断是否应该分析职位描述
    
    Args:
        state: 工作流状态
        
    Returns:
        bool: 是否分析
    """
    try:
        # 如果有职位描述且尚未分析，则进行分析
        has_jd = state.job_description is not None and state.job_description.content
        jd_not_analyzed = not (state.job_description and state.job_description.analysis)
        
        should_analyze = has_jd and jd_not_analyzed
        logger.debug(f"JD分析判断: 有JD={has_jd}, 未分析={jd_not_analyzed}, 分析={should_analyze}")
        
        return should_analyze
    except Exception as e:
        logger.error(f"JD分析判断出错: {str(e)}")
        return False


def should_match_candidates(state: WorkflowState) -> bool:
    """
    判断是否应该进行候选人匹配
    
    Args:
        state: 工作流状态
        
    Returns:
        bool: 是否匹配
    """
    try:
        # 如果有候选人且职位描述已分析，则进行匹配
        has_candidates = len(state.candidates) > 0
        jd_analyzed = state.job_description and state.job_description.analysis
        
        should_match = has_candidates and jd_analyzed
        logger.debug(f"候选人匹配判断: 有候选人={has_candidates}, JD已分析={jd_analyzed}, 匹配={should_match}")
        
        return should_match
    except Exception as e:
        logger.error(f"候选人匹配判断出错: {str(e)}")
        return False


def route_after_matching(state: WorkflowState) -> str:
    """
    匹配后的路由决策
    
    Args:
        state: 工作流状态
        
    Returns:
        str: 路由目标
    """
    try:
        current_candidate = state.get_current_candidate()
        
        if not current_candidate:
            logger.info("所有候选人处理完毕，结束工作流")
            return "end"
        
        # 根据候选人状态决定路由
        status_routes = {
            CandidateStatus.HIGH_MATCH: "interview_scheduling",
            CandidateStatus.REVIEW_NEEDED: "manual_review", 
            CandidateStatus.LOW_MATCH: "rejection",
            CandidateStatus.REJECTED: "archiving",
            CandidateStatus.INTERVIEW_SCHEDULED: "archiving",
            CandidateStatus.ARCHIVED: "next_candidate"
        }
        
        route = status_routes.get(current_candidate.status, "archiving")
        
        logger.info(f"候选人 {current_candidate.id} 状态为 {current_candidate.status.value}，路由到: {route}")
        return route
        
    except Exception as e:
        logger.error(f"路由决策出错: {str(e)}")
        return "error"


def should_process_next_candidate(state: WorkflowState) -> bool:
    """
    判断是否应该处理下一个候选人
    
    Args:
        state: 工作流状态
        
    Returns:
        bool: 是否继续处理
    """
    try:
        # 如果还有下一个候选人且当前候选人已归档，则继续
        has_next = state.current_candidate_index < len(state.candidates) - 1
        current_candidate = state.get_current_candidate()
        current_archived = current_candidate and current_candidate.status == CandidateStatus.ARCHIVED
        
        should_continue = has_next and current_archived
        logger.debug(f"下一候选人判断: 有下一个={has_next}, 当前已归档={current_archived}, 继续={should_continue}")
        
        return should_continue
    except Exception as e:
        logger.error(f"下一候选人判断出错: {str(e)}")
        return False


def should_archive_current(state: WorkflowState) -> bool:
    """
    判断是否应该归档当前候选人
    
    Args:
        state: 工作流状态
        
    Returns:
        bool: 是否归档
    """
    try:
        current_candidate = state.get_current_candidate()
        
        if not current_candidate:
            return False
        
        # 如果候选人已完成所有处理步骤，则归档
        final_statuses = {
            CandidateStatus.INTERVIEW_SCHEDULED,
            CandidateStatus.REJECTED,
            CandidateStatus.ARCHIVED
        }
        
        should_archive = current_candidate.status in final_statuses
        logger.debug(f"归档判断: 当前状态={current_candidate.status.value}, 归档={should_archive}")
        
        return should_archive
    except Exception as e:
        logger.error(f"归档判断出错: {str(e)}")
        return False


def has_processing_errors(state: WorkflowState) -> bool:
    """
    判断是否有处理错误
    
    Args:
        state: 工作流状态
        
    Returns:
        bool: 是否有错误
    """
    try:
        has_errors = len(state.error_messages) > 0
        logger.debug(f"错误检查: 错误数量={len(state.error_messages)}, 有错误={has_errors}")
        return has_errors
    except Exception as e:
        logger.error(f"错误检查出错: {str(e)}")
        return True  # 出错时保守地返回True


def is_workflow_complete(state: WorkflowState) -> bool:
    """
    判断工作流是否完成
    
    Args:
        state: 工作流状态
        
    Returns:
        bool: 是否完成
    """
    try:
        # 工作流完成条件：
        # 1. 所有候选人已处理完
        # 2. 没有正在处理的候选人
        # 3. 没有严重错误
        
        all_processed = state.current_candidate_index >= len(state.candidates) - 1
        no_active_processing = not state.is_processing
        no_critical_errors = len([e for e in state.error_messages if "critical" in e.lower()]) == 0
        
        is_complete = all_processed and no_active_processing and no_critical_errors
        logger.debug(f"完成判断: 全部处理={all_processed}, 无处理中={no_active_processing}, "
                    f"无严重错误={no_critical_errors}, 完成={is_complete}")
        
        return is_complete
    except Exception as e:
        logger.error(f"完成判断出错: {str(e)}")
        return False


def get_workflow_progress(state: WorkflowState) -> Dict[str, Any]:
    """
    获取工作流进度信息
    
    Args:
        state: 工作流状态
        
    Returns:
        Dict: 进度信息
    """
    try:
        total_candidates = len(state.candidates)
        processed_count = len(state.processed_candidates)
        current_index = state.current_candidate_index
        
        progress_info = {
            "total_candidates": total_candidates,
            "processed_candidates": processed_count,
            "current_index": current_index,
            "progress_percentage": (
                processed_count / max(total_candidates, 1) * 100
            ),
            "current_step": state.current_step,
            "is_processing": state.is_processing,
            "error_count": len(state.error_messages),
            "high_matches": len(state.high_match_candidates),
            "review_needed": len(state.review_needed_candidates),
            "low_matches": len(state.low_match_candidates)
        }
        
        return progress_info
    except Exception as e:
        logger.error(f"进度获取出错: {str(e)}")
        return {
            "error": str(e),
            "total_candidates": 0,
            "processed_candidates": 0,
            "progress_percentage": 0
        }


# 条件函数映射
CONDITION_FUNCTIONS = {
    "should_continue_parsing": should_continue_parsing,
    "should_analyze_jd": should_analyze_jd,
    "should_match_candidates": should_match_candidates,
    "route_after_matching": route_after_matching,
    "should_process_next_candidate": should_process_next_candidate,
    "should_archive_current": should_archive_current,
    "has_processing_errors": has_processing_errors,
    "is_workflow_complete": is_workflow_complete
}


def get_condition_function(condition_name: str):
    """获取条件函数"""
    return CONDITION_FUNCTIONS.get(condition_name)