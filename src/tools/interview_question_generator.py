"""
Interview Question Generation Module
AI面试问题生成模块
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import json
import random
from datetime import datetime

from ..tools.llm_client import get_llm_client
from ..tools.document_parser import parse_single_resume

logger = logging.getLogger(__name__)


class QuestionType(Enum):
    """问题类型枚举"""
    TECHNICAL = "technical"          # 技术问题
    BEHAVIORAL = "behavioral"        # 行为问题
    SITUATIONAL = "situational"      # 情景问题
    SYSTEM_DESIGN = "system_design"  # 系统设计
    CODING = "coding"               # 编程题


class DifficultyLevel(Enum):
    """难度等级枚举"""
    EASY = "easy"
    MEDIUM = "medium" 
    HARD = "hard"


@dataclass
class InterviewQuestion:
    """面试问题数据结构"""
    question_id: str
    question_text: str
    question_type: QuestionType
    difficulty: DifficultyLevel
    expected_duration: int  # 预期回答时间(秒)
    topics: List[str]       # 涉及的知识点
    follow_up_questions: List[str]  # 追问问题
    evaluation_criteria: List[str]  # 评估标准
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


@dataclass  
class QuestionGenerationStrategy:
    """问题生成策略"""
    position: str
    jd_analysis: Dict[str, Any]
    resume_info: Dict[str, Any]
    question_types: List[QuestionType]
    difficulty_distribution: Dict[DifficultyLevel, float]  # 难度分布比例
    total_questions: int = 10
    include_follow_ups: bool = True


class InterviewQuestionGenerator:
    """面试问题生成器"""
    
    def __init__(self):
        self.llm_client = get_llm_client()
        self.question_templates = self._load_question_templates()
        
    def _load_question_templates(self) -> Dict[str, List[str]]:
        """加载问题模板"""
        return {
            "technical": [
                "请解释{topic}的核心概念和原理",
                "描述你在{topic}方面的项目经验",
                "如何解决{topic}相关的技术挑战？",
                "谈谈你对{topic}最新发展的看法"
            ],
            "behavioral": [
                "描述一个你遇到的{situation}情况，你是如何处理的？",
                "举例说明你是如何{behavior}的",
                "分享一次你{achievement}的经历",
                "当你面临{challenge}时，你的应对策略是什么？"
            ],
            "situational": [
                "如果你在项目中遇到{scenario}，你会怎么处理？",
                "假设你需要{task}，你会采取什么方法？",
                "面对{situation}这样的情况，你的解决方案是什么？"
            ]
        }
    
    def generate_questions(
        self,
        strategy: QuestionGenerationStrategy
    ) -> List[InterviewQuestion]:
        """
        根据策略生成面试问题
        
        Args:
            strategy: 生成策略
            
        Returns:
            List[InterviewQuestion]: 生成的问题列表
        """
        logger.info(f"开始生成面试问题，职位: {strategy.position}")
        
        questions = []
        
        # 按难度分布生成问题
        for difficulty, ratio in strategy.difficulty_distribution.items():
            count = int(strategy.total_questions * ratio)
            difficulty_questions = self._generate_questions_by_difficulty(
                strategy, difficulty, count
            )
            questions.extend(difficulty_questions)
        
        # 确保总数正确（处理四舍五入误差）
        while len(questions) < strategy.total_questions:
            # 补充中等难度问题
            additional = self._generate_questions_by_difficulty(
                strategy, DifficultyLevel.MEDIUM, 1
            )
            questions.extend(additional)
        
        # 打乱问题顺序
        random.shuffle(questions)
        
        logger.info(f"成功生成 {len(questions)} 个面试问题")
        return questions[:strategy.total_questions]
    
    def _generate_questions_by_difficulty(
        self,
        strategy: QuestionGenerationStrategy,
        difficulty: DifficultyLevel,
        count: int
    ) -> List[InterviewQuestion]:
        """按难度生成指定数量的问题"""
        questions = []
        
        # 分配不同类型问题的数量
        type_counts = self._distribute_question_types(
            strategy.question_types, count
        )
        
        for question_type, type_count in type_counts.items():
            if type_count > 0:
                type_questions = self._generate_questions_by_type(
                    strategy, question_type, difficulty, type_count
                )
                questions.extend(type_questions)
        
        return questions
    
    def _distribute_question_types(
        self,
        question_types: List[QuestionType],
        total_count: int
    ) -> Dict[QuestionType, int]:
        """分配各类型问题数量"""
        if not question_types:
            question_types = [QuestionType.TECHNICAL]
        
        # 基础分配（均匀分布）
        base_count = total_count // len(question_types)
        remainder = total_count % len(question_types)
        
        distribution = {}
        for i, qtype in enumerate(question_types):
            count = base_count + (1 if i < remainder else 0)
            distribution[qtype] = count
        
        return distribution
    
    def _generate_questions_by_type(
        self,
        strategy: QuestionGenerationStrategy,
        question_type: QuestionType,
        difficulty: DifficultyLevel,
        count: int
    ) -> List[InterviewQuestion]:
        """按类型生成问题"""
        questions = []
        
        for i in range(count):
            try:
                # 生成单个问题
                question = self._generate_single_question(
                    strategy, question_type, difficulty, i
                )
                questions.append(question)
            except Exception as e:
                logger.error(f"生成问题失败: {str(e)}")
                # 生成备用问题
                fallback_question = self._create_fallback_question(
                    question_type, difficulty
                )
                questions.append(fallback_question)
        
        return questions
    
    def _generate_single_question(
        self,
        strategy: QuestionGenerationStrategy,
        question_type: QuestionType,
        difficulty: DifficultyLevel,
        index: int
    ) -> InterviewQuestion:
        """生成单个面试问题"""
        
        # 构造提示词
        prompt = self._construct_generation_prompt(
            strategy, question_type, difficulty, index
        )
        
        # 调用LLM生成问题
        response = self.llm_client.generate_response(prompt)
        
        # 解析响应
        question_data = self._parse_question_response(response.content, question_type)
        
        # 创建问题对象
        question = InterviewQuestion(
            question_id=f"q_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{index}",
            question_text=question_data["question_text"],
            question_type=question_type,
            difficulty=difficulty,
            expected_duration=question_data["expected_duration"],
            topics=question_data["topics"],
            follow_up_questions=question_data["follow_up_questions"],
            evaluation_criteria=question_data["evaluation_criteria"]
        )
        
        return question
    
    def _construct_generation_prompt(
        self,
        strategy: QuestionGenerationStrategy,
        question_type: QuestionType,
        difficulty: DifficultyLevel,
        index: int
    ) -> str:
        """构造问题生成提示词"""
        
        jd_summary = self._summarize_jd(strategy.jd_analysis)
        resume_summary = self._summarize_resume(strategy.resume_info)
        
        prompt = f"""
你是一个资深的技术面试官，请为以下场景生成一个高质量的面试问题：

**职位信息:**
{strategy.position}

**职位要求摘要:**
{jd_summary}

**候选人背景:**
{resume_summary}

**要求:**
- 问题类型: {question_type.value}
- 难度等级: {difficulty.value}
- 这是第 {index + 1} 个问题

请严格按照以下JSON格式回复：

{{
    "question_text": "具体的问题内容",
    "expected_duration": 120,
    "topics": ["相关知识点1", "相关知识点2"],
    "follow_up_questions": ["追问问题1", "追问问题2"],
    "evaluation_criteria": ["评估标准1", "评估标准2"]
}}

问题应该:
1. 与职位要求高度相关
2. 能够有效评估候选人的{difficulty.value}级别能力
3. 具有一定的开放性和深度
4. 便于进行有效的追问和深入探讨
"""
        
        return prompt.strip()
    
    def _parse_question_response(
        self,
        response_text: str,
        question_type: QuestionType
    ) -> Dict[str, Any]:
        """解析LLM生成的问题响应"""
        try:
            # 尝试解析JSON
            if response_text.startswith('{'):
                question_data = json.loads(response_text)
            else:
                # 如果不是JSON格式，尝试提取信息
                question_data = self._extract_question_from_text(
                    response_text, question_type
                )
            
            # 验证必要字段
            required_fields = ["question_text", "expected_duration", "topics"]
            for field in required_fields:
                if field not in question_data:
                    raise ValueError(f"缺少必要字段: {field}")
            
            # 设置默认值
            question_data.setdefault("follow_up_questions", [])
            question_data.setdefault("evaluation_criteria", [])
            
            return question_data
            
        except Exception as e:
            logger.error(f"解析问题响应失败: {str(e)}")
            # 返回默认问题结构
            return self._get_default_question_data(question_type)
    
    def _extract_question_from_text(
        self,
        text: str,
        question_type: QuestionType
    ) -> Dict[str, Any]:
        """从非结构化文本中提取问题信息"""
        lines = text.strip().split('\n')
        
        # 提取问题文本（通常是第一行）
        question_text = ""
        for line in lines:
            line = line.strip()
            if line and not line.startswith('{') and not line.startswith('"'):
                question_text = line
                break
        
        if not question_text:
            question_text = f"请谈谈您在{question_type.value}方面的经验和见解"
        
        return {
            "question_text": question_text,
            "expected_duration": 120,
            "topics": [question_type.value],
            "follow_up_questions": [],
            "evaluation_criteria": ["相关性", "深度", "逻辑性"]
        }
    
    def _get_default_question_data(self, question_type: QuestionType) -> Dict[str, Any]:
        """获取默认问题数据"""
        defaults = {
            QuestionType.TECHNICAL: {
                "question_text": "请介绍您最擅长的技术领域和相关项目经验",
                "expected_duration": 180,
                "topics": ["技术能力", "项目经验"],
                "follow_up_questions": [
                    "能详细介绍一下其中最具挑战性的部分吗？",
                    "在这个项目中您遇到了哪些技术难点？"
                ],
                "evaluation_criteria": ["技术深度", "实践经验", "问题解决能力"]
            },
            QuestionType.BEHAVIORAL: {
                "question_text": "描述一次您在团队合作中遇到冲突的情况，您是如何处理的？",
                "expected_duration": 150,
                "topics": ["团队合作", "冲突解决", "沟通能力"],
                "follow_up_questions": [
                    "您认为这次处理方式的效果如何？",
                    "如果重新来过，您会有什么不同的做法？"
                ],
                "evaluation_criteria": ["沟通能力", "情商", "解决问题的方法"]
            },
            QuestionType.SITUATIONAL: {
                "question_text": "如果您发现项目进度严重滞后，您会采取什么措施？",
                "expected_duration": 150,
                "topics": ["项目管理", "危机处理", "决策能力"],
                "follow_up_questions": [
                    "您会如何平衡质量和进度的关系？",
                    "在这种情况下如何与团队成员沟通？"
                ],
                "evaluation_criteria": ["分析能力", "决策质量", "执行力"]
            }
        }
        
        return defaults.get(question_type, {
            "question_text": "请做一个简单的自我介绍",
            "expected_duration": 120,
            "topics": ["基本情况"],
            "follow_up_questions": [],
            "evaluation_criteria": ["表达能力", "逻辑性"]
        })
    
    def _summarize_jd(self, jd_analysis: Dict[str, Any]) -> str:
        """总结职位描述"""
        if not jd_analysis:
            return "未提供详细职位信息"
        
        summary_parts = []
        
        if jd_analysis.get("title"):
            summary_parts.append(f"职位: {jd_analysis['title']}")
        
        if jd_analysis.get("required_skills"):
            skills = ", ".join(jd_analysis["required_skills"][:5])
            summary_parts.append(f"核心技能: {skills}")
        
        if jd_analysis.get("experience_years"):
            summary_parts.append(f"经验要求: {jd_analysis['experience_years']}年")
        
        return "; ".join(summary_parts) if summary_parts else "通用技术岗位"
    
    def _summarize_resume(self, resume_info: Dict[str, Any]) -> str:
        """总结简历信息"""
        if not resume_info:
            return "候选人信息待补充"
        
        summary_parts = []
        
        # 提取基本信息
        name = resume_info.get("name", "候选人")
        summary_parts.append(f"姓名: {name}")
        
        # 提取工作经验
        if resume_info.get("work_experience"):
            exp_count = len(resume_info["work_experience"])
            summary_parts.append(f"工作经历: {exp_count}段")
        
        # 提取技能
        if resume_info.get("skills"):
            skills = ", ".join(resume_info["skills"][:3])
            summary_parts.append(f"主要技能: {skills}")
        
        # 提取教育背景
        if resume_info.get("education"):
            edu = resume_info["education"][0] if isinstance(resume_info["education"], list) else resume_info["education"]
            summary_parts.append(f"学历: {edu}")
        
        return "; ".join(summary_parts) if summary_parts else "标准候选人背景"
    
    def _create_fallback_question(
        self,
        question_type: QuestionType,
        difficulty: DifficultyLevel
    ) -> InterviewQuestion:
        """创建备用问题"""
        default_data = self._get_default_question_data(question_type)
        
        return InterviewQuestion(
            question_id=f"fallback_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            question_text=default_data["question_text"],
            question_type=question_type,
            difficulty=difficulty,
            expected_duration=default_data["expected_duration"],
            topics=default_data["topics"],
            follow_up_questions=default_data["follow_up_questions"],
            evaluation_criteria=default_data["evaluation_criteria"]
        )


# 便捷函数
def generate_interview_questions(
    position: str,
    jd_analysis: Dict[str, Any],
    resume_info: Dict[str, Any],
    total_questions: int = 10
) -> List[InterviewQuestion]:
    """
    便捷函数：生成面试问题
    
    Args:
        position: 职位名称
        jd_analysis: 职位描述分析结果
        resume_info: 简历信息
        total_questions: 总问题数
        
    Returns:
        List[InterviewQuestion]: 面试问题列表
    """
    generator = InterviewQuestionGenerator()
    
    # 创建生成策略
    strategy = QuestionGenerationStrategy(
        position=position,
        jd_analysis=jd_analysis,
        resume_info=resume_info,
        question_types=[
            QuestionType.TECHNICAL,
            QuestionType.BEHAVIORAL,
            QuestionType.SITUATIONAL
        ],
        difficulty_distribution={
            DifficultyLevel.EASY: 0.3,
            DifficultyLevel.MEDIUM: 0.5,
            DifficultyLevel.HARD: 0.2
        },
        total_questions=total_questions
    )
    
    return generator.generate_questions(strategy)