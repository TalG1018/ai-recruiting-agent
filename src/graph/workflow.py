"""
Workflow Orchestration Module
LangGraph工作流编排模块
"""
import logging
from typing import List, Dict, Any, Optional, Callable
from langgraph.graph import StateGraph, END
from .state import WorkflowState
from .nodes import (
    parsing_node, understanding_node, matching_node, routing_node,
    interview_scheduling_node, manual_review_node, rejection_node, archiving_node
)
from .edges import (
    should_continue_parsing, should_analyze_jd, should_match_candidates,
    route_after_matching, should_process_next_candidate, should_archive_current,
    has_processing_errors, is_workflow_complete
)

logger = logging.getLogger(__name__)


class RecruitingWorkflow:
    """招聘工作流编排器"""
    
    def __init__(self):
        """初始化工作流"""
        self.graph = None
        self.compiled_graph = None
        self._build_workflow()
    
    def _build_workflow(self):
        """构建工作流图"""
        logger.info("开始构建招聘工作流图")
        
        # 创建状态图
        workflow = StateGraph(WorkflowState)
        
        # 添加节点
        workflow.add_node("parsing", parsing_node)
        workflow.add_node("understanding", understanding_node)
        workflow.add_node("matching", matching_node)
        workflow.add_node("routing", routing_node)
        workflow.add_node("interview_scheduling", interview_scheduling_node)
        workflow.add_node("manual_review", manual_review_node)
        workflow.add_node("rejection", rejection_node)
        workflow.add_node("archiving", archiving_node)
        
        # 设置入口点
        workflow.set_entry_point("parsing")
        
        # 添加条件边
        workflow.add_conditional_edges(
            "parsing",
            lambda state: "continue" if should_continue_parsing(state) else "understanding",
            {
                "continue": "parsing",
                "understanding": "understanding"
            }
        )
        
        workflow.add_conditional_edges(
            "understanding",
            lambda state: "analyze" if should_analyze_jd(state) else "matching",
            {
                "analyze": "understanding",
                "matching": "matching"
            }
        )
        
        workflow.add_conditional_edges(
            "matching",
            lambda state: "match" if should_match_candidates(state) else "routing",
            {
                "match": "matching",
                "routing": "routing"
            }
        )
        
        # 添加路由决策边
        workflow.add_conditional_edges(
            "routing",
            route_after_matching,
            {
                "interview_scheduling": "interview_scheduling",
                "manual_review": "manual_review",
                "rejection": "rejection",
                "archiving": "archiving",
                "next_candidate": "next_candidate_check",
                "end": END,
                "error": "error_handling"
            }
        )
        
        # 添加后续处理边
        workflow.add_edge("interview_scheduling", "archiving")
        workflow.add_edge("manual_review", "archiving")
        workflow.add_edge("rejection", "archiving")
        
        # 添加归档后的条件边
        workflow.add_conditional_edges(
            "archiving",
            lambda state: "next" if should_process_next_candidate(state) else "end_check",
            {
                "next": "next_candidate",
                "end_check": "end_check"
            }
        )
        
        # 添加下一个候选人处理
        workflow.add_node("next_candidate", self._next_candidate_node)
        workflow.add_edge("next_candidate", "routing")
        
        # 添加结束检查
        workflow.add_node("end_check", self._end_check_node)
        workflow.add_conditional_edges(
            "end_check",
            lambda state: "complete" if is_workflow_complete(state) else "error",
            {
                "complete": END,
                "error": "error_handling"
            }
        )
        
        # 添加错误处理
        workflow.add_node("error_handling", self._error_handling_node)
        workflow.add_edge("error_handling", END)
        
        # 编译图
        self.graph = workflow
        self.compiled_graph = workflow.compile()
        
        logger.info("招聘工作流图构建完成")
    
    def _next_candidate_node(self, state: WorkflowState) -> WorkflowState:
        """处理下一个候选人的节点函数"""
        logger.info("移动到下一个候选人")
        state.move_to_next_candidate()
        return state
    
    def _end_check_node(self, state: WorkflowState) -> WorkflowState:
        """结束检查节点函数"""
        logger.info("执行工作流结束检查")
        # 这里可以添加最终的验证逻辑
        return state
    
    def _error_handling_node(self, state: WorkflowState) -> WorkflowState:
        """错误处理节点函数"""
        logger.error("工作流执行出现错误")
        state.is_processing = False
        # 这里可以添加错误恢复逻辑
        return state
    
    def run_workflow(
        self,
        job_description: str,
        resume_files: List[str],
        callbacks: Optional[List[Callable]] = None
    ) -> WorkflowState:
        """
        运行招聘工作流
        
        Args:
            job_description: 职位描述
            resume_files: 简历文件列表
            callbacks: 回调函数列表
            
        Returns:
            WorkflowState: 最终工作流状态
        """
        logger.info(f"开始运行招聘工作流，JD长度: {len(job_description)}, 简历数量: {len(resume_files)}")
        
        # 初始化状态
        initial_state = WorkflowState()
        initial_state.job_description = type('obj', (object,), {
            'content': job_description,
            'analysis': None,
            'vector_id': None
        })()
        initial_state.resumes = resume_files
        initial_state.is_processing = True
        
        try:
            # 执行工作流
            final_state = self.compiled_graph.invoke(
                initial_state,
                config={"callbacks": callbacks} if callbacks else None
            )
            
            final_state.is_processing = False
            logger.info("招聘工作流执行完成")
            return final_state
            
        except Exception as e:
            logger.error(f"工作流执行失败: {str(e)}")
            initial_state.add_error(f"工作流执行失败: {str(e)}")
            initial_state.is_processing = False
            return initial_state
    
    def stream_workflow(
        self,
        job_description: str,
        resume_files: List[str],
        callbacks: Optional[List[Callable]] = None
    ):
        """
        流式运行招聘工作流（返回中间状态）
        
        Args:
            job_description: 职位描述
            resume_files: 简历文件列表
            callbacks: 回调函数列表
            
        Yields:
            Dict: 每个步骤的状态更新
        """
        logger.info("开始流式运行招聘工作流")
        
        # 初始化状态
        initial_state = WorkflowState()
        initial_state.job_description = type('obj', (object,), {
            'content': job_description,
            'analysis': None,
            'vector_id': None
        })()
        initial_state.resumes = resume_files
        initial_state.is_processing = True
        
        try:
            # 流式执行工作流
            for step_output in self.compiled_graph.stream(
                initial_state,
                config={"callbacks": callbacks} if callbacks else None
            ):
                yield step_output
                
        except Exception as e:
            logger.error(f"流式工作流执行失败: {str(e)}")
            yield {"error": str(e)}
    
    def get_workflow_visualization(self) -> str:
        """
        获取工作流可视化图
        
        Returns:
            str: Mermaid格式的流程图
        """
        if not self.graph:
            return "工作流尚未构建"
        
        # 生成Mermaid图表
        mermaid = "graph TD\n"
        
        # 节点定义
        nodes = [
            "A[解析简历] --> B[理解职位]",
            "B --> C[匹配候选人]",
            "C --> D{路由决策}",
            "D -->|高匹配| E[安排面试]",
            "D -->|需审核| F[人工审核]",
            "D -->|低匹配| G[发送拒绝]",
            "D -->|归档| H[归档处理]",
            "E --> H",
            "F --> H",
            "G --> H",
            "H --> I{继续处理}",
            "I -->|有下一个| J[下一个候选人]",
            "I -->|完成| K[工作流结束]",
            "J --> D"
        ]
        
        mermaid += "\n".join(nodes)
        return mermaid


# 全局工作流实例
_recruiting_workflow: Optional[RecruitingWorkflow] = None


def get_recruiting_workflow() -> RecruitingWorkflow:
    """获取全局招聘工作流实例"""
    global _recruiting_workflow
    if _recruiting_workflow is None:
        _recruiting_workflow = RecruitingWorkflow()
    return _recruiting_workflow


# 便捷函数
def run_recruitment_process(
    job_description: str,
    resume_files: List[str]
) -> WorkflowState:
    """便捷函数：运行招聘流程"""
    workflow = get_recruiting_workflow()
    return workflow.run_workflow(job_description, resume_files)


def stream_recruitment_process(
    job_description: str,
    resume_files: List[str]
):
    """便捷函数：流式运行招聘流程"""
    workflow = get_recruiting_workflow()
    return workflow.stream_workflow(job_description, resume_files)