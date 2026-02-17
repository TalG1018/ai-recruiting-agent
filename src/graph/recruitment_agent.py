"""
招聘工作流编排器
Recruitment Workflow Orchestrator using LangGraph
"""
from typing import Dict, List, Any, TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
import operator
from datetime import datetime
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RecruitmentState(TypedDict):
    """招聘流程状态定义"""
    applicant_info: Dict[str, Any]  # 申请人基本信息
    resume_content: str             # 简历内容
    position_requirements: Dict[str, Any]  # 职位要求
    parsed_resume: Dict[str, Any]   # 解析后的简历信息
    match_score: float              # 匹配度评分
    screening_result: str           # 筛选结果
    feedback_message: str           # 反馈消息
    next_action: str               # 下一步动作
    interview_questions: List[str]  # 面试问题
    application_status: str        # 申请状态

class ResumeParserNode:
    """简历解析节点"""
    
    def __init__(self):
        # 初始化大语言模型客户端
        try:
            from src.tools.llm_client import LLMClient
            self.llm = LLMClient()
        except:
            # 使用备用客户端
            from src.tools.mock_llm_client import MockLLMClient
            self.llm = MockLLMClient()
    
    def parse_resume(self, state: RecruitmentState) -> Dict[str, Any]:
        """解析简历内容，提取关键信息"""
        resume_text = state.get('resume_content', '')
        
        if not resume_text:
            return {
                "parsed_resume": {},
                "next_action": "reject_incomplete"
            }
        
        # 构造提示词
        prompt = f"""
        请分析以下简历内容，提取关键信息并结构化输出：

        简历内容：
        {resume_text}

        请按照以下JSON格式输出：
        {{
            "personal_info": {{
                "name": "姓名",
                "email": "邮箱",
                "phone": "电话",
                "location": "所在地"
            }},
            "work_experience": [
                {{
                    "company": "公司名称",
                    "position": "职位",
                    "duration": "工作时间",
                    "responsibilities": ["职责1", "职责2"],
                    "achievements": ["成就1", "成就2"]
                }}
            ],
            "education": [
                {{
                    "institution": "学校",
                    "degree": "学位",
                    "major": "专业",
                    "graduation_year": "毕业年份"
                }}
            ],
            "skills": {{
                "technical_skills": ["技能1", "技能2"],
                "soft_skills": ["软技能1", "软技能2"]
            }},
            "summary": "个人总结"
        }}
        """
        
        try:
            response = self.llm.chat_completion(prompt)
            parsed_data = self._extract_json_from_response(response)
            
            return {
                "parsed_resume": parsed_data,
                "next_action": "proceed_to_matching"
            }
        except Exception as e:
            logger.error(f"简历解析失败: {str(e)}")
            return {
                "parsed_resume": {},
                "next_action": "manual_review"
            }
    
    def _extract_json_from_response(self, response: str) -> Dict[str, Any]:
        """从LLM响应中提取JSON数据"""
        import json
        import re
        
        # 尝试直接解析JSON
        try:
            return json.loads(response)
        except:
            # 使用正则表达式提取JSON部分
            json_pattern = r'\{.*\}'
            match = re.search(json_pattern, response, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except:
                    pass
        
        return {}

class MatchingScorerNode:
    """匹配度评分节点"""
    
    def __init__(self):
        try:
            from src.tools.llm_client import LLMClient
            self.llm = LLMClient()
        except:
            from src.tools.mock_llm_client import MockLLMClient
            self.llm = MockLLMClient()
    
    def score_match(self, state: RecruitmentState) -> Dict[str, Any]:
        """计算简历与职位的匹配度"""
        parsed_resume = state.get('parsed_resume', {})
        position_req = state.get('position_requirements', {})
        
        if not parsed_resume or not position_req:
            return {
                "match_score": 0.0,
                "screening_result": "insufficient_data",
                "feedback_message": "数据不足，无法进行匹配评估"
            }
        
        # 构造评分提示词
        prompt = f"""
        请评估以下候选人与职位的匹配度，给出0-100分的评分：

        职位要求：
        {position_req}

        候选人简历：
        {parsed_resume}

        评估维度：
        1. 技能匹配度 (40%)
        2. 经验相关性 (30%)  
        3. 教育背景 (15%)
        4. 其他因素 (15%)

        请按照以下格式输出：
        匹配度评分: 85
        优势: [列出3个主要优势]
        待提升: [列出2个需要改进的地方]
        建议: [简短的招聘建议]
        """
        
        try:
            response = self.llm.chat_completion(prompt)
            score_info = self._extract_score_info(response)
            
            # 根据评分决定下一步动作
            score = score_info.get('score', 0)
            if score >= 80:
                next_action = "schedule_interview"
                feedback = f"优秀匹配！建议安排面试。{score_info.get('suggestion', '')}"
            elif score >= 60:
                next_action = "consider_alternative"
                feedback = f"良好匹配，可考虑进入下一轮。{score_info.get('improvement', '')}"
            else:
                next_action = "reject_low_match"
                feedback = f"匹配度较低，暂不考虑。{score_info.get('improvement', '')}"
            
            return {
                "match_score": score,
                "screening_result": next_action,
                "feedback_message": feedback,
                "next_action": next_action
            }
        except Exception as e:
            logger.error(f"匹配度评分失败: {str(e)}")
            return {
                "match_score": 50.0,
                "screening_result": "manual_review",
                "feedback_message": "系统评估失败，建议人工审核",
                "next_action": "manual_review"
            }
    
    def _extract_score_info(self, response: str) -> Dict[str, Any]:
        """从响应中提取评分信息"""
        import re
        
        score_match = re.search(r'匹配度评分:\s*(\d+)', response)
        score = int(score_match.group(1)) if score_match else 50
        
        return {
            'score': score,
            'advantages': re.findall(r'优势:?\s*\[(.*?)\]', response),
            'improvement': re.findall(r'待提升:?\s*\[(.*?)\]', response),
            'suggestion': re.findall(r'建议:?\s*(.*?)(?:\n|$)', response)
        }

class InterviewSchedulerNode:
    """面试安排节点"""
    
    def __init__(self):
        try:
            from src.tools.llm_client import LLMClient
            self.llm = LLMClient()
        except:
            from src.tools.mock_llm_client import MockLLMClient
            self.llm = MockLLMClient()
    
    def generate_interview_questions(self, state: RecruitmentState) -> Dict[str, Any]:
        """生成针对性的面试问题"""
        parsed_resume = state.get('parsed_resume', {})
        position_req = state.get('position_requirements', {})
        match_score = state.get('match_score', 0)
        
        prompt = f"""
        基于以下信息为候选人准备面试问题：
        
        职位要求：{position_req}
        候选人背景：{parsed_resume}
        匹配度评分：{match_score}
        
        请生成5-8个有针对性的面试问题，涵盖：
        1. 技术能力考察
        2. 项目经验深入
        3. 解决问题能力
        4. 团队协作表现
        5. 职业发展规划
        """
        
        try:
            response = self.llm.chat_completion(prompt)
            questions = self._extract_questions(response)
            
            return {
                "interview_questions": questions,
                "next_action": "send_notification"
            }
        except Exception as e:
            logger.error(f"面试问题生成失败: {str(e)}")
            return {
                "interview_questions": ["请介绍一下您的项目经验", "您如何解决技术难题？"],
                "next_action": "send_notification"
            }
    
    def _extract_questions(self, response: str) -> List[str]:
        """提取面试问题"""
        import re
        questions = re.findall(r'[0-9]+\.\s*(.*?[?？])', response)
        return questions if questions else [response.strip()]

class NotificationSenderNode:
    """通知发送节点"""
    
    def send_feedback(self, state: RecruitmentState) -> Dict[str, Any]:
        """发送反馈通知"""
        applicant_email = state.get('applicant_info', {}).get('email', '')
        feedback_msg = state.get('feedback_message', '')
        match_score = state.get('match_score', 0)
        
        # 这里可以集成真实的邮件发送服务
        notification_content = f"""
        尊敬的候选人，
        
        感谢您申请我们的职位。经过系统评估，您的匹配度评分为 {match_score} 分。
        
        {feedback_msg}
        
        如有任何疑问，请随时联系我们。
        
        此致
        HR团队
        """
        
        # 模拟发送通知
        logger.info(f"发送通知给 {applicant_email}")
        logger.info(f"通知内容: {notification_content[:100]}...")
        
        return {
            "application_status": "processed",
            "next_action": "END"
        }

class RecruitmentWorkflow:
    """招聘工作流编排器"""
    
    def __init__(self):
        self.parser_node = ResumeParserNode()
        self.scorer_node = MatchingScorerNode()
        self.interview_node = InterviewSchedulerNode()
        self.notification_node = NotificationSenderNode()
        
        # 构建工作流图
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """构建LangGraph工作流"""
        workflow = StateGraph(RecruitmentState)
        
        # 添加节点
        workflow.add_node("parse_resume", self.parser_node.parse_resume)
        workflow.add_node("score_matching", self.scorer_node.score_match)
        workflow.add_node("schedule_interview", self.interview_node.generate_interview_questions)
        workflow.add_node("send_notification", self.notification_node.send_feedback)
        
        # 设置入口点
        workflow.set_entry_point("parse_resume")
        
        # 定义条件路由
        workflow.add_conditional_edges(
            "parse_resume",
            lambda state: state.get("next_action"),
            {
                "proceed_to_matching": "score_matching",
                "reject_incomplete": "send_notification",
                "manual_review": "send_notification"
            }
        )
        
        workflow.add_conditional_edges(
            "score_matching",
            lambda state: state.get("next_action"),
            {
                "schedule_interview": "schedule_interview",
                "consider_alternative": "schedule_interview",
                "reject_low_match": "send_notification",
                "manual_review": "send_notification"
            }
        )
        
        workflow.add_edge("schedule_interview", "send_notification")
        workflow.add_edge("send_notification", END)
        
        return workflow.compile()
    
    def process_application(self, application_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理完整的申请流程"""
        initial_state = RecruitmentState(
            applicant_info=application_data.get('applicant_info', {}),
            resume_content=application_data.get('resume_content', ''),
            position_requirements=application_data.get('position_requirements', {}),
            parsed_resume={},
            match_score=0.0,
            screening_result="",
            feedback_message="",
            next_action="",
            interview_questions=[],
            application_status="processing"
        )
        
        # 执行工作流
        final_state = self.workflow.invoke(initial_state)
        
        return {
            "final_state": final_state,
            "processing_time": datetime.now().isoformat(),
            "workflow_completed": True
        }

# 导出主要类
__all__ = [
    'RecruitmentWorkflow',
    'RecruitmentState',
    'ResumeParserNode',
    'MatchingScorerNode',
    'InterviewSchedulerNode',
    'NotificationSenderNode'
]