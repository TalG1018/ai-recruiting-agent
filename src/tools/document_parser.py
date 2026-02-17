"""
Document Parser Module
文档解析工具模块，用于解析各种格式的简历文件
"""
import os
import logging
from typing import Dict, List, Optional, Union
from pathlib import Path
from dataclasses import dataclass
from unstructured.partition.auto import partition
from unstructured.chunking.title import chunk_by_title
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class ParsedResume:
    """解析后的简历数据结构"""
    file_name: str
    content: str
    raw_chunks: List[str]
    extracted_info: Dict[str, Union[str, List[str]]]
    metadata: Dict[str, str]


class DocumentParser:
    """文档解析器类"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        初始化文档解析器
        
        Args:
            chunk_size: 文本块大小
            chunk_overlap: 文本块重叠大小
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.supported_formats = {'.pdf', '.docx', '.txt', '.md'}
        
    def parse_resume(self, file_path: Union[str, Path]) -> ParsedResume:
        """
        解析单个简历文件
        
        Args:
            file_path: 简历文件路径
            
        Returns:
            ParsedResume: 解析后的简历对象
            
        Raises:
            ValueError: 不支持的文件格式
            FileNotFoundError: 文件不存在
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
            
        if file_path.suffix.lower() not in self.supported_formats:
            raise ValueError(f"不支持的文件格式: {file_path.suffix}. 支持格式: {self.supported_formats}")
        
        try:
            # 使用unstructured进行文档解析
            elements = partition(str(file_path))
            
            # 获取原始内容
            content = "\n".join([str(element) for element in elements])
            
            # 分块处理
            chunks = chunk_by_title(
                elements, 
                max_characters=self.chunk_size,
                overlap=self.chunk_overlap
            )
            chunk_texts = [chunk.text for chunk in chunks]
            
            # 提取关键信息
            extracted_info = self._extract_resume_info(elements, content)
            
            # 获取元数据
            metadata = self._extract_metadata(file_path, elements)
            
            logger.info(f"成功解析简历: {file_path.name}")
            
            return ParsedResume(
                file_name=file_path.name,
                content=content,
                raw_chunks=chunk_texts,
                extracted_info=extracted_info,
                metadata=metadata
            )
            
        except Exception as e:
            logger.error(f"解析简历失败 {file_path}: {str(e)}")
            raise
    
    def parse_multiple_resumes(self, file_paths: List[Union[str, Path]]) -> List[ParsedResume]:
        """
        批量解析多个简历文件
        
        Args:
            file_paths: 简历文件路径列表
            
        Returns:
            List[ParsedResume]: 解析后的简历列表
        """
        parsed_resumes = []
        
        for file_path in file_paths:
            try:
                parsed_resume = self.parse_resume(file_path)
                parsed_resumes.append(parsed_resume)
            except Exception as e:
                logger.warning(f"跳过无法解析的文件 {file_path}: {str(e)}")
                continue
                
        return parsed_resumes
    
    def _extract_resume_info(self, elements: List, content: str) -> Dict[str, Union[str, List[str]]]:
        """
        从解析的元素中提取简历关键信息
        
        Args:
            elements: 解析的文档元素
            content: 原始文本内容
            
        Returns:
            Dict: 提取的信息字典
        """
        info = {
            'name': '',
            'email': '',
            'phone': '',
            'skills': [],
            'experience': [],
            'education': [],
            'summary': ''
        }
        
        # 提取基本信息（简单的正则匹配）
        import re
        
        # 提取邮箱
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, content)
        if emails:
            info['email'] = emails[0]
        
        # 提取电话号码
        phone_pattern = r'(?:\+?86[-\s]?)?(?:1[3-9]\d{9}|(?:\(?0\d{2,3}\)?[-\s]?)?\d{7,8})'
        phones = re.findall(phone_pattern, content)
        if phones:
            info['phone'] = phones[0]
        
        # 简单的技能关键词匹配
        skill_keywords = [
            'python', 'java', 'javascript', 'react', 'vue', 'node.js',
            'sql', 'mongodb', 'redis', 'docker', 'kubernetes',
            'machine learning', '深度学习', '数据分析', '项目管理'
        ]
        
        content_lower = content.lower()
        found_skills = []
        for skill in skill_keywords:
            if skill.lower() in content_lower:
                found_skills.append(skill)
        info['skills'] = found_skills
        
        # 提取工作经验段落
        exp_patterns = [
            r'(?:工作|职业|实习)(?:经历|经验).*?(?=\n\n|\Z)',
            r'(?:experience|work history).*?(?=\n\n|\Z)'
        ]
        
        for pattern in exp_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE | re.DOTALL)
            if matches:
                info['experience'] = matches
                break
        
        # 提取教育背景
        edu_patterns = [
            r'(?:教育|学历|学位).*?(?=\n\n|\Z)',
            r'(?:education|academic).*?(?=\n\n|\Z)'
        ]
        
        for pattern in edu_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE | re.DOTALL)
            if matches:
                info['education'] = matches
                break
        
        # 提取个人简介
        summary_patterns = [
            r'(?:个人简介|自我介绍|summary|profile).*?(?=\n\n|\Z)'
        ]
        
        for pattern in summary_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE | re.DOTALL)
            if matches:
                info['summary'] = matches[0].strip()
                break
        
        return info
    
    def _extract_metadata(self, file_path: Path, elements: List) -> Dict[str, str]:
        """
        提取文件元数据
        
        Args:
            file_path: 文件路径
            elements: 解析的文档元素
            
        Returns:
            Dict: 元数据字典
        """
        metadata = {
            'file_name': file_path.name,
            'file_size': str(file_path.stat().st_size),
            'file_type': file_path.suffix.lower(),
            'modified_time': str(file_path.stat().st_mtime),
            'element_count': str(len(elements))
        }
        
        # 如果有文档自带的元数据
        if hasattr(elements[0], 'metadata'):
            doc_metadata = elements[0].metadata.to_dict()
            metadata.update(doc_metadata)
            
        return metadata
    
    def validate_resume_format(self, file_path: Union[str, Path]) -> bool:
        """
        验证简历文件格式是否支持
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否支持该格式
        """
        file_path = Path(file_path)
        return file_path.suffix.lower() in self.supported_formats
    
    def get_supported_formats(self) -> set:
        """
        获取支持的文件格式
        
        Returns:
            set: 支持的格式集合
        """
        return self.supported_formats.copy()
    
    def parse_document(self, file_obj) -> str:
        """
        解析上传的文档文件对象
        
        Args:
            file_obj: 上传的文件对象（Streamlit UploadedFile）
            
        Returns:
            str: 解析后的文本内容
        """
        try:
            # 保存临时文件
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file_obj.name)[1]) as tmp_file:
                tmp_file.write(file_obj.getvalue())
                tmp_path = tmp_file.name
            
            # 解析文件
            parsed_resume = self.parse_resume(tmp_path)
            
            # 清理临时文件
            os.unlink(tmp_path)
            
            return parsed_resume.content
            
        except Exception as e:
            logger.error(f"解析文档失败: {str(e)}")
            # 如果解析失败，尝试直接读取文本
            try:
                # 检查文件类型
                if file_obj.type and 'text' in file_obj.type:
                    return file_obj.getvalue().decode('utf-8')
                else:
                    # 尝试以文本方式读取
                    return file_obj.getvalue().decode('utf-8', errors='ignore')
            except Exception:
                raise Exception(f"无法解析文档内容: {str(e)}")


# 便捷函数
def parse_single_resume(file_path: Union[str, Path]) -> ParsedResume:
    """便捷函数：解析单个简历"""
    parser = DocumentParser()
    return parser.parse_resume(file_path)


def parse_resume_batch(file_paths: List[Union[str, Path]]) -> List[ParsedResume]:
    """便捷函数：批量解析简历"""
    parser = DocumentParser()
    return parser.parse_multiple_resumes(file_paths)