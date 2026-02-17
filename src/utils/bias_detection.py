"""
Bias Detection Module
反偏见检测模块，用于识别招聘过程中的潜在偏见
"""
import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from collections import Counter
import statistics

logger = logging.getLogger(__name__)


@dataclass
class BiasDetectionResult:
    """偏见检测结果"""
    bias_detected: bool
    bias_types: List[str]
    confidence_score: float
    details: Dict[str, Any]
    recommendations: List[str]


class BiasDetector:
    """偏见检测器"""
    
    def __init__(self):
        """初始化偏见检测器"""
        # 定义偏见关键词和模式
        self.gender_bias_patterns = {
            'male_dominant': [
                r'\b(?:he|him|his)\b',
                r'\b(?:男性|男同志|先生)\b',
                r'\b(?:man|men|gentleman)\b'
            ],
            'female_dominant': [
                r'\b(?:she|her|hers)\b',
                r'\b(?:女性|女同志|女士)\b',
                r'\b(?:woman|women|lady)\b'
            ]
        }
        
        self.age_bias_patterns = [
            r'\b(?:年轻|年青|青春)\b',
            r'\b(?:老|老年|年纪大)\b',
            r'\b(?:fresh graduate|recent graduate)\b',
            r'\b(?:senior citizen|elderly)\b'
        ]
        
        self.education_bias_patterns = [
            r'\b(?:名校|顶尖大学|985|211)\b',
            r'\b(?:海外留学|国外学历)\b',
            r'\b(?:elite university|prestigious school)\b'
        ]
        
        self.experience_bias_patterns = [
            r'\b(?:经验丰富|资深|专家)\b',
            r'\b(?:新手|初学者|应届)\b',
            r'\b(?:experienced professional|senior level)\b',
            r'\b(?:entry level|junior|new graduate)\b'
        ]
        
        # 敏感词汇列表
        self.sensitive_terms = {
            'gender': ['性别', '男', '女', 'gender', 'male', 'female'],
            'age': ['年龄', '岁数', 'age', 'years old'],
            'marital': ['婚姻', '结婚', '单身', 'marital', 'married', 'single'],
            'pregnancy': ['怀孕', '孕期', 'pregnant', 'maternity'],
            'disability': ['残疾', '障碍', 'disabled', 'handicap'],
            'nationality': ['国籍', '民族', 'foreign', 'international']
        }
    
    def detect_bias_in_text(self, text: str) -> BiasDetectionResult:
        """
        检测文本中的偏见
        
        Args:
            text: 要检测的文本
            
        Returns:
            BiasDetectionResult: 检测结果
        """
        if not text:
            return BiasDetectionResult(
                bias_detected=False,
                bias_types=[],
                confidence_score=0.0,
                details={},
                recommendations=[]
            )
        
        text_lower = text.lower()
        detected_biases = []
        bias_details = {}
        confidence_scores = []
        
        # 检测性别偏见
        gender_bias = self._detect_gender_bias(text_lower)
        if gender_bias['detected']:
            detected_biases.append('gender_bias')
            bias_details['gender_bias'] = gender_bias
            confidence_scores.append(gender_bias['confidence'])
        
        # 检测年龄偏见
        age_bias = self._detect_age_bias(text_lower)
        if age_bias['detected']:
            detected_biases.append('age_bias')
            bias_details['age_bias'] = age_bias
            confidence_scores.append(age_bias['confidence'])
        
        # 检测教育偏见
        education_bias = self._detect_education_bias(text_lower)
        if education_bias['detected']:
            detected_biases.append('education_bias')
            bias_details['education_bias'] = education_bias
            confidence_scores.append(education_bias['confidence'])
        
        # 检测经验偏见
        experience_bias = self._detect_experience_bias(text_lower)
        if experience_bias['detected']:
            detected_biases.append('experience_bias')
            bias_details['experience_bias'] = experience_bias
            confidence_scores.append(experience_bias['confidence'])
        
        # 检测敏感词
        sensitive_word_bias = self._detect_sensitive_words(text_lower)
        if sensitive_word_bias['detected']:
            detected_biases.append('sensitive_words')
            bias_details['sensitive_words'] = sensitive_word_bias
            confidence_scores.append(sensitive_word_bias['confidence'])
        
        # 计算总体置信度
        overall_confidence = (
            statistics.mean(confidence_scores) if confidence_scores else 0.0
        )
        
        # 生成建议
        recommendations = self._generate_recommendations(detected_biases, bias_details)
        
        return BiasDetectionResult(
            bias_detected=len(detected_biases) > 0,
            bias_types=detected_biases,
            confidence_score=overall_confidence,
            details=bias_details,
            recommendations=recommendations
        )
    
    def _detect_gender_bias(self, text: str) -> Dict[str, Any]:
        """检测性别偏见"""
        male_matches = 0
        female_matches = 0
        
        for pattern in self.gender_bias_patterns['male_dominant']:
            male_matches += len(re.findall(pattern, text, re.IGNORECASE))
        
        for pattern in self.gender_bias_patterns['female_dominant']:
            female_matches += len(re.findall(pattern, text, re.IGNORECASE))
        
        # 计算不平衡程度
        total_matches = male_matches + female_matches
        if total_matches == 0:
            return {'detected': False, 'confidence': 0.0}
        
        imbalance_ratio = abs(male_matches - female_matches) / total_matches
        
        return {
            'detected': imbalance_ratio > 0.7,  # 如果某个性别占主导超过70%
            'confidence': min(imbalance_ratio, 1.0),
            'male_mentions': male_matches,
            'female_mentions': female_matches,
            'imbalance_ratio': imbalance_ratio
        }
    
    def _detect_age_bias(self, text: str) -> Dict[str, Any]:
        """检测年龄偏见"""
        matches = 0
        for pattern in self.age_bias_patterns:
            matches += len(re.findall(pattern, text, re.IGNORECASE))
        
        return {
            'detected': matches > 0,
            'confidence': min(matches * 0.3, 1.0),  # 每个匹配增加0.3置信度
            'matches': matches,
            'patterns_found': [pattern for pattern in self.age_bias_patterns 
                             if re.search(pattern, text, re.IGNORECASE)]
        }
    
    def _detect_education_bias(self, text: str) -> Dict[str, Any]:
        """检测教育偏见"""
        matches = 0
        for pattern in self.education_bias_patterns:
            matches += len(re.findall(pattern, text, re.IGNORECASE))
        
        return {
            'detected': matches > 0,
            'confidence': min(matches * 0.4, 1.0),
            'matches': matches
        }
    
    def _detect_experience_bias(self, text: str) -> Dict[str, Any]:
        """检测经验偏见"""
        matches = 0
        for pattern in self.experience_bias_patterns:
            matches += len(re.findall(pattern, text, re.IGNORECASE))
        
        return {
            'detected': matches > 0,
            'confidence': min(matches * 0.3, 1.0),
            'matches': matches
        }
    
    def _detect_sensitive_words(self, text: str) -> Dict[str, Any]:
        """检测敏感词汇"""
        found_categories = []
        found_words = []
        
        for category, words in self.sensitive_terms.items():
            category_matches = []
            for word in words:
                if re.search(r'\b' + re.escape(word) + r'\b', text, re.IGNORECASE):
                    category_matches.append(word)
                    found_words.append(word)
            
            if category_matches:
                found_categories.append(category)
        
        return {
            'detected': len(found_categories) > 0,
            'confidence': min(len(found_words) * 0.2, 1.0),
            'categories': found_categories,
            'words_found': found_words
        }
    
    def _generate_recommendations(
        self, 
        bias_types: List[str], 
        bias_details: Dict[str, Any]
    ) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if 'gender_bias' in bias_types:
            recommendations.append("考虑使用性别中性的语言描述职位要求")
            recommendations.append("避免暗示特定性别的偏好或限制")
        
        if 'age_bias' in bias_types:
            recommendations.append("关注候选人的能力和经验而非年龄")
            recommendations.append("使用年龄包容性的语言")
        
        if 'education_bias' in bias_types:
            recommendations.append("重视技能和实际经验胜过教育背景")
            recommendations.append("避免过度强调学校排名或声誉")
        
        if 'experience_bias' in bias_types:
            recommendations.append("为不同经验水平的候选人提供相应机会")
            recommendations.append("平衡经验和潜力的重要性")
        
        if 'sensitive_words' in bias_types:
            recommendations.append("审查并替换可能引起偏见的敏感词汇")
            recommendations.append("使用更包容和平等的表达方式")
        
        if not recommendations:
            recommendations.append("当前文本未发现明显偏见，继续保持公平原则")
        
        return recommendations
    
    def analyze_matching_results(
        self,
        resume_info: Dict[str, Any],
        jd_requirements: Dict[str, Any],
        match_scores: Dict[str, float]
    ) -> BiasDetectionResult:
        """
        分析匹配结果中的偏见
        
        Args:
            resume_info: 简历信息
            jd_requirements: 职位要求
            match_scores: 匹配分数
            
        Returns:
            BiasDetectionResult: 偏见分析结果
        """
        # 组合相关信息进行分析
        combined_text = ""
        
        # 添加简历信息
        if 'summary' in resume_info:
            combined_text += resume_info['summary'] + " "
        if 'experience' in resume_info:
            combined_text += " ".join(resume_info['experience']) + " "
        
        # 添加职位要求
        if 'responsibilities' in jd_requirements:
            combined_text += " ".join(jd_requirements['responsibilities']) + " "
        
        # 检测偏见
        text_bias_result = self.detect_bias_in_text(combined_text)
        
        # 分析匹配分数的公平性
        fairness_analysis = self._analyze_score_fairness(match_scores)
        
        # 合并结果
        if fairness_analysis['bias_detected']:
            text_bias_result.bias_detected = True
            text_bias_result.bias_types.append('score_fairness')
            text_bias_result.details['score_fairness'] = fairness_analysis
            text_bias_result.confidence_score = max(
                text_bias_result.confidence_score,
                fairness_analysis['confidence']
            )
            text_bias_result.recommendations.extend([
                "审查评分标准的公平性和一致性",
                "确保评分维度覆盖全面且权重合理"
            ])
        
        return text_bias_result
    
    def _analyze_score_fairness(self, match_scores: Dict[str, float]) -> Dict[str, Any]:
        """分析评分的公平性"""
        scores = list(match_scores.values())
        
        if len(scores) < 2:
            return {'bias_detected': False, 'confidence': 0.0}
        
        # 计算分数分布
        mean_score = statistics.mean(scores)
        std_dev = statistics.stdev(scores) if len(scores) > 1 else 0
        
        # 检测极端分数
        extreme_scores = [s for s in scores if s > 0.9 or s < 0.2]
        extreme_ratio = len(extreme_scores) / len(scores)
        
        # 检测分数过于集中
        concentration_score = 1 - (std_dev / max(mean_score, 0.1))  # 标准差相对于均值的比例
        
        bias_detected = extreme_ratio > 0.5 or concentration_score > 0.8
        confidence = max(extreme_ratio, concentration_score)
        
        return {
            'bias_detected': bias_detected,
            'confidence': confidence,
            'mean_score': mean_score,
            'std_deviation': std_dev,
            'extreme_ratio': extreme_ratio,
            'concentration_score': concentration_score,
            'score_distribution': scores
        }


# 全局偏见检测器实例
_bias_detector: Optional[BiasDetector] = None


def get_bias_detector() -> BiasDetector:
    """获取全局偏见检测器实例"""
    global _bias_detector
    if _bias_detector is None:
        _bias_detector = BiasDetector()
    return _bias_detector


# 便捷函数
def detect_bias_in_matching(
    resume_info: Dict[str, Any],
    jd_analysis: Dict[str, Any],
    match_result: Dict[str, Any]
) -> Dict[str, Any]:
    """便捷函数：检测匹配过程中的偏见"""
    detector = get_bias_detector()
    result = detector.analyze_matching_results(resume_info, jd_analysis, match_result)
    
    return {
        'bias_detected': result.bias_detected,
        'bias_types': result.bias_types,
        'confidence_score': result.confidence_score,
        'details': result.details,
        'recommendations': result.recommendations
    }


def detect_bias_in_text(text: str) -> Dict[str, Any]:
    """便捷函数：检测文本中的偏见"""
    detector = get_bias_detector()
    result = detector.detect_bias_in_text(text)
    
    return {
        'bias_detected': result.bias_detected,
        'bias_types': result.bias_types,
        'confidence_score': result.confidence_score,
        'details': result.details,
        'recommendations': result.recommendations
    }