"""
Voice Interaction Module
语音交互模块
提供语音识别和语音合成功能
"""
import logging
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass
from enum import Enum
import asyncio
import io
import wave
from datetime import datetime

# 语音识别相关导入
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logging.warning("Whisper未安装，语音识别功能不可用")

# 语音合成相关导入
try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    logging.warning("edge-tts未安装，语音合成功能不可用")

logger = logging.getLogger(__name__)


class AudioFormat(Enum):
    """音频格式枚举"""
    WAV = "wav"
    MP3 = "mp3"
    PCM = "pcm"


class VoiceGender(Enum):
    """声音性别枚举"""
    MALE = "male"
    FEMALE = "female"


@dataclass
class VoiceConfig:
    """语音配置"""
    gender: VoiceGender = VoiceGender.FEMALE
    language: str = "zh-CN"
    rate: str = "+0%"  # 语速调整
    volume: str = "+0%"  # 音量调整
    voice_name: Optional[str] = None


@dataclass
class SpeechRecognitionResult:
    """语音识别结果"""
    text: str
    confidence: float
    language: str
    duration: float  # 音频时长(秒)
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class SpeechSynthesisResult:
    """语音合成结果"""
    audio_data: bytes
    audio_format: AudioFormat
    duration: float  # 音频时长(秒)
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class SpeechRecognizer:
    """语音识别器"""
    
    def __init__(self, model_size: str = "small"):
        """
        初始化语音识别器
        
        Args:
            model_size: Whisper模型大小 (tiny/base/small/medium/large)
        """
        self.model_size = model_size
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """加载Whisper模型"""
        if not WHISPER_AVAILABLE:
            raise RuntimeError("Whisper库未安装，请运行: pip install openai-whisper")
        
        try:
            logger.info(f"正在加载Whisper {self.model_size} 模型...")
            self.model = whisper.load_model(self.model_size)
            logger.info("Whisper模型加载成功")
        except Exception as e:
            logger.error(f"Whisper模型加载失败: {str(e)}")
            raise
    
    def recognize_from_audio_file(
        self,
        audio_file_path: str,
        language: Optional[str] = None
    ) -> SpeechRecognitionResult:
        """
        从音频文件识别语音
        
        Args:
            audio_file_path: 音频文件路径
            language: 指定语言代码 (如 "zh", "en")
            
        Returns:
            SpeechRecognitionResult: 识别结果
        """
        if not self.model:
            raise RuntimeError("语音识别模型未加载")
        
        try:
            logger.info(f"开始识别音频文件: {audio_file_path}")
            
            # 使用Whisper进行识别
            result = self.model.transcribe(
                audio_file_path,
                language=language,
                fp16=False  # 在CPU上禁用FP16
            )
            
            recognition_result = SpeechRecognitionResult(
                text=result["text"].strip(),
                confidence=result.get("confidence", 0.9),
                language=result.get("language", "unknown"),
                duration=result.get("segments", [{"end": 0}])[-1]["end"]
            )
            
            logger.info(f"识别完成: {recognition_result.text}")
            return recognition_result
            
        except Exception as e:
            logger.error(f"语音识别失败: {str(e)}")
            raise
    
    def recognize_from_audio_bytes(
        self,
        audio_bytes: bytes,
        audio_format: AudioFormat = AudioFormat.WAV,
        language: Optional[str] = None
    ) -> SpeechRecognitionResult:
        """
        从音频字节数据识别语音
        
        Args:
            audio_bytes: 音频字节数据
            audio_format: 音频格式
            language: 指定语言代码
            
        Returns:
            SpeechRecognitionResult: 识别结果
        """
        # 将字节数据保存为临时文件进行识别
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(suffix=f".{audio_format.value}", delete=False) as tmp_file:
            tmp_file.write(audio_bytes)
            tmp_file_path = tmp_file.name
        
        try:
            result = self.recognize_from_audio_file(tmp_file_path, language)
            return result
        finally:
            # 清理临时文件
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)


class SpeechSynthesizer:
    """语音合成器"""
    
    def __init__(self):
        """初始化语音合成器"""
        if not EDGE_TTS_AVAILABLE:
            raise RuntimeError("edge-tts库未安装，请运行: pip install edge-tts")
        
        # 中文女声选项
        self.chinese_voices = {
            VoiceGender.FEMALE: "zh-CN-XiaoxiaoNeural",
            VoiceGender.MALE: "zh-CN-YunyangNeural"
        }
        
        # 英文声音选项
        self.english_voices = {
            VoiceGender.FEMALE: "en-US-JennyNeural",
            VoiceGender.MALE: "en-US-GuyNeural"
        }
    
    async def synthesize_text_async(
        self,
        text: str,
        voice_config: VoiceConfig = None
    ) -> SpeechSynthesisResult:
        """
        异步文本转语音
        
        Args:
            text: 要合成的文本
            voice_config: 语音配置
            
        Returns:
            SpeechSynthesisResult: 合成结果
        """
        if voice_config is None:
            voice_config = VoiceConfig()
        
        try:
            logger.info(f"开始语音合成: {text[:50]}...")
            
            # 选择合适的声音
            voice_name = self._select_voice(voice_config)
            
            # 创建TTS通讯
            communicate = edge_tts.Communicate(
                text=text,
                voice=voice_name,
                rate=voice_config.rate,
                volume=voice_config.volume
            )
            
            # 收集音频数据
            audio_chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_chunks.append(chunk["data"])
            
            if not audio_chunks:
                raise RuntimeError("语音合成未产生音频数据")
            
            # 合并音频数据
            audio_data = b"".join(audio_chunks)
            
            # 估算音频时长（简单估算）
            duration = len(text) * 0.3  # 平均每字符0.3秒
            
            synthesis_result = SpeechSynthesisResult(
                audio_data=audio_data,
                audio_format=AudioFormat.MP3,
                duration=duration
            )
            
            logger.info("语音合成完成")
            return synthesis_result
            
        except Exception as e:
            logger.error(f"语音合成失败: {str(e)}")
            raise
    
    def synthesize_text(
        self,
        text: str,
        voice_config: VoiceConfig = None
    ) -> SpeechSynthesisResult:
        """
        同步文本转语音
        
        Args:
            text: 要合成的文本
            voice_config: 语音配置
            
        Returns:
            SpeechSynthesisResult: 合成结果
        """
        # 在事件循环中运行异步函数
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(
            self.synthesize_text_async(text, voice_config)
        )
    
    def _select_voice(self, voice_config: VoiceConfig) -> str:
        """选择合适的语音"""
        if voice_config.voice_name:
            return voice_config.voice_name
        
        # 根据语言和性别选择声音
        if voice_config.language.startswith("zh"):
            return self.chinese_voices[voice_config.gender]
        else:
            return self.english_voices[voice_config.gender]
    
    def save_audio_to_file(
        self,
        synthesis_result: SpeechSynthesisResult,
        file_path: str
    ) -> str:
        """
        保存音频到文件
        
        Args:
            synthesis_result: 合成结果
            file_path: 文件路径
            
        Returns:
            str: 实际保存的文件路径
        """
        try:
            with open(file_path, 'wb') as f:
                f.write(synthesis_result.audio_data)
            
            logger.info(f"音频已保存到: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"保存音频文件失败: {str(e)}")
            raise


class VoiceInteractionManager:
    """语音交互管理器"""
    
    def __init__(
        self,
        recognizer_model_size: str = "small",
        enable_synthesis: bool = True
    ):
        """
        初始化语音交互管理器
        
        Args:
            recognizer_model_size: 识别器模型大小
            enable_synthesis: 是否启用语音合成
        """
        self.recognizer = SpeechRecognizer(recognizer_model_size)
        self.synthesizer = SpeechSynthesizer() if enable_synthesis else None
        self.conversation_history = []
    
    def process_voice_input(
        self,
        audio_data: bytes,
        audio_format: AudioFormat = AudioFormat.WAV
    ) -> str:
        """
        处理语音输入
        
        Args:
            audio_data: 音频数据
            audio_format: 音频格式
            
        Returns:
            str: 识别的文本
        """
        try:
            # 语音识别
            recognition_result = self.recognizer.recognize_from_audio_bytes(
                audio_data, audio_format
            )
            
            # 记录到对话历史
            self.conversation_history.append({
                "type": "user_voice",
                "content": recognition_result.text,
                "timestamp": recognition_result.timestamp,
                "confidence": recognition_result.confidence
            })
            
            logger.info(f"语音识别结果: {recognition_result.text}")
            return recognition_result.text
            
        except Exception as e:
            logger.error(f"处理语音输入失败: {str(e)}")
            raise
    
    def generate_voice_response(
        self,
        text_response: str,
        voice_config: VoiceConfig = None
    ) -> bytes:
        """
        生成语音回应
        
        Args:
            text_response: 文本回应
            voice_config: 语音配置
            
        Returns:
            bytes: 音频数据
        """
        if not self.synthesizer:
            raise RuntimeError("语音合成功能未启用")
        
        try:
            # 文本转语音
            synthesis_result = self.synthesizer.synthesize_text(
                text_response, voice_config
            )
            
            # 记录到对话历史
            self.conversation_history.append({
                "type": "system_voice",
                "content": text_response,
                "timestamp": synthesis_result.timestamp,
                "audio_duration": synthesis_result.duration
            })
            
            return synthesis_result.audio_data
            
        except Exception as e:
            logger.error(f"生成语音回应失败: {str(e)}")
            raise
    
    def get_conversation_summary(self) -> Dict[str, Any]:
        """获取对话摘要"""
        return {
            "total_exchanges": len(self.conversation_history),
            "history": self.conversation_history[-10:],  # 最近10条记录
            "last_timestamp": self.conversation_history[-1]["timestamp"] if self.conversation_history else None
        }
    
    def clear_conversation_history(self):
        """清空对话历史"""
        self.conversation_history.clear()
        logger.info("对话历史已清空")


# 便捷函数
def setup_voice_interaction(
    recognizer_model: str = "small",
    enable_tts: bool = True
) -> VoiceInteractionManager:
    """
    设置语音交互功能
    
    Args:
        recognizer_model: 识别模型大小
        enable_tts: 是否启用文本转语音
        
    Returns:
        VoiceInteractionManager: 语音交互管理器
    """
    return VoiceInteractionManager(recognizer_model, enable_tts)


def quick_voice_to_text(
    audio_file_path: str,
    language: str = "zh"
) -> str:
    """
    快速语音转文字
    
    Args:
        audio_file_path: 音频文件路径
        language: 语言代码
        
    Returns:
        str: 识别的文字
    """
    recognizer = SpeechRecognizer()
    result = recognizer.recognize_from_audio_file(audio_file_path, language)
    return result.text


def quick_text_to_voice(
    text: str,
    output_file: str,
    voice_gender: VoiceGender = VoiceGender.FEMALE
) -> str:
    """
    快速文字转语音
    
    Args:
        text: 要转换的文本
        output_file: 输出文件路径
        voice_gender: 声音性别
        
    Returns:
        str: 保存的文件路径
    """
    synthesizer = SpeechSynthesizer()
    voice_config = VoiceConfig(gender=voice_gender)
    result = synthesizer.synthesize_text(text, voice_config)
    return synthesizer.save_audio_to_file(result, output_file)