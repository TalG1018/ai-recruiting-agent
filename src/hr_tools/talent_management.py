"""
人才画像管理模块
Talent Management Module for HR System
"""
import streamlit as st
import pandas as pd
from typing import Dict, List, Any, Optional
import json
from datetime import datetime
import logging

# 导入人才画像相关模块
from src.tools.talent_profiler import TalentProfiler
from src.tools.talent_visualizer import display_talent_profile, TalentVisualizer
from src.tools.document_parser import DocumentParser

logger = logging.getLogger(__name__)

def analyze_candidate_resume(resume_text: str, position_requirements: Dict = None) -> Dict[str, Any]:
    """分析候选人简历并生成人才画像"""
    try:
        profiler = TalentProfiler()
        profile = profiler.generate_profile(resume_text, position_requirements)
        
        # 转换为可序列化的字典格式
        profile_dict = {
            'candidate_id': profile.candidate_id,
            'overall_score': profile.overall_score,
            'technical_skills': [
                {
                    'skill_name': skill.skill_name,
                    'proficiency_level': skill.proficiency_level,
                    'experience_years': skill.experience_years,
                    'relevance_score': skill.relevance_score
                } for skill in profile.technical_skills
            ],
            'soft_skills': [
                {
                    'skill_name': skill.skill_name,
                    'proficiency_level': skill.proficiency_level,
                    'experience_years': skill.experience_years,
                    'relevance_score': skill.relevance_score
                } for skill in profile.soft_skills
            ],
            'personality_traits': {
                'openness': profile.personality_traits.openness,
                'conscientiousness': profile.personality_traits.conscientiousness,
                'extraversion': profile.personality_traits.extraversion,
                'agreeableness': profile.personality_traits.agreeableness,
                'neuroticism': profile.personality_traits.neuroticism
            },
            'career_trajectory': {
                'career_progression_rate': profile.career_trajectory.career_progression_rate,
                'job_stability': profile.career_trajectory.job_stability,
                'promotion_frequency': profile.career_trajectory.promotion_frequency,
                'skill_diversification': profile.career_trajectory.skill_diversification
            },
            'market_analysis': {
                'market_salary_range': profile.market_analysis.market_salary_range,
                'demand_level': profile.market_analysis.demand_level,
                'competition_index': profile.market_analysis.competition_index,
                'growth_potential': profile.market_analysis.growth_potential
            },
            'strengths': profile.strengths,
            'development_areas': profile.development_areas,
            'recommendations': profile.recommendations,
            'generated_at': profile.generated_at.isoformat() if hasattr(profile.generated_at, 'isoformat') else str(profile.generated_at)
        }
        
        return profile_dict
    except Exception as e:
        logger.error(f"生成人才画像失败: {str(e)}")
        st.error(f"人才画像分析失败: {str(e)}")
        return None

def show_talent_analysis_interface():
    """显示人才画像分析界面"""
    st.subheader("🎯 人才画像分析")
    
    tab1, tab2, tab3 = st.tabs(["简历分析", "人才对比", "报告导出"])
    
    with tab1:
        show_resume_analysis_tab()
    
    with tab2:
        show_talent_comparison_tab()
    
    with tab3:
        show_report_export_tab()

def show_resume_analysis_tab():
    """简历分析标签页"""
    st.markdown("### 📄 简历智能分析")
    
    # 文件上传和文本输入选项卡
    input_method = st.radio(
        "选择简历输入方式:",
        ["📤 文件上传", "⌨️ 文本粘贴"],
        horizontal=True
    )
    
    resume_text = ""
    document_parser = DocumentParser()
    
    if input_method == "📤 文件上传":
        st.markdown("#### 上传简历文件")
        st.info(f"支持的文件格式: {', '.join(document_parser.get_supported_formats())}")
        
        uploaded_file = st.file_uploader(
            "选择简历文件",
            type=['pdf', 'docx', 'txt', 'md'],
            accept_multiple_files=False,
            help="支持PDF、Word文档、文本文件等格式"
        )
        
        if uploaded_file is not None:
            st.success(f"✅ 已上传文件: {uploaded_file.name}")
            with st.spinner("正在解析文件..."):
                try:
                    resume_text = document_parser.parse_document(uploaded_file)
                    st.session_state.uploaded_resume_content = resume_text
                    st.success("✅ 文件解析成功!")
                    
                    # 显示解析后的内容预览
                    with st.expander("📄 解析内容预览", expanded=False):
                        st.text_area("解析后的文本内容:", value=resume_text[:1000] + "..." if len(resume_text) > 1000 else resume_text, height=200)
                        
                except Exception as e:
                    st.error(f"❌ 文件解析失败: {str(e)}")
                    st.info("请尝试使用文本粘贴方式或检查文件格式")
    
    else:  # 文本粘贴
        st.markdown("#### 粘贴简历文本")
        resume_text = st.text_area(
            "请输入候选人简历内容:",
            height=300,
            placeholder="请粘贴候选人的简历内容，系统将自动分析其技能、性格特质、职业轨迹等..."
        )
        
        # 如果之前上传了解析的内容，优先使用
        if 'uploaded_resume_content' in st.session_state and st.session_state.uploaded_resume_content:
            resume_text = st.session_state.uploaded_resume_content
    
    # 分析选项和按钮
    st.markdown("### 🔧 分析选项")
    col1, col2 = st.columns([1, 1])
    
    with col1:
        position_match = st.checkbox("与当前职位匹配分析", value=True)
        detailed_analysis = st.checkbox("详细分析报告", value=True)
    
    with col2:
        if st.button("🔍 开始分析", type="primary", use_container_width=True, disabled=not bool(resume_text and resume_text.strip())):
            if resume_text and resume_text.strip():
                with st.spinner("正在分析简历..."):
                    # 获取当前职位要求（如果有）
                    position_requirements = None
                    if position_match and 'current_position' in st.session_state:
                        position_requirements = {
                            'title': st.session_state.current_position.get('title', ''),
                            'requirements': st.session_state.current_position.get('requirements', ''),
                            'skills_required': []  # 可以从职位要求中提取关键技能
                        }
                    
                    # 生成人才画像
                    profile_data = analyze_candidate_resume(resume_text, position_requirements)
                    
                    if profile_data:
                        st.session_state.current_profile = profile_data
                        st.success("✅ 简历分析完成！")
                        st.rerun()
            else:
                st.warning("请提供简历内容（上传文件或粘贴文本）")
    
    # 显示分析结果
    if 'current_profile' in st.session_state and st.session_state.current_profile:
        st.markdown("---")
        st.markdown("### 📊 分析结果")
        display_talent_profile(st.session_state.current_profile)

def show_talent_comparison_tab():
    """人才对比标签页"""
    st.markdown("### ⚖️ 人才对比分析")
    
    # 对比功能说明
    st.info("在此功能中，您可以对比不同候选人的人才画像，或者将候选人与职位要求进行匹配分析。")
    
    # 示例对比数据
    if st.button("📊 查看示例对比"):
        show_sample_comparison()

def show_sample_comparison():
    """显示示例对比"""
    # 示例候选人数据
    candidate1 = {
        'overall_score': 85.2,
        'technical_skills': [
            {'skill_name': 'Python', 'proficiency_level': 90, 'experience_years': 4},
            {'skill_name': 'React', 'proficiency_level': 82, 'experience_years': 3},
            {'skill_name': 'Docker', 'proficiency_level': 75, 'experience_years': 2}
        ],
        'soft_skills': [
            {'skill_name': '沟通能力', 'proficiency_level': 88},
            {'skill_name': '团队协作', 'proficiency_level': 85}
        ],
        'personality_traits': {
            'openness': 82,
            'conscientiousness': 88,
            'extraversion': 70,
            'agreeableness': 80,
            'neuroticism': 25
        }
    }
    
    candidate2 = {
        'overall_score': 78.5,
        'technical_skills': [
            {'skill_name': 'Java', 'proficiency_level': 85, 'experience_years': 5},
            {'skill_name': 'Spring', 'proficiency_level': 80, 'experience_years': 4},
            {'skill_name': 'MySQL', 'proficiency_level': 78, 'experience_years': 3}
        ],
        'soft_skills': [
            {'skill_name': '问题解决', 'proficiency_level': 90},
            {'skill_name': '学习能力', 'proficiency_level': 82}
        ],
        'personality_traits': {
            'openness': 75,
            'conscientiousness': 90,
            'extraversion': 60,
            'agreeableness': 75,
            'neuroticism': 30
        }
    }
    
    # 显示对比图表
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**候选人A**")
        st.plotly_chart(
            TalentVisualizer.create_radar_chart(candidate1),
            use_container_width=True
        )
    
    with col2:
        st.markdown("**候选人B**")
        st.plotly_chart(
            TalentVisualizer.create_radar_chart(candidate2),
            use_container_width=True
        )
    
    # 技能对比图表
    st.plotly_chart(
        TalentVisualizer.create_skill_comparison_chart(candidate1, candidate2),
        use_container_width=True
    )

def show_report_export_tab():
    """报告导出标签页"""
    st.markdown("### 📤 报告导出")
    
    if 'current_profile' not in st.session_state or not st.session_state.current_profile:
        st.info("请先进行简历分析以生成人才画像报告")
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📋 文本报告")
        if st.button("📄 导出详细报告", use_container_width=True):
            profiler = TalentProfiler()
            report_text = profiler.export_profile_report(
                convert_dict_to_profile(st.session_state.current_profile)
            )
            
            st.download_button(
                label="💾 下载报告文本",
                data=report_text,
                file_name=f"人才画像报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain",
                use_container_width=True
            )
    
    with col2:
        st.markdown("#### 📊 数据导出")
        if st.button("📊 导出JSON数据", use_container_width=True):
            json_data = json.dumps(st.session_state.current_profile, indent=2, ensure_ascii=False)
            
            st.download_button(
                label="💾 下载JSON数据",
                data=json_data,
                file_name=f"人才画像数据_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True
            )

def convert_dict_to_profile(profile_dict: Dict) -> Any:
    """将字典格式的画像数据转换回TalentProfile对象"""
    from src.tools.talent_profiler import (
        TalentProfile, SkillAssessment, PersonalityTraits, 
        CareerTrajectory, MarketAnalysis
    )
    
    try:
        # 转换技能数据
        technical_skills = [
            SkillAssessment(**skill) for skill in profile_dict.get('technical_skills', [])
        ]
        soft_skills = [
            SkillAssessment(**skill) for skill in profile_dict.get('soft_skills', [])
        ]
        
        # 转换其他数据类
        personality = PersonalityTraits(**profile_dict.get('personality_traits', {}))
        trajectory = CareerTrajectory(**profile_dict.get('career_trajectory', {}))
        market = MarketAnalysis(**profile_dict.get('market_analysis', {}))
        
        # 创建TalentProfile对象
        profile = TalentProfile(
            candidate_id=profile_dict.get('candidate_id', ''),
            technical_skills=technical_skills,
            soft_skills=soft_skills,
            personality_traits=personality,
            career_trajectory=trajectory,
            market_analysis=market,
            overall_score=profile_dict.get('overall_score', 0),
            strengths=profile_dict.get('strengths', []),
            development_areas=profile_dict.get('development_areas', []),
            recommendations=profile_dict.get('recommendations', []),
            generated_at=datetime.fromisoformat(profile_dict.get('generated_at', datetime.now().isoformat()))
        )
        
        return profile
    except Exception as e:
        logger.error(f"转换画像数据失败: {str(e)}")
        return None

def integrate_talent_management_in_hr():
    """在HR系统中集成人才管理功能"""
    # 在HR主界面添加人才管理选项
    if st.sidebar.button("🎯 人才画像分析", use_container_width=True):
        st.session_state.hr_current_view = "talent_management"
    
    # 如果选择了人才管理视图
    if st.session_state.get('hr_current_view') == 'talent_management':
        show_talent_analysis_interface()
        return True
    
    return False

# 导出主要函数
__all__ = [
    'analyze_candidate_resume',
    'show_talent_analysis_interface',
    'integrate_talent_management_in_hr',
    'convert_dict_to_profile'
]