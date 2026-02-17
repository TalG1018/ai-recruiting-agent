"""
Mock LLM客户端 - 用于测试和降级场景
Mock LLM Client for testing and fallback scenarios
"""
import json
import random
from typing import List, Dict, Any

class MockLLMClient:
    """模拟LLM客户端"""
    
    def __init__(self):
        self.is_available = True
    
    def chat_completion(self, prompt: str, **kwargs) -> str:
        """模拟聊天完成"""
        # 根据提示词类型返回相应的模拟响应
        if "简历" in prompt and "JSON" in prompt:
            return self._mock_resume_parsing()
        elif "匹配度" in prompt and "评分" in prompt:
            return self._mock_matching_score()
        elif "面试问题" in prompt:
            return self._mock_interview_questions()
        else:
            return self._mock_general_response()
    
    def _mock_resume_parsing(self) -> str:
        """模拟简历解析响应"""
        mock_response = {
            "personal_info": {
                "name": "张三",
                "email": "zhangsan@example.com",
                "phone": "13800138000",
                "location": "北京"
            },
            "work_experience": [
                {
                    "company": "某科技公司",
                    "position": "高级软件工程师",
                    "duration": "2020-2024",
                    "responsibilities": ["负责核心系统开发", "带领团队完成项目"],
                    "achievements": ["提升系统性能30%", "获得年度优秀员工"]
                }
            ],
            "education": [
                {
                    "institution": "清华大学",
                    "degree": "硕士",
                    "major": "计算机科学",
                    "graduation_year": "2020"
                }
            ],
            "skills": {
                "technical_skills": ["Python", "Java", "机器学习"],
                "soft_skills": ["团队协作", "沟通能力"]
            },
            "summary": "经验丰富的软件工程师，擅长后端开发和系统架构设计"
        }
        return json.dumps(mock_response, ensure_ascii=False, indent=2)
    
    def _mock_matching_score(self) -> str:
        """模拟匹配度评分响应"""
        score = random.randint(70, 95)
        return f"""
        匹配度评分: {score}
        优势: [技术能力强, 经验丰富, 学习能力突出]
        待提升: [行业经验可以更丰富, 项目管理经验待加强]
        建议: 建议安排技术面试深入了解
        """
    
    def _mock_interview_questions(self) -> str:
        """模拟面试问题生成"""
        questions = [
            "1. 请介绍一个您最自豪的技术项目",
            "2. 遇到技术难题时您通常如何解决？",
            "3. 您如何看待团队协作和技术领导力？",
            "4. 未来3-5年的职业规划是什么？",
            "5. 为什么选择我们公司？"
        ]
        return "\n".join(questions)
    
    def _mock_general_response(self) -> str:
        """模拟通用响应"""
        responses = [
            "根据您提供的信息，这是一个很好的匹配。",
            "建议进一步了解候选人的具体技能和经验。",
            "这个候选人符合职位的基本要求。",
            "可以考虑安排下一轮面试。"
        ]
        return random.choice(responses)
    
    def is_model_available(self) -> bool:
        """检查模型是否可用"""
        return self.is_available

# 导出类
__all__ = ['MockLLMClient']