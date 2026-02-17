"""
福利待遇管理模块
处理员工福利、薪酬包和待遇设置
"""
import streamlit as st
from datetime import datetime
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

def edit_benefits_package():
    """编辑福利待遇包"""
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 2rem;
    ">
        <h2 style="margin: 0; color: white;">💝 福利待遇设置</h2>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">
            为优秀人才提供有竞争力的薪酬福利包
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # 薪酬结构
    st.subheader("💰 薪酬结构")
    col1, col2 = st.columns(2)
    
    with col1:
        base_salary = st.number_input("基本工资 (元/月)", min_value=0, step=1000)
        performance_bonus = st.number_input("绩效奖金 (元/年)", min_value=0, step=1000)
        annual_bonus = st.number_input("年终奖 (月数)", min_value=0.0, step=0.5, format="%.1f")
    
    with col2:
        stock_options = st.number_input("股票期权 (股)", min_value=0, step=100)
        other_income = st.number_input("其他收入 (元/年)", min_value=0, step=1000)
    
    # 社保公积金
    st.subheader("🛡️ 社保公积金")
    insurance_package = st.multiselect(
        "社保公积金套餐",
        ["五险一金", "补充医疗保险", "商业保险", "企业年金"],
        default=["五险一金"]
    )
    
    # 假期福利
    st.subheader("🌴 假期福利")
    col1, col2 = st.columns(2)
    
    with col1:
        annual_leave = st.number_input("年假天数", min_value=0, max_value=30, value=15)
        sick_leave = st.number_input("病假天数", min_value=0, max_value=30, value=10)
    
    with col2:
        personal_leave = st.number_input("事假天数", min_value=0, max_value=15, value=5)
        maternity_leave = st.number_input("产假天数", min_value=0, max_value=180, value=98)
    
    # 办公环境
    st.subheader("🏢 办公环境")
    office_benefits = st.multiselect(
        "办公福利",
        ["弹性工作制", "远程办公", "免费午餐", "下午茶", "健身房", 
         "休息区", "按摩椅", "交通补贴", "通讯补贴"],
        default=["弹性工作制", "免费午餐"]
    )
    
    # 培训发展
    st.subheader("📚 培训发展")
    training_benefits = st.multiselect(
        "培训福利",
        ["技术培训", "管理培训", "外部学习", "读书基金", "认证考试报销",
         "职业规划指导", "导师制度", "晋升通道"],
        default=["技术培训", "职业规划指导"]
    )
    
    # 其他福利
    st.subheader("🎁 其他福利")
    other_benefits = st.text_area(
        "自定义福利 (每行一项)",
        height=100,
        placeholder="""节日礼品
生日福利  
团建活动
体检福利
子女教育补贴"""
    )
    
    # 操作按钮
    st.markdown("---")
    col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
    
    with col1:
        if st.button("💾 保存福利", type="primary", use_container_width=True):
            # 保存到会话状态
            st.session_state.temp_benefits = {
                'compensation': {
                    'base_salary': base_salary,
                    'performance_bonus': performance_bonus,
                    'annual_bonus': annual_bonus,
                    'stock_options': stock_options,
                    'other_income': other_income
                },
                'insurance': insurance_package,
                'leave': {
                    'annual_leave': annual_leave,
                    'sick_leave': sick_leave,
                    'personal_leave': personal_leave,
                    'maternity_leave': maternity_leave
                },
                'office': office_benefits,
                'training': training_benefits,
                'other': [b.strip() for b in other_benefits.strip().split('\n') if b.strip()]
            }
            
            # 调试信息
            st.write("✅ 福利待遇已保存到会话状态:")
            st.write(st.session_state.temp_benefits)
            
            st.success("✅ 福利待遇已保存！")
    
    with col2:
        if st.button("📋 预览福利", use_container_width=True):
            show_benefits_preview()
    
    with col3:
        if st.button("🔙 返回要求", use_container_width=True):
            st.session_state.workflow_step = 'requirements'
            st.rerun()
    
    with col4:
        if st.button("🚀 完成发布", type="secondary", use_container_width=True):
            if st.session_state.temp_title and st.session_state.temp_requirements:
                create_and_publish_position()
            else:
                st.warning("请先完成招聘要求设置")

def show_benefits_preview():
    """显示福利待遇预览"""
    if st.session_state.temp_benefits:
        st.subheader("💝 福利待遇预览")
        benefits = st.session_state.temp_benefits
        
        # 薪酬预览
        comp = benefits['compensation']
        st.markdown(f"""
        **薪酬结构:**
        - 基本工资: {comp['base_salary']} 元/月
        - 绩效奖金: {comp['performance_bonus']} 元/年
        - 年终奖: {comp['annual_bonus']} 个月
        - 股票期权: {comp['stock_options']} 股
        """)
        
        # 福利预览
        st.markdown("**社保公积金:** " + ", ".join(benefits['insurance']))
        st.markdown("**假期福利:** 年假{0}天，病假{1}天".format(
            benefits['leave']['annual_leave'], 
            benefits['leave']['sick_leave']
        ))
        st.markdown("**办公福利:** " + ", ".join(benefits['office']))
        st.markdown("**培训发展:** " + ", ".join(benefits['training']))

def create_and_publish_position():
    """创建并发布职位"""
    try:
        # 整合所有信息
        temp_req = st.session_state.temp_requirements
        position_data = {
            'title': temp_req.get('title', ''),
            'department': temp_req.get('department', ''),
            'location': temp_req.get('location', ''),
            'employment_type': temp_req.get('employment_type', '全职'),
            'experience_required': temp_req.get('experience_required', ''),
            'education_required': temp_req.get('education_required', ''),
            'salary_range': temp_req.get('salary_range', ''),
            'jd_content': '',  # 可以从其他字段组合生成
            'requirements': temp_req.get('skills_required', []),  # 使用技能要求作为招聘要求
            'benefits': st.session_state.temp_benefits,
            'skills_required': temp_req.get('skills_required', []),
            'created_by': st.session_state.current_user,
            'status': 'published',
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }
        
        # 调试信息：显示最终传递给create_job_position的数据
        st.write("📤 准备传递给数据库的职位数据:")
        for key, value in position_data.items():
            st.write(f"  {key}: {value} (类型: {type(value).__name__})")
        
        # 保存到数据库
        from src.memory.job_position_redis import create_job_position, JobPositionRedisStore
        position_id = create_job_position(**position_data)
        
        # 调试信息：显示创建结果
        st.write(f"📊 数据库返回的职位ID: {position_id} (类型: {type(position_id).__name__})")
        
        if position_id:
            # 发布职位
            store = JobPositionRedisStore()
            publish_success = store.publish_position(position_id)
            
            if publish_success:
                st.success("🎉 职位创建并发布成功！")
                st.info(f"职位ID: {position_id}")
            else:
                st.error("职位发布失败")
                return
            
            # 重置会话状态
            st.session_state.temp_title = ""
            st.session_state.temp_requirements = []
            st.session_state.temp_benefits = {}
            st.session_state.workflow_step = 'requirements'
            
            if st.button("➕ 创建新职位"):
                st.rerun()
        else:
            st.error("职位创建失败，请重试")
            
    except Exception as e:
        st.error(f"发布失败: {str(e)}")
        logger.error(f"职位发布错误: {str(e)}")