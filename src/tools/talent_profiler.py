"""
智能人才画像系统
Enhanced Talent Profiling System
"""
import json
import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import numpy as np
from collections import Counter

@dataclass
class SkillAssessment:
    """技能评估数据类"""
    skill_name: str
    proficiency_level: float  # 0-100
    experience_years: float
    relevance_score: float    # 与职位相关性 0-100

@dataclass
class PersonalityTraits:
    """性格特质评估"""
    openness: float          # 开放性 0-100
    conscientiousness: float # 尽责性 0-100
    extraversion: float      # 外向性 0-100
    agreeableness: float     # 宜人性 0-100
    neuroticism: float       # 神经质 0-100

@dataclass
class CareerTrajectory:
    """职业轨迹分析"""
    career_progression_rate: float  # 职业发展速度 0-100
    job_stability: float           # 工作稳定性 0-100
    promotion_frequency: float     # 晋升频率
    skill_diversification: float   # 技能多样化程度 0-100

@dataclass
class MarketAnalysis:
    """市场价值分析"""
    market_salary_range: tuple     # (最低, 最高) 薪资范围
    demand_level: float           # 市场需求热度 0-100
    competition_index: float      # 竞争激烈程度 0-100
    growth_potential: float       # 成长潜力 0-100

@dataclass
class TalentProfile:
    """完整的人才画像"""
    candidate_id: str
    technical_skills: List[SkillAssessment]
    soft_skills: List[SkillAssessment]
    personality_traits: PersonalityTraits
    career_trajectory: CareerTrajectory
    market_analysis: MarketAnalysis
    overall_score: float          # 综合评分 0-100
    strengths: List[str]          # 核心优势
    development_areas: List[str]  # 待提升领域
    recommendations: List[str]    # 发展建议
    generated_at: datetime

class TalentProfiler:
    """智能人才画像系统主类"""
    
    def __init__(self):
        # 技能关键词库
        self.technical_keywords = {
            '编程语言': ['Python', 'Java', 'JavaScript', 'C++', 'Go', 'Rust', 'PHP', 'Swift', 'Kotlin'],
            '前端技术': ['React', 'Vue', 'Angular', 'HTML', 'CSS', 'TypeScript', 'Webpack'],
            '后端技术': ['Spring', 'Django', 'Flask', 'Node.js', 'Express', 'FastAPI'],
            '数据库': ['MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Oracle', 'SQL Server'],
            '云计算': ['AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', '微服务'],
            'AI/ML': ['TensorFlow', 'PyTorch', 'Scikit-learn', '机器学习', '深度学习', 'NLP'],
            '数据分析': ['Pandas', 'NumPy', 'Tableau', 'Power BI', '数据可视化']
        }
        
        # 软技能关键词库
        self.soft_skill_keywords = {
            '领导力': ['领导', '管理', '带领团队', '项目管理', '协调'],
            '沟通能力': ['沟通', '表达', '演讲', '汇报', '协作'],
            '解决问题': ['解决', '分析', '调试', '优化', '改进'],
            '学习能力': ['学习', '掌握', '研究', '探索', '适应'],
            '创新能力': ['创新', '创造', '设计', '构思', '突破']
        }
        
        # 行业薪资基准数据
        self.salary_benchmarks = {
            '技术': {'entry': 15000, 'mid': 25000, 'senior': 40000},
            '产品': {'entry': 12000, 'mid': 22000, 'senior': 35000},
            '设计': {'entry': 10000, 'mid': 18000, 'senior': 30000}
        }

    def generate_profile(self, resume_text: str, position_requirements: Dict = None) -> TalentProfile:
        """生成完整的人才画像"""
        # 1. 技能分析
        technical_skills = self._analyze_technical_skills(resume_text)
        soft_skills = self._analyze_soft_skills(resume_text)
        
        # 2. 性格特质推断
        personality = self._infer_personality_traits(resume_text)
        
        # 3. 职业轨迹分析
        trajectory = self._analyze_career_trajectory(resume_text)
        
        # 4. 市场价值评估
        market_analysis = self._assess_market_value(resume_text, technical_skills)
        
        # 5. 综合评分和建议
        overall_score = self._calculate_overall_score(
            technical_skills, soft_skills, personality, trajectory
        )
        strengths = self._identify_strengths(technical_skills, soft_skills, personality)
        development_areas = self._identify_development_areas(technical_skills, soft_skills, personality)
        recommendations = self._generate_recommendations(development_areas, trajectory)
        
        return TalentProfile(
            candidate_id=f"profile_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            technical_skills=technical_skills,
            soft_skills=soft_skills,
            personality_traits=personality,
            career_trajectory=trajectory,
            market_analysis=market_analysis,
            overall_score=overall_score,
            strengths=strengths,
            development_areas=development_areas,
            recommendations=recommendations,
            generated_at=datetime.now()
        )

    def _analyze_technical_skills(self, resume_text: str) -> List[SkillAssessment]:
        """分析技术技能"""
        skills_found = []
        resume_lower = resume_text.lower()
        
        # 查找技术技能
        for category, keywords in self.technical_keywords.items():
            for skill in keywords:
                if skill.lower() in resume_lower:
                    # 计算熟练度（基于出现频率和上下文）
                    frequency = resume_lower.count(skill.lower())
                    proficiency = min(20 + frequency * 15, 100)  # 基础20分，每出现一次加15分
                    
                    # 估算经验年限
                    experience_years = self._estimate_experience_years(resume_text, skill)
                    
                    skills_found.append(SkillAssessment(
                        skill_name=skill,
                        proficiency_level=proficiency,
                        experience_years=experience_years,
                        relevance_score=self._calculate_relevance(skill, category)
                    ))
        
        return sorted(skills_found, key=lambda x: x.proficiency_level, reverse=True)[:10]

    def _analyze_soft_skills(self, resume_text: str) -> List[SkillAssessment]:
        """分析软技能"""
        skills_found = []
        resume_lower = resume_text.lower()
        
        for skill_category, keywords in self.soft_skill_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in resume_lower:
                    score += 20
            
            if score > 0:
                skills_found.append(SkillAssessment(
                    skill_name=skill_category,
                    proficiency_level=min(score, 100),
                    experience_years=0,  # 软技能难以量化经验
                    relevance_score=80   # 软技能普遍重要
                ))
        
        return sorted(skills_found, key=lambda x: x.proficiency_level, reverse=True)

    def _infer_personality_traits(self, resume_text: str) -> PersonalityTraits:
        """基于简历内容推断性格特质"""
        text_lower = resume_text.lower()
        
        # 基于关键词推断各维度分数
        openness = self._calculate_trait_score(text_lower, 
            ['创新', '研究', '探索', '学习', '新技术', '开源'], 
            ['传统', '保守', '按部就班'])
            
        conscientiousness = self._calculate_trait_score(text_lower,
            ['负责', '严谨', '准时', '细节', '质量', '计划'],
            ['随意', '灵活', '变通'])
            
        extraversion = self._calculate_trait_score(text_lower,
            ['沟通', '协作', '团队', '演讲', '社交'],
            ['独立', '自主', '个人'])
            
        agreeableness = self._calculate_trait_score(text_lower,
            ['合作', '帮助', '支持', '理解', '包容'],
            ['竞争', '强势', '主导'])
            
        neuroticism = 100 - self._calculate_trait_score(text_lower,
            ['稳定', '冷静', '抗压', '调节'],
            ['焦虑', '压力', '紧张', '担忧'])
        
        return PersonalityTraits(
            openness=openness,
            conscientiousness=conscientiousness,
            extraversion=extraversion,
            agreeableness=agreeableness,
            neuroticism=neuroticism
        )

    def _analyze_career_trajectory(self, resume_text: str) -> CareerTrajectory:
        """分析职业发展轨迹"""
        # 提取工作经历时间
        time_pattern = r'(\d{4})[年\-\.](\d{1,2})?[月]?'
        dates = re.findall(time_pattern, resume_text)
        
        if len(dates) < 2:
            return CareerTrajectory(50, 50, 0, 50)
        
        # 计算职业发展指标
        career_span = len(set([date[0] for date in dates]))  # 不同年份数
        progression_rate = min(career_span * 20, 100)
        
        # 工作稳定性（换工作频率）
        job_changes = len(dates) // 2  # 假设每份工作有开始和结束时间
        stability = max(100 - job_changes * 15, 20)
        
        # 技能多样化
        unique_skills = len(set([
            skill.skill_name.lower() 
            for skill in self._analyze_technical_skills(resume_text)
        ]))
        diversification = min(unique_skills * 10, 100)
        
        return CareerTrajectory(
            career_progression_rate=progression_rate,
            job_stability=stability,
            promotion_frequency=job_changes / max(career_span, 1),
            skill_diversification=diversification
        )

    def _assess_market_value(self, resume_text: str, technical_skills: List[SkillAssessment]) -> MarketAnalysis:
        """评估市场价值"""
        # 基于技能组合确定行业类别
        industry = self._determine_industry(technical_skills)
        
        # 计算技能密度得分
        skill_density = sum(skill.proficiency_level for skill in technical_skills[:5]) / 5
        
        # 市场需求热度
        demand_level = self._calculate_demand_level(industry, technical_skills)
        
        # 竞争指数
        competition_index = 100 - demand_level  # 需求越高竞争越激烈
        
        # 成长潜力
        growth_potential = min(skill_density * 1.2, 100)
        
        # 薪资范围估算
        base_salary = self.salary_benchmarks.get(industry, self.salary_benchmarks['技术'])
        min_salary = int(base_salary['entry'] * (skill_density / 50))
        max_salary = int(base_salary['senior'] * (skill_density / 70))
        
        return MarketAnalysis(
            market_salary_range=(min_salary, max_salary),
            demand_level=demand_level,
            competition_index=competition_index,
            growth_potential=growth_potential
        )

    def _calculate_overall_score(self, technical_skills, soft_skills, personality, trajectory) -> float:
        """计算综合评分"""
        # 权重分配
        weights = {
            'technical': 0.4,
            'soft': 0.2,
            'personality': 0.2,
            'trajectory': 0.2
        }
        
        # 技术技能平均分
        tech_avg = np.mean([s.proficiency_level for s in technical_skills]) if technical_skills else 50
        
        # 软技能平均分
        soft_avg = np.mean([s.proficiency_level for s in soft_skills]) if soft_skills else 50
        
        # 性格特质平衡度（标准差越小越好）
        traits = [personality.openness, personality.conscientiousness, 
                 personality.extraversion, personality.agreeableness, personality.neuroticism]
        trait_balance = 100 - np.std(traits)  # 标准差越小，平衡度越高
        
        # 职业轨迹健康度
        trajectory_health = np.mean([
            trajectory.career_progression_rate,
            trajectory.job_stability,
            trajectory.skill_diversification
        ])
        
        # 加权计算总分
        total_score = (
            tech_avg * weights['technical'] +
            soft_avg * weights['soft'] +
            trait_balance * weights['personality'] +
            trajectory_health * weights['trajectory']
        )
        
        return round(total_score, 2)

    def _identify_strengths(self, technical_skills, soft_skills, personality) -> List[str]:
        """识别核心优势"""
        strengths = []
        
        # 技术强项
        top_tech = sorted(technical_skills, key=lambda x: x.proficiency_level, reverse=True)[:3]
        for skill in top_tech:
            if skill.proficiency_level > 70:
                strengths.append(f"{skill.skill_name}技能突出({int(skill.proficiency_level)}分)")
        
        # 软技能强项
        top_soft = sorted(soft_skills, key=lambda x: x.proficiency_level, reverse=True)[:2]
        for skill in top_soft:
            if skill.proficiency_level > 60:
                strengths.append(f"{skill.skill_name}能力强")
        
        # 性格优势
        if personality.conscientiousness > 75:
            strengths.append("工作认真负责")
        if personality.openness > 70:
            strengths.append("思维开放创新")
        if personality.extraversion > 65:
            strengths.append("善于沟通协作")
            
        return strengths[:5]  # 返回前5个主要优势

    def _identify_development_areas(self, technical_skills, soft_skills, personality) -> List[str]:
        """识别待提升领域"""
        areas = []
        
        # 技能短板
        avg_tech = np.mean([s.proficiency_level for s in technical_skills]) if technical_skills else 50
        if avg_tech < 60:
            areas.append("技术技能整体需要加强")
        
        # 软技能不足
        if not soft_skills or np.mean([s.proficiency_level for s in soft_skills]) < 50:
            areas.append("软技能有待提升")
        
        # 性格改善空间
        if personality.neuroticism > 70:
            areas.append("情绪管理能力需要加强")
        if personality.conscientiousness < 50:
            areas.append("工作条理性有待提高")
            
        return areas[:3]

    def _generate_recommendations(self, development_areas: List[str], trajectory: CareerTrajectory) -> List[str]:
        """生成发展建议"""
        recommendations = []
        
        # 基于待提升领域给出建议
        for area in development_areas:
            if "技术技能" in area:
                recommendations.append("建议系统学习核心技术栈，参与实际项目实践")
            elif "软技能" in area:
                recommendations.append("可通过培训和实践提升沟通协作能力")
            elif "情绪管理" in area:
                recommendations.append("建议学习压力管理和情绪调节技巧")
        
        # 基于职业轨迹给出建议
        if trajectory.career_progression_rate < 50:
            recommendations.append("建议制定明确的职业发展规划")
        if trajectory.job_stability < 60:
            recommendations.append("可在当前岗位深耕，积累核心竞争力")
        if trajectory.skill_diversification < 50:
            recommendations.append("适当拓展技能边界，增强适应性")
            
        return recommendations or ["继续保持现有优势，稳步发展"]

    # 辅助方法
    def _calculate_trait_score(self, text: str, positive_keywords: List[str], negative_keywords: List[str]) -> float:
        """计算性格特质得分"""
        positive_count = sum(1 for keyword in positive_keywords if keyword in text)
        negative_count = sum(1 for keyword in negative_keywords if keyword in text)
        total_mentions = positive_count + negative_count
        
        if total_mentions == 0:
            return 50  # 默认中等分数
            
        score = (positive_count / total_mentions) * 100
        return max(20, min(80, score))  # 限制在合理范围内

    def _estimate_experience_years(self, resume_text: str, skill: str) -> float:
        """估算某项技能的经验年限"""
        # 简化的经验估算逻辑
        patterns = [
            rf'{skill}.*?(\d+)\s*(?:年|years?)',
            rf'(\d+)\s*(?:年|years?).*?{skill}',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, resume_text, re.IGNORECASE)
            if matches:
                return float(max(matches))  # 返回最大的年限数字
        
        # 如果没找到具体年限，根据技能熟练度推测
        return 1.0  # 默认1年经验

    def _calculate_relevance(self, skill: str, category: str) -> float:
        """计算技能与类别的相关性"""
        relevance_map = {
            '编程语言': 90,
            '前端技术': 85,
            '后端技术': 85,
            '数据库': 80,
            '云计算': 85,
            'AI/ML': 90,
            '数据分析': 75
        }
        return relevance_map.get(category, 70)

    def _determine_industry(self, technical_skills: List[SkillAssessment]) -> str:
        """根据技能确定所属行业"""
        skill_names = [s.skill_name.lower() for s in technical_skills]
        
        if any('tensorflow' in skill or 'pytorch' in skill or '机器学习' in skill for skill in skill_names):
            return '技术'
        elif any('react' in skill or 'vue' in skill or 'angular' in skill for skill in skill_names):
            return '技术'
        elif any('tableau' in skill or 'power bi' in skill for skill in skill_names):
            return '技术'
        else:
            return '技术'  # 默认技术行业

    def _calculate_demand_level(self, industry: str, skills: List[SkillAssessment]) -> float:
        """计算市场需求热度"""
        # 基于热门技能和行业趋势
        hot_skills = ['Python', 'AI', '机器学习', '云计算', '大数据']
        hot_count = sum(1 for skill in skills if skill.skill_name in hot_skills)
        
        base_demand = {'技术': 80, '产品': 70, '设计': 60}.get(industry, 70)
        demand_boost = hot_count * 5
        
        return min(base_demand + demand_boost, 100)

    def export_profile_report(self, profile: TalentProfile) -> str:
        """导出人才画像报告"""
        report = f"""
=== 智能人才画像报告 ===
生成时间: {profile.generated_at.strftime('%Y-%m-%d %H:%M:%S')}

📊 综合评分: {profile.overall_score}/100

💼 技术技能分析:
"""
        for skill in profile.technical_skills[:5]:
            report += f"  • {skill.skill_name}: {skill.proficiency_level:.1f}分 (经验{skill.experience_years}年)\n"
        
        report += f"\n🤝 软技能评估:\n"
        for skill in profile.soft_skills:
            report += f"  • {skill.skill_name}: {skill.proficiency_level:.1f}分\n"
        
        report += f"\n🧠 性格特质:\n"
        traits = profile.personality_traits
        report += f"  • 开放性: {traits.openness:.1f}分\n"
        report += f"  • 尽责性: {traits.conscientiousness:.1f}分\n"
        report += f"  • 外向性: {traits.extraversion:.1f}分\n"
        report += f"  • 宜人性: {traits.agreeableness:.1f}分\n"
        report += f"  • 情绪稳定性: {100-traits.neuroticism:.1f}分\n"
        
        report += f"\n📈 职业发展轨迹:\n"
        traj = profile.career_trajectory
        report += f"  • 发展速度: {traj.career_progression_rate:.1f}分\n"
        report += f"  • 工作稳定性: {traj.job_stability:.1f}分\n"
        report += f"  • 技能多样化: {traj.skill_diversification:.1f}分\n"
        
        report += f"\n💰 市场价值:\n"
        market = profile.market_analysis
        report += f"  • 薪资区间: ¥{market.market_salary_range[0]:,} - ¥{market.market_salary_range[1]:,}\n"
        report += f"  • 市场需求: {market.demand_level:.1f}分\n"
        report += f"  • 成长潜力: {market.growth_potential:.1f}分\n"
        
        report += f"\n✨ 核心优势:\n"
        for strength in profile.strengths:
            report += f"  • {strength}\n"
        
        report += f"\n🎯 发展建议:\n"
        for rec in profile.recommendations:
            report += f"  • {rec}\n"
        
        report += "\n========================"
        return report

# 使用示例
if __name__ == "__main__":
    profiler = TalentProfiler()
    
    # 示例简历文本
    sample_resume = """
    张三，软件工程师，3年工作经验
    熟练掌握Python、Java编程语言
    精通React前端框架和Spring Boot后端开发
    有丰富的MySQL数据库设计经验
    曾负责大型分布式系统架构设计
    具备良好的团队协作和沟通能力
    在项目中展现出强烈的责任心和学习能力
    """
    
    # 生成人才画像
    profile = profiler.generate_profile(sample_resume)
    
    # 导出报告
    print(profiler.export_profile_report(profile))