"""
LLM Client Module (简化版)
专为本地Qwen3-8B模型设计的客户端封装
提供统一的API接口用于招聘筛选系统
"""

import os
import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from functools import lru_cache
from dotenv import load_dotenv

# 导入本地模型客户端
from .local_llm_client import LocalLLMClient, get_local_llm_client

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """LLM响应数据结构"""
    content: str
    tokens_used: int
    model: str
    finish_reason: str
    raw_response: Dict[str, Any]


class LLMClient:
    """简化版LLM客户端 - 专为本地模型设计"""
    
    def __init__(
        self,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        timeout: int = 30,
        local_model_name: str = "qwen3_8b"
    ):
        """
        初始化本地LLM客户端
        
        Args:
            temperature: 温度参数
            max_tokens: 最大token数
            timeout: 请求超时时间
            local_model_name: 本地模型名称
        """
        # 直接使用本地模型配置
        self.local_model_name = local_model_name or os.getenv("LOCAL_MODEL_NAME", "qwen3_8b")
        self.device = os.getenv("LOCAL_MODEL_DEVICE", "cuda")
        
        # 初始化参数
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        
        # 初始化本地模型客户端
        self.local_client = get_local_llm_client(self.local_model_name)
        self.model = self.local_model_name
        
        logger.info(f"本地LLM客户端初始化完成 - 模型: {self.model}, 设备: {self.device}")
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        functions: Optional[List[Dict]] = None,
        function_call: Optional[str] = None
    ) -> LLMResponse:
        """
        聊天完成API调用（本地模型版本）
        
        Args:
            messages: 消息列表
            functions: 可用函数列表（本地模型可能不支持）
            function_call: 函数调用指令
            
        Returns:
            LLMResponse: 响应对象
        """
        try:
            # 使用本地模型
            local_response = self.local_client.chat_completion(messages, functions, function_call)
            return LLMResponse(
                content=local_response.content,
                tokens_used=local_response.tokens_used,
                model=local_response.model,
                finish_reason=local_response.finish_reason,
                raw_response=local_response.raw_response
            )
        except Exception as e:
            logger.error(f"本地模型聊天完成调用失败: {str(e)}")
            raise
    
    @lru_cache(maxsize=100)
    def analyze_job_description(self, jd_text: str) -> Dict[str, Any]:
        """
        分析职位描述，提取关键要求
        
        Args:
            jd_text: 职位描述文本
            
        Returns:
            Dict: 分析结果
        """
        # 使用本地模型分析
        return self.local_client.analyze_job_description(jd_text)
    
    def match_candidate_to_jd(
        self,
        resume_info: Dict[str, Any],
        jd_analysis: Dict[str, Any],
        match_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        匹配候选人和职位描述
        
        Args:
            resume_info: 简历信息
            jd_analysis: 职位描述分析结果
            match_threshold: 匹配阈值
            
        Returns:
            Dict: 匹配结果和评分
        """
        # 使用本地模型匹配
        return self.local_client.match_candidate_to_jd(resume_info, jd_analysis, match_threshold)


# 全局客户端实例
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """获取全局LLM客户端实例"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


# 便捷函数
def analyze_jd(jd_text: str) -> Dict[str, Any]:
    """便捷函数：分析职位描述"""
    client = get_llm_client()
    return client.analyze_job_description(jd_text)


def match_candidate(resume_info: Dict[str, Any], jd_analysis: Dict[str, Any]) -> Dict[str, Any]:
    """便捷函数：匹配候选人"""
    client = get_llm_client()
    return client.match_candidate_to_jd(resume_info, jd_analysis)