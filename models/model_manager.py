"""
本地模型管理器
负责模型的加载、缓存、切换和资源管理
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class ModelType(Enum):
    """模型类型枚举"""
    LLAMA = "llama"
    MISTRAL = "mistral"
    PHI = "phi"
    GEMMA = "gemma"
    QWEN = "qwen"
    BAICHUAN = "baichuan"

@dataclass
class ModelInfo:
    """模型信息"""
    name: str
    model_type: ModelType
    path: str
    size: str
    quantization: str
    description: str
    downloaded: bool = False

class ModelManager:
    """本地模型管理器"""
    
    def __init__(self, models_dir: str = "models"):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(exist_ok=True)
        
        # 模型配置文件路径
        self.config_file = self.models_dir / "models_config.json"
        
        # 支持的模型列表
        self.supported_models = {
            "llama3-8b": ModelInfo(
                name="Llama3-8B",
                model_type=ModelType.LLAMA,
                path="meta-llama/Meta-Llama-3-8B-Instruct",
                size="8B",
                quantization="q4_k_m",
                description="Meta官方Llama3 8B指令微调版本"
            ),
            "mistral-7b": ModelInfo(
                name="Mistral-7B",
                model_type=ModelType.MISTRAL,
                path="mistralai/Mistral-7B-Instruct-v0.2",
                size="7B",
                quantization="q4_k_m",
                description="Mistral AI 7B指令微调版本"
            ),
            "phi-3-mini": ModelInfo(
                name="Phi-3 Mini",
                model_type=ModelType.PHI,
                path="microsoft/Phi-3-mini-4k-instruct",
                size="3.8B",
                quantization="q4_k_m",
                description="Microsoft Phi-3 Mini轻量级模型"
            ),
            "gemma-7b": ModelInfo(
                name="Gemma-7B",
                model_type=ModelType.GEMMA,
                path="google/gemma-7b-it",
                size="7B",
                quantization="q4_k_m",
                description="Google Gemma 7B指令微调版本"
            ),
            "qwen2-7b": ModelInfo(
                name="Qwen2-7B",
                model_type=ModelType.QWEN,
                path="Qwen/Qwen2-7B-Instruct",
                size="7B",
                quantization="q4_k_m",
                description="阿里通义千问Qwen2 7B版本"
            ),
            "qwen3-14b": ModelInfo(
                name="Qwen3-14B",
                model_type=ModelType.QWEN,
                path="Qwen/Qwen3-14B",
                size="14B",
                quantization="full",
                description="阿里通义千问Qwen3 14B大模型"
            )
        }
        
        # 加载现有配置
        self._load_config()
        
        # 当前加载的模型
        self.current_model = None
        
    def _load_config(self):
        """加载模型配置"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 更新模型下载状态
                    for model_name, model_info in self.supported_models.items():
                        if model_name in config.get('downloaded_models', []):
                            model_info.downloaded = True
            except Exception as e:
                logger.warning(f"加载模型配置失败: {e}")
    
    def _save_config(self):
        """保存模型配置"""
        config = {
            'downloaded_models': [
                name for name, info in self.supported_models.items() 
                if info.downloaded
            ]
        }
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存模型配置失败: {e}")
    
    def list_available_models(self) -> Dict[str, ModelInfo]:
        """列出所有可用模型"""
        return self.supported_models.copy()
    
    def list_downloaded_models(self) -> Dict[str, ModelInfo]:
        """列出已下载的模型"""
        return {
            name: info for name, info in self.supported_models.items() 
            if info.downloaded
        }
    
    def get_model_info(self, model_name: str) -> Optional[ModelInfo]:
        """获取模型信息"""
        return self.supported_models.get(model_name)
    
    def mark_model_downloaded(self, model_name: str):
        """标记模型为已下载"""
        if model_name in self.supported_models:
            self.supported_models[model_name].downloaded = True
            self._save_config()
            logger.info(f"模型 {model_name} 标记为已下载")
    
    def get_model_path(self, model_name: str) -> Optional[str]:
        """获取模型本地路径"""
        model_info = self.get_model_info(model_name)
        if not model_info:
            return None
            
        # 构建本地路径
        local_path = self.models_dir / model_name
        if local_path.exists():
            return str(local_path)
        return None
    
    def validate_model(self, model_name: str) -> bool:
        """验证模型是否可用"""
        model_path = self.get_model_path(model_name)
        if not model_path:
            return False
            
        # 检查必要的文件是否存在
        required_files = ['config.json', 'tokenizer.json']
        model_dir = Path(model_path)
        
        for file_name in required_files:
            if not (model_dir / file_name).exists():
                logger.warning(f"模型缺少必要文件: {file_name}")
                return False
                
        return True
    
    def cleanup_cache(self):
        """清理模型缓存"""
        cache_dirs = [
            self.models_dir / ".cache",
            Path.home() / ".cache" / "huggingface"
        ]
        
        cleaned_size = 0
        for cache_dir in cache_dirs:
            if cache_dir.exists():
                try:
                    import shutil
                    cleaned_size += sum(
                        f.stat().st_size for f in cache_dir.rglob('*') 
                        if f.is_file()
                    )
                    shutil.rmtree(cache_dir)
                    logger.info(f"清理缓存目录: {cache_dir}")
                except Exception as e:
                    logger.warning(f"清理缓存失败 {cache_dir}: {e}")
        
        logger.info(f"总共清理缓存: {cleaned_size / (1024**3):.2f} GB")
