"""
人才画像可视化组件
Talent Profile Visualization Components
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Any
import pandas as pd
import numpy as np

class TalentVisualizer:
    """人才画像可视化类"""
    
    @staticmethod
    def create_radar_chart(profile_data: Dict[str, Any]) -> go.Figure:
        """创建技能雷达图"""
        # 准备雷达图数据
        categories = []
        values = []
        
        # 技术技能
        technical_skills = profile_data.get('technical_skills', [])
        for skill in technical_skills[:6]:
            try:
                # 首先尝试作为字典访问
                if isinstance(skill, dict):
                    categories.append(skill['skill_name'])
                    values.append(skill['proficiency_level'])
                else:
                    # 作为对象访问
                    categories.append(skill.skill_name)
                    values.append(skill.proficiency_level)
            except (TypeError, KeyError) as e:
                # 如果访问失败，跳过这个技能
                print(f"警告: 跳过无效的技能数据: {str(e)}")
                continue
        
        # 如果技能少于6个，补充软技能
        remaining_slots = 6 - len(categories)
        if remaining_slots > 0:
            soft_skills = profile_data.get('soft_skills', [])
            for skill in soft_skills[:remaining_slots]:
                try:
                    if isinstance(skill, dict):
                        categories.append(skill['skill_name'])
                        values.append(skill['proficiency_level'])
                    else:
                        categories.append(skill.skill_name)
                        values.append(skill.proficiency_level)
                except (TypeError, KeyError) as e:
                    print(f"警告: 跳过无效的软技能数据: {str(e)}")
                    continue
        
        # 如果没有任何技能数据，使用默认值
        if not categories:
            categories = ['Python', 'Java', 'React', 'SQL', '沟通', '团队协作']
            values = [50, 50, 50, 50, 50, 50]
        
        # 创建雷达图
        fig = go.Figure()
        
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=categories,
            fill='toself',
            name='技能水平',
            line_color='#1E88E5',
            fillcolor='rgba(30, 136, 229, 0.3)'
        ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100],
                    tickfont_size=10
                )),
            showlegend=False,
            title="技能雷达图",
            title_x=0.5,
            width=500,
            height=400
        )
        
        return fig
    
    @staticmethod
    def create_personality_wheel(profile_data: Dict[str, Any]) -> go.Figure:
        """创建性格特质环形图"""
        traits = profile_data.get('personality_traits')
        
        # 处理PersonalityTraits对象或字典
        if hasattr(traits, 'openness'):
            # PersonalityTraits对象
            openness = traits.openness
            conscientiousness = traits.conscientiousness
            extraversion = traits.extraversion
            agreeableness = traits.agreeableness
            neuroticism = traits.neuroticism
        elif isinstance(traits, dict):
            # 字典格式
            openness = traits.get('openness', 50)
            conscientiousness = traits.get('conscientiousness', 50)
            extraversion = traits.get('extraversion', 50)
            agreeableness = traits.get('agreeableness', 50)
            neuroticism = traits.get('neuroticism', 50)
        else:
            # 默认值
            openness = 50
            conscientiousness = 50
            extraversion = 50
            agreeableness = 50
            neuroticism = 50
        
        labels = ['开放性', '尽责性', '外向性', '宜人性', '情绪稳定性']
        values = [
            openness,
            conscientiousness,
            extraversion,
            agreeableness,
            100 - neuroticism  # 反向显示更直观
        ]
        
        # 创建环形图
        fig = go.Figure(go.Barpolar(
            r=values,
            theta=labels,
            width=0.5,
            marker_color=['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7'],
            marker_line_color="black",
            marker_line_width=2,
            opacity=0.8
        ))
        
        fig.update_layout(
            title="性格特质分布",
            title_x=0.5,
            width=400,
            height=400,
            polar=dict(
                radialaxis=dict(range=[0, 100], visible=False),
                angularaxis=dict(direction="clockwise")
            )
        )
        
        return fig
    
    @staticmethod
    def create_career_timeline(profile_data: Dict[str, Any]) -> go.Figure:
        """创建职业发展时间线"""
        trajectory = profile_data.get('career_trajectory')
        
        # 处理CareerTrajectory对象或字典
        if hasattr(trajectory, 'career_progression_rate'):
            # CareerTrajectory对象
            progression_rate = trajectory.career_progression_rate
            job_stability = trajectory.job_stability
            skill_diversification = trajectory.skill_diversification
        elif isinstance(trajectory, dict):
            # 字典格式
            progression_rate = trajectory.get('career_progression_rate', 50)
            job_stability = trajectory.get('job_stability', 50)
            skill_diversification = trajectory.get('skill_diversification', 50)
        else:
            # 默认值
            progression_rate = 50
            job_stability = 50
            skill_diversification = 50
        
        metrics = ['发展速度', '工作稳定性', '技能多样化']
        scores = [progression_rate, job_stability, skill_diversification]
        
        colors = ['#1E88E5', '#43A047', '#FB8C00']
        
        fig = go.Figure(data=[
            go.Bar(
                x=metrics,
                y=scores,
                marker_color=colors,
                text=[f'{score:.1f}' for score in scores],
                textposition='outside'
            )
        ])
        
        fig.update_layout(
            title="职业发展指标",
            title_x=0.5,
            yaxis=dict(range=[0, 100]),
            width=500,
            height=400
        )
        
        return fig
    
    @staticmethod
    def create_market_value_chart(profile_data: Dict[str, Any]) -> go.Figure:
        """创建市场价值分析图"""
        market = profile_data.get('market_analysis')
        
        # 处理MarketAnalysis对象或字典
        if hasattr(market, 'market_salary_range'):
            # MarketAnalysis对象
            salary_range = market.market_salary_range
        elif isinstance(market, dict):
            # 字典格式
            salary_range = market.get('market_salary_range', (10000, 20000))
        else:
            # 默认值
            salary_range = (10000, 20000)
        
        fig = go.Figure()
        
        # 薪资范围
        fig.add_trace(go.Indicator(
            mode="gauge+number+delta",
            value=(salary_range[0] + salary_range[1]) / 2,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "市场薪资水平(元/月)"},
            delta={'reference': 15000},
            gauge={
                'axis': {'range': [None, 50000]},
                'bar': {'color': "#1E88E5"},
                'steps': [
                    {'range': [0, salary_range[0]], 'color': "lightgray"},
                    {'range': [salary_range[0], salary_range[1]], 'color': "#43A047"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 30000
                }
            }
        ))
        
        fig.update_layout(
            width=400,
            height=300
        )
        
        return fig
    
    @staticmethod
    def create_comprehensive_dashboard(profile_data: Dict[str, Any]):
        """创建综合仪表板"""
        col1, col2 = st.columns(2)
        
        with col1:
            st.plotly_chart(
                TalentVisualizer.create_radar_chart(profile_data),
                use_container_width=True
            )
            
            st.plotly_chart(
                TalentVisualizer.create_career_timeline(profile_data),
                use_container_width=True
            )
        
        with col2:
            st.plotly_chart(
                TalentVisualizer.create_personality_wheel(profile_data),
                use_container_width=True
            )
            
            st.plotly_chart(
                TalentVisualizer.create_market_value_chart(profile_data),
                use_container_width=True
            )
    
    @staticmethod
    def create_skill_comparison_chart(current_profile: Dict, benchmark_profile: Dict) -> go.Figure:
        """创建技能对比图表"""
        # 提取技能数据，处理SkillAssessment对象
        def extract_skills(skills_list):
            skills_dict = {}
            for skill in skills_list:
                try:
                    if isinstance(skill, dict):
                        skills_dict[skill['skill_name']] = skill['proficiency_level']
                    else:
                        skills_dict[skill.skill_name] = skill.proficiency_level
                except (TypeError, KeyError, AttributeError):
                    continue
            return skills_dict
        
        current_skills = extract_skills(current_profile.get('technical_skills', []))
        benchmark_skills = extract_skills(benchmark_profile.get('technical_skills', []))
        
        # 合并所有技能
        all_skills = list(set(list(current_skills.keys()) + list(benchmark_skills.keys())))[:8]
        
        current_values = [current_skills.get(skill, 0) for skill in all_skills]
        benchmark_values = [benchmark_skills.get(skill, 0) for skill in all_skills]
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            name='候选人',
            x=all_skills,
            y=current_values,
            marker_color='#1E88E5'
        ))
        
        fig.add_trace(go.Bar(
            name='岗位要求',
            x=all_skills,
            y=benchmark_values,
            marker_color='#43A047'
        ))
        
        fig.update_layout(
            title="技能匹配度对比",
            barmode='group',
            yaxis=dict(range=[0, 100]),
            width=700,
            height=400
        )
        
        return fig

# Streamlit集成组件
def display_talent_profile(profile_data: Dict[str, Any]):
    """在Streamlit中显示完整的人才画像"""
    
    # 基本信息卡片
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 2rem;
    ">
        <h2 style="margin: 0; color: white;">🎯 人才画像分析报告</h2>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">
            综合评分: <strong>{profile_data.get('overall_score', 0)}/100</strong>
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # 综合仪表板
    st.subheader("📊 综合能力概览")
    TalentVisualizer.create_comprehensive_dashboard(profile_data)
    
    # 详细分析
    tab1, tab2, tab3, tab4 = st.tabs(["技能分析", "性格特质", "职业轨迹", "发展建议"])
    
    with tab1:
        st.subheader("🔧 技术技能详情")
        tech_skills = profile_data.get('technical_skills', [])
        if tech_skills:
            # 将SkillAssessment对象转换为字典列表
            skills_list = []
            for skill in tech_skills:
                if isinstance(skill, dict):
                    skills_list.append(skill)
                else:
                    # 如果是SkillAssessment对象，转换为字典
                    skills_list.append({
                        'skill_name': skill.skill_name,
                        'proficiency_level': skill.proficiency_level,
                        'experience_years': skill.experience_years
                    })
            
            df = pd.DataFrame(skills_list)
            st.dataframe(df[['skill_name', 'proficiency_level', 'experience_years']].rename(
                columns={
                    'skill_name': '技能名称',
                    'proficiency_level': '熟练度',
                    'experience_years': '经验年限'
                }
            ), use_container_width=True)
        else:
            st.info("暂无技术技能数据")
    
    with tab2:
        st.subheader("🧠 性格特质分析")
        traits = profile_data.get('personality_traits')
        
        # 处理PersonalityTraits对象或字典
        if hasattr(traits, 'openness'):
            # PersonalityTraits对象
            openness = traits.openness
            conscientiousness = traits.conscientiousness
            extraversion = traits.extraversion
            agreeableness = traits.agreeableness
            neuroticism = traits.neuroticism
        elif isinstance(traits, dict):
            # 字典格式
            openness = traits.get('openness', 0)
            conscientiousness = traits.get('conscientiousness', 0)
            extraversion = traits.get('extraversion', 0)
            agreeableness = traits.get('agreeableness', 0)
            neuroticism = traits.get('neuroticism', 0)
        else:
            # 默认值
            openness = 0
            conscientiousness = 0
            extraversion = 0
            agreeableness = 0
            neuroticism = 0
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("开放性", f"{openness:.1f}分")
            st.metric("尽责性", f"{conscientiousness:.1f}分")
            st.metric("外向性", f"{extraversion:.1f}分")
        
        with col2:
            st.metric("宜人性", f"{agreeableness:.1f}分")
            st.metric("情绪稳定性", f"{100-neuroticism:.1f}分")
    
    with tab3:
        st.subheader("📈 职业发展轨迹")
        trajectory = profile_data.get('career_trajectory')
        
        # 处理CareerTrajectory对象或字典
        if hasattr(trajectory, 'career_progression_rate'):
            # CareerTrajectory对象
            progression_rate = trajectory.career_progression_rate
            job_stability = trajectory.job_stability
            promotion_freq = trajectory.promotion_frequency
            skill_diversification = trajectory.skill_diversification
        elif isinstance(trajectory, dict):
            # 字典格式
            progression_rate = trajectory.get('career_progression_rate', 0)
            job_stability = trajectory.get('job_stability', 0)
            promotion_freq = trajectory.get('promotion_frequency', 0)
            skill_diversification = trajectory.get('skill_diversification', 0)
        else:
            # 默认值
            progression_rate = 0
            job_stability = 0
            promotion_freq = 0
            skill_diversification = 0
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("职业发展速度", f"{progression_rate:.1f}分")
            st.metric("工作稳定性", f"{job_stability:.1f}分")
        
        with col2:
            st.metric("晋升频率", f"{promotion_freq:.2f}次/年")
            st.metric("技能多样化", f"{skill_diversification:.1f}分")
    
    with tab4:
        st.subheader("🚀 个性化发展建议")
        recommendations = profile_data.get('recommendations', [])
        
        # 处理Recommendation对象列表或字符串列表
        if recommendations:
            for i, rec in enumerate(recommendations, 1):
                if hasattr(rec, 'content'):
                    # Recommendation对象
                    st.markdown(f"**{i}.** {rec.content}")
                else:
                    # 字符串或其他类型
                    st.markdown(f"**{i}.** {rec}")
        else:
            st.info("暂无发展建议")

# 使用示例函数
def demo_visualization():
    """演示可视化功能"""
    # 示例数据
    sample_data = {
        'overall_score': 82.5,
        'technical_skills': [
            {'skill_name': 'Python', 'proficiency_level': 85, 'experience_years': 3},
            {'skill_name': 'React', 'proficiency_level': 78, 'experience_years': 2},
            {'skill_name': 'Java', 'proficiency_level': 72, 'experience_years': 2},
            {'skill_name': 'MySQL', 'proficiency_level': 68, 'experience_years': 2},
            {'skill_name': 'Docker', 'proficiency_level': 65, 'experience_years': 1}
        ],
        'soft_skills': [
            {'skill_name': '沟通能力', 'proficiency_level': 80},
            {'skill_name': '团队协作', 'proficiency_level': 75},
            {'skill_name': '问题解决', 'proficiency_level': 82}
        ],
        'personality_traits': {
            'openness': 78,
            'conscientiousness': 85,
            'extraversion': 65,
            'agreeableness': 72,
            'neuroticism': 30
        },
        'career_trajectory': {
            'career_progression_rate': 75,
            'job_stability': 80,
            'promotion_frequency': 0.5,
            'skill_diversification': 70
        },
        'market_analysis': {
            'market_salary_range': (18000, 32000),
            'demand_level': 85,
            'competition_index': 65,
            'growth_potential': 88
        },
        'recommendations': [
            "建议深入学习云原生技术栈",
            "可考虑向全栈工程师方向发展",
            "加强项目管理和团队领导经验"
        ]
    }
    
    # 显示演示
    display_talent_profile(sample_data)

if __name__ == "__main__":
    demo_visualization()