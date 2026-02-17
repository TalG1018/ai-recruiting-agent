"""
Workflow Nodes Module
LangGraph工作流节点实现模块
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..tools.document_parser import DocumentParser, parse_single_resume
from ..tools.llm_client import get_llm_client, analyze_jd, match_candidate
from ..tools.vector_store import get_vector_store
from ..utils.bias_detection import detect_bias_in_matching
from .state import (
    WorkflowState, CandidateStatus, ActionType, 
    ResumeData, JobDescription, MatchResult
)

logger = logging.getLogger(__name__)


def parsing_node(state: WorkflowState) -> WorkflowState:
    """
    解析节点：解析简历文档
    
    Args:
        state: 工作流状态
        
    Returns:
        WorkflowState: 更新后的状态
    """
    logger.info("开始解析简历节点")
    state.current_step = "parsing"
    
    try:
        parser = DocumentParser()
        
        # 解析所有简历
        for i, resume_file in enumerate(state.resumes):
            try:
                # 这里假设resume_file已经是文件路径
                parsed_resume = parse_single_resume(resume_file)
                
                # 更新状态中的简历数据
                state.resumes[i] = parsed_resume
                
                # 添加候选人
                candidate = state.add_candidate(parsed_resume)
                
                # 记录成功日志
                state.log_action(
                    action_type=ActionType.PARSE_RESUME,
                    actor="system",
                    details={
                        "file_name": parsed_resume.file_name,
                        "candidate_id": candidate.id,
                        "chunks_count": len(parsed_resume.raw_chunks)
                    },
                    success=True
                )
                
                logger.info(f"成功解析简历: {parsed_resume.file_name}")
                
            except Exception as e:
                error_msg = f"解析简历失败 {resume_file}: {str(e)}"
                logger.error(error_msg)
                state.add_error(error_msg)
                
                # 记录失败日志
                state.log_action(
                    action_type=ActionType.PARSE_RESUME,
                    actor="system",
                    details={"file_name": str(resume_file)},
                    success=False,
                    error_message=error_msg
                )
        
        logger.info(f"简历解析完成，共处理 {len(state.candidates)} 个候选人")
        return state
        
    except Exception as e:
        error_msg = f"简历解析节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        return state


def understanding_node(state: WorkflowState) -> WorkflowState:
    """
    理解节点：分析职位描述
    
    Args:
        state: 工作流状态
        
    Returns:
        WorkflowState: 更新后的状态
    """
    logger.info("开始理解职位描述节点")
    state.current_step = "understanding"
    
    try:
        if not state.job_description or not state.job_description.content:
            error_msg = "职位描述为空"
            logger.error(error_msg)
            state.add_error(error_msg)
            return state
        
        # 分析职位描述
        llm_client = get_llm_client()
        jd_analysis = llm_client.analyze_job_description(state.job_description.content)
        
        # 更新职位描述分析结果
        state.job_description.analysis = jd_analysis
        
        # 将职位描述存储到向量数据库
        try:
            vector_store = get_vector_store()
            vector_id = vector_store.add_resume(
                content=state.job_description.content,
                file_name="job_description",
                candidate_name="Job Description",
                skills=jd_analysis.get("required_skills", [])
            )
            state.job_description.vector_id = vector_id
        except Exception as e:
            logger.warning(f"存储职位描述到向量数据库失败: {str(e)}")
        
        # 记录成功日志
        state.log_action(
            action_type=ActionType.ANALYZE_JD,
            actor="system",
            details={
                "analysis_result": jd_analysis,
                "required_skills": jd_analysis.get("required_skills", []),
                "experience_years": jd_analysis.get("experience_years", 0)
            },
            success=True
        )
        
        logger.info("职位描述分析完成")
        return state
        
    except Exception as e:
        error_msg = f"职位描述理解节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        return state


def matching_node(state: WorkflowState) -> WorkflowState:
    """
    匹配节点：计算候选人与职位的匹配度
    
    Args:
        state: 工作流状态
        
    Returns:
        WorkflowState: 更新后的状态
    """
    logger.info("开始匹配节点")
    state.current_step = "matching"
    
    try:
        if not state.job_description or not state.job_description.analysis:
            error_msg = "职位描述未分析"
            logger.error(error_msg)
            state.add_error(error_msg)
            return state
        
        # 获取阈值配置
        high_threshold = state.thresholds["high_match"]
        review_threshold = state.thresholds["review_threshold"]
        low_threshold = state.thresholds["low_match"]
        
        # 对每个候选人进行匹配
        for candidate in state.candidates:
            if candidate.status != CandidateStatus.PARSED:
                continue
                
            try:
                # 使用LLM进行匹配分析
                llm_client = get_llm_client()
                match_result_raw = llm_client.match_candidate_to_jd(
                    resume_info=candidate.resume_data.extracted_info,
                    jd_analysis=state.job_description.analysis
                )
                
                # 创建匹配结果对象
                match_result = MatchResult(
                    skill_match=match_result_raw.get("skill_match", 0),
                    experience_match=match_result_raw.get("experience_match", 0),
                    education_match=match_result_raw.get("education_match", 0),
                    overall_match=match_result_raw.get("overall_match", 0),
                    strengths=match_result_raw.get("strengths", []),
                    areas_for_improvement=match_result_raw.get("areas_for_improvement", []),
                    recommendations=match_result_raw.get("recommendations", [])
                )
                
                # 检测偏见
                try:
                    bias_analysis = detect_bias_in_matching(
                        candidate.resume_data.extracted_info,
                        state.job_description.analysis,
                        match_result_raw
                    )
                    match_result.bias_analysis = bias_analysis
                except Exception as bias_error:
                    logger.warning(f"偏见检测失败: {str(bias_error)}")
                
                # 更新候选人信息
                candidate.match_results = match_result
                candidate.jd_alignment = match_result.overall_match
                
                # 根据匹配度设置状态
                if match_result.overall_match >= high_threshold:
                    candidate.status = CandidateStatus.HIGH_MATCH
                elif match_result.overall_match >= review_threshold:
                    candidate.status = CandidateStatus.REVIEW_NEEDED
                elif match_result.overall_match >= low_threshold:
                    candidate.status = CandidateStatus.LOW_MATCH
                else:
                    candidate.status = CandidateStatus.REJECTED
                
                # 存储简历到向量数据库
                try:
                    vector_store = get_vector_store()
                    vector_id = vector_store.add_resume(
                        content=candidate.resume_data.content,
                        file_name=candidate.resume_data.file_name,
                        candidate_name=candidate.resume_data.extracted_info.get("name", "Unknown"),
                        skills=candidate.resume_data.extracted_info.get("skills", [])
                    )
                    candidate.resume_data.vector_id = vector_id
                except Exception as vector_error:
                    logger.warning(f"存储简历到向量数据库失败: {str(vector_error)}")
                
                # 记录成功日志
                state.log_action(
                    action_type=ActionType.MATCH_CANDIDATE,
                    actor="system",
                    details={
                        "candidate_id": candidate.id,
                        "overall_match": match_result.overall_match,
                        "skill_match": match_result.skill_match,
                        "status": candidate.status.value,
                        "bias_detected": bias_analysis.get("bias_detected", False) if bias_analysis else False
                    },
                    success=True
                )
                
                logger.info(f"候选人 {candidate.id} 匹配完成，得分: {match_result.overall_match:.2f}")
                
            except Exception as candidate_error:
                error_msg = f"匹配候选人 {candidate.id} 失败: {str(candidate_error)}"
                logger.error(error_msg)
                state.add_error(error_msg)
                
                # 记录失败日志
                state.log_action(
                    action_type=ActionType.MATCH_CANDIDATE,
                    actor="system",
                    details={"candidate_id": candidate.id},
                    success=False,
                    error_message=error_msg
                )
        
        # 分类候选人
        state.classify_candidates()
        
        logger.info(f"匹配完成 - 高匹配: {len(state.high_match_candidates)}, "
                   f"需审核: {len(state.review_needed_candidates)}, "
                   f"低匹配: {len(state.low_match_candidates)}")
        return state
        
    except Exception as e:
        error_msg = f"匹配节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        return state


def routing_node(state: WorkflowState) -> str:
    """
    路由节点：决定下一步处理路径
    
    Args:
        state: 工作流状态
        
    Returns:
        str: 下一步路由标识
    """
    logger.info("开始路由决策节点")
    state.current_step = "routing"
    
    try:
        current_candidate = state.get_current_candidate()
        
        if not current_candidate:
            logger.info("所有候选人处理完毕")
            return "complete"
        
        # 根据候选人状态决定路由
        if current_candidate.status == CandidateStatus.HIGH_MATCH:
            logger.info(f"候选人 {current_candidate.id} 高匹配，路由到面试安排")
            return "schedule_interview"
        elif current_candidate.status == CandidateStatus.REVIEW_NEEDED:
            logger.info(f"候选人 {current_candidate.id} 需要审核，路由到人工审核")
            return "manual_review"
        elif current_candidate.status == CandidateStatus.LOW_MATCH:
            logger.info(f"候选人 {current_candidate.id} 低匹配，路由到拒绝通知")
            return "send_rejection"
        else:
            logger.info(f"候选人 {current_candidate.id} 状态异常，路由到归档")
            return "archive"
            
    except Exception as e:
        error_msg = f"路由节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        return "error"


def interview_scheduling_node(state: WorkflowState) -> WorkflowState:
    """
    面试安排节点：为高匹配候选人安排面试
    
    Args:
        state: 工作流状态
        
    Returns:
        WorkflowState: 更新后的状态
    """
    logger.info("开始面试安排节点")
    state.current_step = "interview_scheduling"
    
    try:
        current_candidate = state.get_current_candidate()
        
        if not current_candidate or current_candidate.status != CandidateStatus.HIGH_MATCH:
            logger.warning("当前候选人不符合面试安排条件")
            return state
        
        # 这里应该集成实际的日历系统
        # 暂时模拟面试安排过程
        interview_details = {
            "scheduled": True,
            "interview_time": "待定",
            "interviewer": "待分配",
            "location": "待定",
            "confirmation_sent": False
        }
        
        current_candidate.interview_details = interview_details
        current_candidate.status = CandidateStatus.INTERVIEW_SCHEDULED
        
        # 记录成功日志
        state.log_action(
            action_type=ActionType.SCHEDULE_INTERVIEW,
            actor="system",
            details={
                "candidate_id": current_candidate.id,
                "interview_details": interview_details
            },
            success=True
        )
        
        logger.info(f"候选人 {current_candidate.id} 面试安排完成")
        return state
        
    except Exception as e:
        error_msg = f"面试安排节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        
        # 记录失败日志
        if state.get_current_candidate():
            state.log_action(
                action_type=ActionType.SCHEDULE_INTERVIEW,
                actor="system",
                details={"candidate_id": state.get_current_candidate().id},
                success=False,
                error_message=error_msg
            )
        
        return state


def manual_review_node(state: WorkflowState) -> WorkflowState:
    """
    人工审核节点：标记需要人工审核的候选人
    
    Args:
        state: 工作流状态
        
    Returns:
        WorkflowState: 更新后的状态
    """
    logger.info("开始人工审核节点")
    state.current_step = "manual_review"
    
    try:
        current_candidate = state.get_current_candidate()
        
        if not current_candidate or current_candidate.status != CandidateStatus.REVIEW_NEEDED:
            logger.warning("当前候选人不需要人工审核")
            return state
        
        # 标记需要人工审核
        current_candidate.assigned_reviewer = "pending_assignment"
        current_candidate.status = CandidateStatus.REVIEW_NEEDED
        
        # 记录日志
        state.log_action(
            action_type=ActionType.MANUAL_REVIEW,
            actor="system",
            details={
                "candidate_id": current_candidate.id,
                "match_score": current_candidate.jd_alignment,
                "reason": "匹配度处于审核阈值范围内"
            },
            success=True
        )
        
        logger.info(f"候选人 {current_candidate.id} 标记为需要人工审核")
        return state
        
    except Exception as e:
        error_msg = f"人工审核节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        return state


def rejection_node(state: WorkflowState) -> WorkflowState:
    """
    拒绝通知节点：向低匹配候选人发送拒绝通知
    
    Args:
        state: 工作流状态
        
    Returns:
        WorkflowState: 更新后的状态
    """
    logger.info("开始拒绝通知节点")
    state.current_step = "sending_rejection"
    
    try:
        current_candidate = state.get_current_candidate()
        
        if not current_candidate or current_candidate.status != CandidateStatus.LOW_MATCH:
            logger.warning("当前候选人不符合拒绝条件")
            return state
        
        # 标记为已拒绝
        current_candidate.status = CandidateStatus.REJECTED
        current_candidate.rejection_reason = "匹配度低于阈值"
        
        # 记录日志
        state.log_action(
            action_type=ActionType.SEND_REJECTION,
            actor="system",
            details={
                "candidate_id": current_candidate.id,
                "match_score": current_candidate.jd_alignment,
                "reason": current_candidate.rejection_reason
            },
            success=True
        )
        
        logger.info(f"候选人 {current_candidate.id} 拒绝通知处理完成")
        return state
        
    except Exception as e:
        error_msg = f"拒绝通知节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        return state


def archiving_node(state: WorkflowState) -> WorkflowState:
    """
    归档节点：将处理完成的候选人归档
    
    Args:
        state: 工作流状态
        
    Returns:
        WorkflowState: 更新后的状态
    """
    logger.info("开始归档节点")
    state.current_step = "archiving"
    
    try:
        current_candidate = state.get_current_candidate()
        
        if not current_candidate:
            logger.warning("没有候选人需要归档")
            return state
        
        # 移动到已处理列表
        state.processed_candidates.append(current_candidate)
        
        # 从活跃候选人列表中移除
        if current_candidate in state.candidates:
            state.candidates.remove(current_candidate)
        
        # 更新状态为已归档
        current_candidate.status = CandidateStatus.ARCHIVED
        current_candidate.updated_at = datetime.now()
        
        # 记录日志
        state.log_action(
            action_type=ActionType.ARCHIVE_RESULT,
            actor="system",
            details={
                "candidate_id": current_candidate.id,
                "final_status": current_candidate.status.value,
                "processing_time": (
                    current_candidate.updated_at - current_candidate.created_at
                ).total_seconds()
            },
            success=True
        )
        
        logger.info(f"候选人 {current_candidate.id} 归档完成")
        return state
        
    except Exception as e:
        error_msg = f"归档节点执行失败: {str(e)}"
        logger.error(error_msg)
        state.add_error(error_msg)
        return state


# 节点映射字典
NODE_FUNCTIONS = {
    "parsing": parsing_node,
    "understanding": understanding_node,
    "matching": matching_node,
    "routing": routing_node,
    "interview_scheduling": interview_scheduling_node,
    "manual_review": manual_review_node,
    "rejection": rejection_node,
    "archiving": archiving_node
}


def get_node_function(node_name: str):
    """获取节点函数"""
    return NODE_FUNCTIONS.get(node_name)