"""
Interview Evaluation Module
面试评估打分模块
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import json

from ..tools.llm_client import get_llm_client

logger = logging.getLogger(__name__)


class EvaluationDimension(Enum):
    """评估维度枚举"""
    TECHNICAL_SKILL = "technical_skill"        # 技术技能
    COMMUNICATION = "communication"           # 沟通表达
    PROBLEM_SOLVING = "problem_solving"       # 问题解决
    ADAPTABILITY = "adaptability"            # 适应能力
    LEARNING_ABILITY = "learning_ability"     # 学习能力
    TEAMWORK = "teamwork"                    # 团队协作
    LEADERSHIP = "leadership"                # 领导力


class ScoreLevel(Enum):
    """评分等级枚举"""
    POOR = 1      # 差 (1分)
    FAIR = 2      # 一般 (2分)
    GOOD = 3      # 良好 (3分)
    VERY_GOOD = 4 # 很好 (4分)
    EXCELLENT = 5 # 优秀 (5分)


@dataclass
class DimensionScore:
    """维度评分"""
    dimension: EvaluationDimension
    score: float  # 1-5分
    weight: float  # 权重 (0-1)
    comments: List[str]  # 评语列表
    evidence: List[str]  # 支撑证据


@dataclass
class QuestionEvaluation:
    """问题评估结果"""
    question_id: str
    question_text: str
    candidate_response: str
    dimension_scores: List[DimensionScore]
    overall_score: float
    feedback: str
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class InterviewEvaluation:
    """整体面试评估"""
    session_id: str
    candidate_id: str
    position: str
    total_questions: int
    evaluated_questions: List[QuestionEvaluation]
    dimension_averages: Dict[EvaluationDimension, float]
    overall_score: float
    strengths: List[str]
    areas_for_improvement: List[str]
    recommendations: List[str]
    evaluation_time: datetime = None
    
    def __post_init__(self):
        if self.evaluation_time is None:
            self.evaluation_time = datetime.now()


class EvaluationCriteria:
    """评估标准"""
    
    def __init__(self):
        self.dimension_weights = {
            EvaluationDimension.TECHNICAL_SKILL: 0.40,
            EvaluationDimension.COMMUNICATION: 0.25,
            EvaluationDimension.PROBLEM_SOLVING: 0.20,
            EvaluationDimension.ADAPTABILITY: 0.10,
            EvaluationDimension.LEARNING_ABILITY: 0.05
        }
        
        self.scoring_guidelines = {
            ScoreLevel.POOR: "完全不满足要求，存在明显缺陷",
            ScoreLevel.FAIR: "基本满足要求，但有较多不足",
            ScoreLevel.GOOD: "较好满足要求，有一些亮点",
            ScoreLevel.VERY_GOOD: "很好地满足要求，表现突出",
            ScoreLevel.EXCELLENT: "完美满足要求，表现卓越"
        }


class InterviewEvaluator:
    """面试评估器"""
    
    def __init__(self):
        self.llm_client = get_llm_client()
        self.criteria = EvaluationCriteria()
        self.evaluation_history = []
    
    def evaluate_question_response(
        self,
        question: str,
        candidate_response: str,
        position_requirements: Dict[str, Any]
    ) -> QuestionEvaluation:
        """
        评估单个问题的回答
        
        Args:
            question: 面试问题
            candidate_response: 候选人回答
            position_requirements: 职位要求
            
        Returns:
            QuestionEvaluation: 问题评估结果
        """
        logger.info(f"开始评估问题: {question[:50]}...")
        
        try:
            # 构造评估提示词
            prompt = self._construct_evaluation_prompt(
                question, candidate_response, position_requirements
            )
            
            # 调用LLM进行评估
            response = self.llm_client.generate_response(prompt)
            
            # 解析评估结果
            evaluation_data = self._parse_evaluation_response(response.content)
            
            # 创建评估对象
            evaluation = QuestionEvaluation(
                question_id=f"eval_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                question_text=question,
                candidate_response=candidate_response,
                dimension_scores=evaluation_data["dimension_scores"],
                overall_score=evaluation_data["overall_score"],
                feedback=evaluation_data["feedback"]
            )
            
            logger.info(f"问题评估完成，总分: {evaluation.overall_score}")
            return evaluation
            
        except Exception as e:
            logger.error(f"评估问题失败: {str(e)}")
            # 返回默认评估
            return self._create_default_evaluation(
                question, candidate_response
            )
    
    def evaluate_entire_interview(
        self,
        question_evaluations: List[QuestionEvaluation],
        session_id: str,
        candidate_id: str,
        position: str
    ) -> InterviewEvaluation:
        """
        评估整个面试表现
        
        Args:
            question_evaluations: 各问题评估结果
            session_id: 会话ID
            candidate_id: 候选人ID
            position: 职位名称
            
        Returns:
            InterviewEvaluation: 整体评估结果
        """
        logger.info("开始整体面试评估")
        
        try:
            # 计算各维度平均分
            dimension_averages = self._calculate_dimension_averages(
                question_evaluations
            )
            
            # 计算总体分数
            overall_score = self._calculate_overall_score(
                question_evaluations, dimension_averages
            )
            
            # 生成综合评价
            summary_evaluation = self._generate_summary_evaluation(
                question_evaluations, dimension_averages, overall_score
            )
            
            # 创建整体评估对象
            interview_evaluation = InterviewEvaluation(
                session_id=session_id,
                candidate_id=candidate_id,
                position=position,
                total_questions=len(question_evaluations),
                evaluated_questions=question_evaluations,
                dimension_averages=dimension_averages,
                overall_score=overall_score,
                strengths=summary_evaluation["strengths"],
                areas_for_improvement=summary_evaluation["weaknesses"],
                recommendations=summary_evaluation["recommendations"]
            )
            
            # 记录到历史
            self.evaluation_history.append(interview_evaluation)
            
            logger.info(f"面试评估完成，总体得分: {overall_score:.2f}")
            return interview_evaluation
            
        except Exception as e:
            logger.error(f"整体评估失败: {str(e)}")
            raise
    
    def _construct_evaluation_prompt(
        self,
        question: str,
        response: str,
        position_requirements: Dict[str, Any]
    ) -> str:
        """构造评估提示词"""
        
        position_summary = self._summarize_position_requirements(position_requirements)
        
        prompt = f"""
作为资深面试官，请评估以下面试问答的质量：

**职位要求摘要:**
{position_summary}

**面试问题:**
{question}

**候选人回答:**
{response}

请按照以下维度进行详细评估，每个维度给出1-5分的评分：

1. 技术技能 (Technical Skill) - 专业知识和实操能力
2. 沟通表达 (Communication) - 表达清晰度和逻辑性
3. 问题解决 (Problem Solving) - 分析问题和解决思路
4. 适应能力 (Adaptability) - 应变和学习新事物的能力
5. 学习能力 (Learning Ability) - 学习意愿和成长潜力

请严格按照以下JSON格式回复：

{{
    "dimension_scores": [
        {{
            "dimension": "technical_skill",
            "score": 4.2,
            "weight": 0.4,
            "comments": ["技术理解深入", "有实际项目经验"],
            "evidence": ["提到了具体的框架使用", "给出了优化方案"]
        }}
    ],
    "overall_score": 4.1,
    "feedback": "候选人在技术方面表现出色，能够清晰阐述复杂概念，在问题解决思路上也有不错的表现。建议在沟通表达方面进一步加强。"
}}

评分标准：
5分 - 卓越：完美满足要求，表现突出
4分 - 优秀：很好满足要求，有明显亮点
3分 - 良好：基本满足要求，表现稳定
2分 - 一般：部分满足要求，有待改进
1分 - 较差：很少满足要求，存在明显不足
"""
        
        return prompt.strip()
    
    def _parse_evaluation_response(self, response_text: str) -> Dict[str, Any]:
        """解析评估响应"""
        try:
            if response_text.startswith('{'):
                evaluation_data = json.loads(response_text)
            else:
                # 从文本中提取信息
                evaluation_data = self._extract_evaluation_from_text(response_text)
            
            # 转换维度评分对象
            dimension_scores = []
            for score_data in evaluation_data.get("dimension_scores", []):
                dimension_score = DimensionScore(
                    dimension=EvaluationDimension(score_data["dimension"]),
                    score=score_data["score"],
                    weight=score_data["weight"],
                    comments=score_data.get("comments", []),
                    evidence=score_data.get("evidence", [])
                )
                dimension_scores.append(dimension_score)
            
            evaluation_data["dimension_scores"] = dimension_scores
            return evaluation_data
            
        except Exception as e:
            logger.error(f"解析评估响应失败: {str(e)}")
            return self._get_default_evaluation_data()
    
    def _extract_evaluation_from_text(self, text: str) -> Dict[str, Any]:
        """从文本中提取评估信息"""
        lines = text.strip().split('\n')
        
        # 简单的分数提取逻辑
        scores = []
        current_dimension = None
        
        for line in lines:
            line = line.strip()
            if ':' in line and any(dim.value in line.lower() for dim in EvaluationDimension):
                # 提取维度和分数
                parts = line.split(':')
                if len(parts) >= 2:
                    dimension_name = parts[0].strip().lower()
                    score_part = parts[1].strip()
                    # 提取数字分数
                    import re
                    score_match = re.search(r'(\d+\.?\d*)', score_part)
                    if score_match:
                        score = float(score_match.group(1))
                        scores.append({
                            "dimension": dimension_name,
                            "score": min(max(score, 1.0), 5.0),
                            "weight": 0.2,
                            "comments": [f"基于文本分析的评估"],
                            "evidence": [line[:100]]
                        })
        
        # 计算总体分数
        overall_score = sum(s["score"] for s in scores) / len(scores) if scores else 3.0
        
        return {
            "dimension_scores": scores,
            "overall_score": overall_score,
            "feedback": "基于文本分析的综合评估"
        }
    
    def _calculate_dimension_averages(
        self,
        question_evaluations: List[QuestionEvaluation]
    ) -> Dict[EvaluationDimension, float]:
        """计算各维度平均分"""
        dimension_totals = {}
        dimension_counts = {}
        
        # 累计各维度分数
        for q_eval in question_evaluations:
            for dim_score in q_eval.dimension_scores:
                dim = dim_score.dimension
                if dim not in dimension_totals:
                    dimension_totals[dim] = 0.0
                    dimension_counts[dim] = 0
                
                dimension_totals[dim] += dim_score.score
                dimension_counts[dim] += 1
        
        # 计算平均分
        averages = {}
        for dim in dimension_totals:
            averages[dim] = dimension_totals[dim] / dimension_counts[dim]
        
        return averages
    
    def _calculate_overall_score(
        self,
        question_evaluations: List[QuestionEvaluation],
        dimension_averages: Dict[EvaluationDimension, float]
    ) -> float:
        """计算总体分数"""
        # 方法1: 基于问题评估的加权平均
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for q_eval in question_evaluations:
            # 使用问题的权重（可以根据问题重要性调整）
            question_weight = 1.0  # 简化处理，所有问题权重相同
            total_weighted_score += q_eval.overall_score * question_weight
            total_weight += question_weight
        
        if total_weight > 0:
            weighted_average = total_weighted_score / total_weight
        else:
            weighted_average = 3.0
        
        # 方法2: 基于维度权重的加权平均
        dimension_weighted_score = 0.0
        total_dimension_weight = 0.0
        
        for dim, avg_score in dimension_averages.items():
            weight = self.criteria.dimension_weights.get(dim, 0.2)
            dimension_weighted_score += avg_score * weight
            total_dimension_weight += weight
        
        if total_dimension_weight > 0:
            dimension_average = dimension_weighted_score / total_dimension_weight
        else:
            dimension_average = 3.0
        
        # 综合两种方法（可以调整比例）
        overall_score = 0.6 * weighted_average + 0.4 * dimension_average
        return round(overall_score, 2)
    
    def _generate_summary_evaluation(
        self,
        question_evaluations: List[QuestionEvaluation],
        dimension_averages: Dict[EvaluationDimension, float],
        overall_score: float
    ) -> Dict[str, List[str]]:
        """生成总结评估"""
        
        # 提取所有评语和证据
        all_comments = []
        all_evidence = []
        
        for q_eval in question_evaluations:
            for dim_score in q_eval.dimension_scores:
                all_comments.extend(dim_score.comments)
                all_evidence.extend(dim_score.evidence)
        
        # 分析强项和弱项
        strengths = []
        weaknesses = []
        
        for dimension, average_score in dimension_averages.items():
            if average_score >= 4.0:
                strengths.append(f"{dimension.value}: {average_score:.1f}分 - 表现优秀")
            elif average_score <= 2.5:
                weaknesses.append(f"{dimension.value}: {average_score:.1f}分 - 需要改进")
        
        # 生成建议
        recommendations = []
        if overall_score >= 4.0:
            recommendations.append("强烈推荐进入下一轮面试")
        elif overall_score >= 3.0:
            recommendations.append("建议进入下一轮面试")
        else:
            recommendations.append("暂不建议继续推进")
        
        # 添加具体改进建议
        if weaknesses:
            recommendations.append("建议重点关注以下方面的发展")
        
        return {
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": recommendations
        }
    
    def _summarize_position_requirements(self, requirements: Dict[str, Any]) -> str:
        """总结职位要求"""
        if not requirements:
            return "通用技术岗位"
        
        summary_parts = []
        
        if requirements.get("title"):
            summary_parts.append(f"职位: {requirements['title']}")
        
        if requirements.get("required_skills"):
            skills = ", ".join(requirements["required_skills"][:3])
            summary_parts.append(f"核心技能: {skills}")
        
        if requirements.get("experience_years"):
            summary_parts.append(f"经验要求: {requirements['experience_years']}年")
        
        return "; ".join(summary_parts) if summary_parts else "标准技术岗位"
    
    def _create_default_evaluation(
        self,
        question: str,
        response: str
    ) -> QuestionEvaluation:
        """创建默认评估"""
        default_scores = [
            DimensionScore(
                dimension=EvaluationDimension.TECHNICAL_SKILL,
                score=3.0,
                weight=0.4,
                comments=["基础技术能力达标"],
                evidence=["回答了基本技术问题"]
            ),
            DimensionScore(
                dimension=EvaluationDimension.COMMUNICATION,
                score=3.0,
                weight=0.25,
                comments=["表达基本清晰"],
                evidence=["能够组织语言回答问题"]
            )
        ]
        
        return QuestionEvaluation(
            question_id=f"default_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            question_text=question,
            candidate_response=response,
            dimension_scores=default_scores,
            overall_score=3.0,
            feedback="默认评估结果"
        )
    
    def _get_default_evaluation_data(self) -> Dict[str, Any]:
        """获取默认评估数据"""
        return {
            "dimension_scores": [
                {
                    "dimension": "technical_skill",
                    "score": 3.0,
                    "weight": 0.4,
                    "comments": ["基础评估"],
                    "evidence": ["默认评分"]
                }
            ],
            "overall_score": 3.0,
            "feedback": "系统无法生成详细评估，请人工评审"
        }


# 便捷函数
def evaluate_interview_performance(
    questions_and_responses: List[tuple],
    position_requirements: Dict[str, Any],
    session_id: str,
    candidate_id: str,
    position: str
) -> InterviewEvaluation:
    """
    便捷函数：评估面试表现
    
    Args:
        questions_and_responses: [(问题, 回答)] 列表
        position_requirements: 职位要求
        session_id: 会话ID
        candidate_id: 候选人ID
        position: 职位名称
        
    Returns:
        InterviewEvaluation: 面试评估结果
    """
    evaluator = InterviewEvaluator()
    
    # 逐个评估问题
    question_evaluations = []
    for question, response in questions_and_responses:
        q_eval = evaluator.evaluate_question_response(
            question, response, position_requirements
        )
        question_evaluations.append(q_eval)
    
    # 整体评估
    return evaluator.evaluate_entire_interview(
        question_evaluations, session_id, candidate_id, position
    )


def get_evaluation_template() -> Dict[str, Any]:
    """获取评估模板"""
    return {
        "dimensions": [dim.value for dim in EvaluationDimension],
        "score_levels": {level.value: level.name for level in ScoreLevel},
        "weights": {
            "technical_skill": 0.40,
            "communication": 0.25,
            "problem_solving": 0.20,
            "adaptability": 0.10,
            "learning_ability": 0.05
        }
    }