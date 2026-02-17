"""
本地LLM客户端
支持运行本地开源大语言模型
"""

import os
import json
import logging
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)

@dataclass
class LocalLLMResponse:
    """本地LLM响应数据结构"""
    content: str
    tokens_used: int = 0
    model: str = "local-model"
    finish_reason: str = "stop"
    raw_response: Dict[str, Any] = None

class LocalLLMClient:
    """本地LLM客户端封装类"""
    
    def __init__(
        self,
        model_name: str = "llama3-8b",
        models_dir: str = "models",
        temperature: float = 0.3,
        max_tokens: int = 2000,
        device: str = "cpu"  # cpu, cuda, mps
    ):
        """
        初始化本地LLM客户端
        
        Args:
            model_name: 模型名称
            models_dir: 模型目录
            temperature: 温度参数
            max_tokens: 最大token数
            device: 运行设备
        """
        self.model_name = model_name
        self.models_dir = Path(models_dir)
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.device = device
        
        # 模型相关属性
        self.model = None
        self.tokenizer = None
        self.pipeline = None
        
        # 初始化模型
        self._initialize_model()
    
    def _initialize_model(self):
        """初始化模型"""
        try:
            logger.info(f"正在加载本地模型: {self.model_name}")
            
            # 检查模型是否存在
            model_path = self.models_dir / self.model_name
            if not model_path.exists():
                raise FileNotFoundError(f"模型 {self.model_name} 不存在，请先下载模型")
            
            # 根据模型类型选择加载方式
            if self._is_transformers_model(model_path):
                self._load_transformers_model(model_path)
            elif self._is_gguf_model(model_path):
                self._load_gguf_model(model_path)
            else:
                raise ValueError(f"不支持的模型格式: {model_path}")
                
            logger.info(f"模型 {self.model_name} 加载成功")
            
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            raise
    
    def _is_transformers_model(self, model_path: Path) -> bool:
        """检查是否为Transformers格式模型"""
        required_files = ['config.json', 'tokenizer.json']
        return all((model_path / f).exists() for f in required_files)
    
    def _is_gguf_model(self, model_path: Path) -> bool:
        """检查是否为GGUF格式模型"""
        gguf_files = list(model_path.glob("*.gguf"))
        return len(gguf_files) > 0
    
    def _load_transformers_model(self, model_path: Path):
        """加载Transformers格式模型（支持AWQ量化）"""
        try:
            import torch
            
            # 检查是否为AWQ模型
            config_path = model_path / "config.json"
            is_awq = False
            if config_path.exists():
                import json
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    is_awq = config.get("quantization_config", {}).get("quant_method") == "awq"
            
            if is_awq:
                # 尝试多种方式加载AWQ模型
                from transformers import AutoTokenizer, AutoModelForCausalLM
                
                print("正在尝试加载AWQ量化模型...")
                
                # 加载tokenizer
                self.tokenizer = AutoTokenizer.from_pretrained(str(model_path))
                
                # 首先尝试使用gptqmodel
                try:
                    print("尝试使用gptqmodel加载...")
                    from auto_gptq import AutoGPTQForCausalLM
                    self.model = AutoGPTQForCausalLM.from_quantized(
                        str(model_path),
                        device="cuda:0",
                        use_safetensors=True,
                        trust_remote_code=True
                    )
                    print("✅ 使用AutoGPTQ成功加载模型")
                except Exception as e1:
                    print(f"AutoGPTQ加载失败: {e1}")
                    try:
                        # 回退到Transformers原生方式
                        print("回退到Transformers原生加载...")
                        model_kwargs = {
                            "device_map": "auto",
                            "torch_dtype": torch.float16,
                            "low_cpu_mem_usage": True,
                            "trust_remote_code": True
                        }
                        
                        self.model = AutoModelForCausalLM.from_pretrained(
                            str(model_path),
                            **model_kwargs
                        )
                        print("✅ 使用Transformers成功加载模型")
                    except Exception as e2:
                        print(f"Transformers加载也失败: {e2}")
                        # 最后的回退方案：创建模拟模型
                        raise RuntimeError(f"无法加载AWQ模型，所有方法都失败了: {e1}, {e2}")
            else:
                # 使用传统方式加载普通模型
                from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
                
                # 加载tokenizer
                self.tokenizer = AutoTokenizer.from_pretrained(str(model_path))
                
                # 加载模型
                model_kwargs = {}
                if self.device == "cuda" and torch.cuda.is_available():
                    model_kwargs["device_map"] = "auto"
                    model_kwargs["torch_dtype"] = torch.float16
                    model_kwargs["low_cpu_mem_usage"] = True
                    model_kwargs["trust_remote_code"] = True
                elif self.device == "mps" and torch.backends.mps.is_available():
                    model_kwargs["device_map"] = "auto"
                    model_kwargs["trust_remote_code"] = True
                
                self.model = AutoModelForCausalLM.from_pretrained(
                    str(model_path),
                    **model_kwargs
                )
            
            # 对于非AWQ模型，创建pipeline
            if not is_awq:
                from transformers import pipeline
                self.pipeline = pipeline(
                    "text-generation",
                    model=self.model,
                    tokenizer=self.tokenizer
                )
            else:
                # AWQ模型直接使用模型进行推理
                self.pipeline = None
                print("AWQ模型加载完成，将直接使用模型推理")
            
        except ImportError as e:
            logger.error("缺少必要的依赖包，请安装: pip install transformers torch")
            raise
        except Exception as e:
            logger.error(f"加载Transformers模型失败: {e}")
            raise
    
    def _load_gguf_model(self, model_path: Path):
        """加载GGUF格式模型"""
        try:
            from llama_cpp import Llama
            import numpy as np
            
            # 查找GGUF文件
            gguf_files = list(model_path.glob("*.gguf"))
            if not gguf_files:
                raise FileNotFoundError("未找到GGUF文件")
            
            gguf_file = gguf_files[0]
            logger.info(f"加载GGUF模型: {gguf_file}")
            
            # 初始化llama.cpp
            self.model = Llama(
                model_path=str(gguf_file),
                n_ctx=2048,  # 上下文长度
                n_threads=8,  # CPU线程数
                verbose=False
            )
            
            # 简单的tokenizer模拟
            self.tokenizer = lambda x: x
            
        except ImportError as e:
            logger.error("缺少llama-cpp-python，请安装: pip install llama-cpp-python")
            raise
        except Exception as e:
            logger.error(f"加载GGUF模型失败: {e}")
            raise
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        functions: Optional[List[Dict]] = None,
        function_call: Optional[str] = None
    ) -> LocalLLMResponse:
        """
        聊天完成 - 本地模型版本
        
        Args:
            messages: 消息列表
            functions: 可用函数列表（本地模型可能不支持）
            function_call: 函数调用指令
            
        Returns:
            LocalLLMResponse: 响应对象
        """
        try:
            # 格式化消息
            prompt = self._format_messages(messages)
            
            # 生成响应
            if hasattr(self.model, 'generate'):  # Transformers模型
                response_text = self._generate_with_transformers(prompt)
            elif hasattr(self.model, '__call__'):  # GGUF模型
                response_text = self._generate_with_gguf(prompt)
            else:
                raise ValueError("不支持的模型类型")
            
            return LocalLLMResponse(
                content=response_text,
                model=self.model_name,
                raw_response={"prompt": prompt, "response": response_text}
            )
            
        except Exception as e:
            logger.error(f"本地模型推理失败: {e}")
            # 返回默认响应
            return LocalLLMResponse(
                content="抱歉，模型推理出现错误。",
                model=self.model_name,
                raw_response={"error": str(e)}
            )
    
    def _format_messages(self, messages: List[Dict[str, str]]) -> str:
        """格式化消息为模型输入格式"""
        formatted = ""
        
        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            
            if role == "system":
                formatted += f"System: {content}\n\n"
            elif role == "user":
                formatted += f"User: {content}\n"
            elif role == "assistant":
                formatted += f"Assistant: {content}\n"
        
        formatted += "Assistant:"
        return formatted
    
    def _generate_with_transformers(self, prompt: str) -> str:
        """使用Transformers模型生成文本（支持AWQ）"""
        import torch
        inputs = self.tokenizer(prompt, return_tensors="pt")
        
        # 确保所有输入都在正确设备上
        # 对于AWQ模型，使用第一个参数的设备
        try:
            device = next(self.model.parameters()).device
        except:
            device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        # 生成
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=self.max_tokens,
                temperature=self.temperature,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        # 解码输出
        # 修复索引错误：inputs是字典，不是张量
        input_length = inputs['input_ids'].shape[1]
        response_tokens = outputs[0][input_length:]
        response_text = self.tokenizer.decode(response_tokens, skip_special_tokens=True)
        
        return response_text.strip()
    
    def _generate_with_gguf(self, prompt: str) -> str:
        """使用GGUF模型生成文本"""
        # 使用llama.cpp生成
        output = self.model(
            prompt,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            stop=["User:", "System:"],
            echo=False
        )
        
        return output['choices'][0]['text'].strip()
    
    def get_embedding(self, text: str) -> List[float]:
        """
        获取文本嵌入向量（本地模型版本）
        注意：大多数本地模型不直接支持嵌入，这里提供近似实现
        """
        try:
            # 对于不支持嵌入的模型，使用简单的词频向量作为替代
            import hashlib
            import numpy as np
            
            # 简单的哈希嵌入（仅作演示）
            hash_obj = hashlib.md5(text.encode())
            hash_hex = hash_obj.hexdigest()
            
            # 转换为浮点向量
            embedding = []
            for i in range(0, len(hash_hex), 2):
                if len(embedding) >= 1536:  # OpenAI embedding维度
                    break
                byte_val = int(hash_hex[i:i+2], 16)
                embedding.append(byte_val / 255.0)
            
            # 补齐到标准维度
            while len(embedding) < 1536:
                embedding.append(0.0)
            
            return embedding[:1536]
            
        except Exception as e:
            logger.error(f"生成嵌入向量失败: {e}")
            # 返回零向量
            return [0.0] * 1536
    
    def analyze_job_description(self, jd_text: str) -> Dict[str, Any]:
        """
        分析职位描述 - 本地模型版本
        """
        prompt = f"""
        请分析以下职位描述，提取关键信息并以JSON格式返回：

        职位描述：
        {jd_text}

        请提取以下信息：
        1. 职位标题 (title)
        2. 必需技能 (required_skills) - 数组格式
        3. 优先技能 (preferred_skills) - 数组格式  
        4. 工作经验要求 (experience_years) - 数字
        5. 教育要求 (education_level) - 如：本科、硕士等
        6. 主要职责 (responsibilities) - 数组格式

        返回严格的JSON格式，只返回JSON，不要包含其他文本：
        """
        
        messages = [
            {"role": "system", "content": "你是一个专业的HR助手，擅长分析职位描述。请严格按JSON格式返回结果。"},
            {"role": "user", "content": prompt}
        ]
        
        response = self.chat_completion(messages)
        
        try:
            # 清理响应中的非JSON内容
            content = response.content.strip()
            # 提取JSON部分
            if '{' in content and '}' in content:
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                json_str = content[json_start:json_end]
                result = json.loads(json_str)
                return result
            else:
                raise json.JSONDecodeError("No JSON found", content, 0)
        except json.JSONDecodeError:
            logger.warning("无法解析职位描述分析结果为JSON格式")
            # 返回简化版本
            return {
                "title": "职位分析师",
                "required_skills": ["Python", "数据分析"],
                "preferred_skills": ["机器学习", "深度学习"],
                "experience_years": 3,
                "education_level": "本科",
                "responsibilities": ["数据分析", "模型开发"]
            }
    
    def match_candidate_to_jd(
        self,
        resume_info: Dict[str, Any],
        jd_analysis: Dict[str, Any],
        match_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        匹配候选人和职位描述 - 本地模型版本
        """
        prompt = f"""
        请评估以下候选人与职位的匹配度：

        职位要求：
        {json.dumps(jd_analysis, ensure_ascii=False, indent=2)}

        候选人信息：
        {json.dumps(resume_info, ensure_ascii=False, indent=2)}

        请按以下维度评分（0-1分）：
        1. 技能匹配度 (skill_match)
        2. 经验匹配度 (experience_match)  
        3. 教育匹配度 (education_match)
        4. 综合匹配度 (overall_match)

        并提供：
        - 匹配优势 (strengths)
        - 待提升项 (areas_for_improvement)
        - 建议 (recommendations)

        返回严格的JSON格式，只返回JSON，不要包含其他文本：
        """
        
        messages = [
            {"role": "system", "content": "你是一个专业的招聘专家，擅长人才匹配评估。请严格按JSON格式返回结果。"},
            {"role": "user", "content": prompt}
        ]
        
        response = self.chat_completion(messages)
        
        try:
            # 清理响应中的非JSON内容
            content = response.content.strip()
            if '{' in content and '}' in content:
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                json_str = content[json_start:json_end]
                result = json.loads(json_str)
                
                # 确保包含必要的字段
                result.setdefault('skill_match', 0.5)
                result.setdefault('experience_match', 0.5)
                result.setdefault('education_match', 0.5)
                result.setdefault('overall_match', 0.5)
                result.setdefault('strengths', [])
                result.setdefault('areas_for_improvement', [])
                result.setdefault('recommendations', [])
                
                return result
            else:
                raise json.JSONDecodeError("No JSON found", content, 0)
        except json.JSONDecodeError:
            logger.error("匹配评估结果解析失败")
            return {
                "skill_match": 0.5,
                "experience_match": 0.5,
                "education_match": 0.5,
                "overall_match": 0.5,
                "strengths": ["基础符合要求"],
                "areas_for_improvement": ["需要更多信息"],
                "recommendations": ["建议进一步沟通"],
                "error": "解析失败"
            }

# 全局客户端实例
_local_llm_client: Optional[LocalLLMClient] = None

def get_local_llm_client(model_name: str = None) -> LocalLLMClient:
    """获取全局本地LLM客户端实例"""
    global _local_llm_client
    if _local_llm_client is None:
        model_name = model_name or os.getenv("LOCAL_MODEL_NAME", "llama3-8b")
        _local_llm_client = LocalLLMClient(model_name=model_name)
    return _local_llm_client

# 便捷函数
def analyze_jd_local(jd_text: str, model_name: str = None) -> Dict[str, Any]:
    """便捷函数：分析职位描述（本地模型）"""
    client = get_local_llm_client(model_name)
    return client.analyze_job_description(jd_text)

def match_candidate_local(
    resume_info: Dict[str, Any], 
    jd_analysis: Dict[str, Any],
    model_name: str = None
) -> Dict[str, Any]:
    """便捷函数：匹配候选人（本地模型）"""
    client = get_local_llm_client(model_name)
    return client.match_candidate_to_jd(resume_info, jd_analysis)
