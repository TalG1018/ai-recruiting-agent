"""
招聘要求管理模块
处理招聘要求的设置、编辑和管理工作流程
"""
import streamlit as st
from datetime import datetime
from typing import List, Dict, Any
import logging
import json

logger = logging.getLogger(__name__)

def edit_job_requirements():
    """编辑招聘要求 - 简化版"""
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 2rem;
    ">
        <h2 style="margin: 0; color: white;">📝 职位发布</h2>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">
            发布新职位：只需填写职位名称、工作要求和福利待遇
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # 简化的职位信息输入
    st.subheader("📋 职位信息")
    
    # 职位名称
    title = st.text_input("💼 职位名称 *", 
                         value=st.session_state.temp_title if 'temp_title' in st.session_state else '',
                         placeholder="例如：Python开发工程师",
                         key="job_title_simple")
    
    # 工作要求
    st.subheader("📋 工作要求")
    requirements = st.text_area(
        "请输入工作要求 (每行一项)",
        height=200,
        value='\n'.join(st.session_state.temp_requirements.get('requirements', [])) if 'temp_requirements' in st.session_state and isinstance(st.session_state.temp_requirements.get('requirements', []), list) else '',
        placeholder="""熟练掌握Python编程
有3年以上开发经验
熟悉Django/Flask框架
具备良好的沟通能力""",
        key="job_requirements_simple"
    )
    
    # 福利待遇
    st.subheader("🎁 福利待遇")
    benefits = st.text_area(
        "请输入福利待遇 (每行一项)",
        height=150,
        value='\n'.join(st.session_state.temp_requirements.get('benefits', [])) if 'temp_requirements' in st.session_state and isinstance(st.session_state.temp_requirements.get('benefits', []), list) else '',
        placeholder="""月薪15K-25K
五险一金
带薪年假
弹性工作制
定期团建活动""",
        key="job_benefits_simple"
    )
    
    # 发布按钮
    st.markdown("---")
    if st.button("📤 发布职位", type="primary", use_container_width=True):
        if not title.strip():
            st.error("❌ 请填写职位名称")
            return
        
        if not requirements.strip():
            st.error("❌ 请填写工作要求")
            return
            
        # 保存到会话状态
        st.session_state.temp_title = title.strip()
        st.session_state.temp_requirements = {
            'title': title.strip(),
            'requirements': [req.strip() for req in requirements.strip().split('\n') if req.strip()],
            'benefits': [ben.strip() for ben in benefits.strip().split('\n') if ben.strip()]
        }
        
        # 直接创建并发布职位到Redis
        success = create_and_publish_direct_to_redis()
        
        if success:
            st.success("🎉 职位发布成功！")
            st.info("候选人页面已实时更新")
            
            # 清空表单
            st.session_state.temp_title = ""
            st.session_state.temp_requirements = {}
            st.rerun()
        else:
            st.error("❌ 职位发布失败，请重试")

def create_and_publish_direct_to_redis():
    """直接创建并发布职位到Redis"""
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        import uuid
        
        store = JobPositionRedisStore()
        position_id = str(uuid.uuid4())
        now = datetime.now().isoformat()
        
        # 构建职位数据
        position_data = {
            'id': position_id,
            'title': st.session_state.temp_requirements['title'],
            'department': '',
            'location': '',
            'employment_type': '全职',
            'experience_required': '',
            'education_required': '',
            'salary_range': '',
            'jd_content': '',
            'requirements': st.session_state.temp_requirements['requirements'],
            'benefits': st.session_state.temp_requirements['benefits'],
            'skills_required': st.session_state.temp_requirements['requirements'],  # 使用要求作为技能
            'created_by': st.session_state.current_user,
            'status': 'published',
            'created_at': now,
            'updated_at': now,
            'published_at': now
        }
        
        # 保存到Redis
        position_key = f"job_positions:{position_id}"
        if store.redis.hmset(position_key, position_data):
            # 添加到索引和发布集合
            store.redis.sadd("job_positions:index", position_id)
            store.redis.sadd("job_positions:published", position_id)
            
            st.write(f"📊 职位已保存到Redis，ID: {position_id}")
            return True
        else:
            return False
            
    except Exception as e:
        st.error(f"保存到Redis失败: {str(e)}")
        return False



def show_requirements_preview():
    """显示招聘要求预览"""
    if st.session_state.temp_requirements:
        st.subheader("📋 招聘要求预览")
        req = st.session_state.temp_requirements
        
        st.markdown(f"""
        **职位名称:** {req['title']}
        
        **基本信息:**
        - 部门: {req['department'] or '未指定'}
        - 地点: {req['location'] or '未指定'}
        - 类型: {req['employment_type']}
        - 经验: {req['experience_required'] or '不限'}
        - 学历: {req['education_required'] or '不限'}
        - 薪资: {req['salary_range'] or '面议'}
        
        **核心技能:**
        """ + "\n".join([f"- {skill}" for skill in req['skills_required']]) if req['skills_required'] else "无特定要求")
        
        if st.button("✏️ 编辑招聘要求"):
            st.session_state.workflow_step = 'requirements'
            st.rerun()