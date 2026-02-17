"""HR管理应用"""
import streamlit as st
from datetime import datetime
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# 导入认证模块
from src.hr_tools import auth
# 导入职位管理模块
from src.hr_tools.position_manager import (
    show_simple_position_creator,
    show_simple_position_list,
    show_simple_edit_form
)

# 导入人才画像模块
from src.hr_tools.talent_management import show_talent_analysis_interface
# 导入申请管理模块
from src.hr_tools.application_manager import show_application_dashboard

def main():
    """主应用函数"""
    st.set_page_config(
        page_title="HR招聘管理系统",
        page_icon="🏢",
        layout="wide"
    )
    
    # 自定义CSS样式
    st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }
    
    .feature-card {
        border: 2px solid #e0e0e0;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        background: white;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
    }
    
    .feature-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 15px rgba(0,0,0,0.2);
        border-color: #667eea;
    }
    
    .stats-number {
        font-size: 2.5rem;
        font-weight: bold;
        color: #667eea;
        text-align: center;
    }
    
    .stats-label {
        text-align: center;
        color: #666;
        font-size: 1.1rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # 检查登录状态
    if not auth.check_login():
        show_login_page()
        return
    
    # 显示主界面
    show_main_interface()

def show_login_page():
    """显示登录页面"""
    st.markdown("""
    <div class="main-header">
        <h1>🏢 HR招聘管理系统</h1>
        <p>简化版职位发布平台</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.subheader("🔐 管理员登录")
        
        username = st.text_input("用户名", key="login_username")
        password = st.text_input("密码", type="password", key="login_password")
        
        if st.button("登录", type="primary", use_container_width=True):
            if auth.login(username, password):
                st.success("登录成功！")
                st.rerun()
            else:
                st.error("用户名或密码错误")

def show_main_interface():
    """显示主界面"""
    # 页面头部
    st.markdown("""
    <div class="main-header">
        <h1>🏢 HR招聘管理系统</h1>
        <p>欢迎回来，{username}！</p>
    </div>
    """.format(username=st.session_state.current_user), unsafe_allow_html=True)
    
    # 显示统计信息
    show_statistics()
    
    # 主要功能区域
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📝 发布新职位", "📋 职位管理", "📬 申请管理", "🎯 人才画像分析", "🚪 退出登录"])
    
    with tab1:
        show_simple_position_creator()
    
    with tab2:
        # 检查是否有编辑状态
        if 'simple_editing_position_id' in st.session_state and st.session_state.simple_editing_position_id:
            show_simple_edit_form()
        else:
            show_simple_position_list()
    
    with tab3:
        # 申请管理功能
        show_application_dashboard()
    
    with tab4:
        # 人才画像分析功能
        show_talent_analysis_interface()
    
    with tab5:
        if st.button("🔚 退出登录", type="secondary", use_container_width=True):
            auth.logout()
            st.rerun()

def show_statistics():
    """显示统计信息"""
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        store = JobPositionRedisStore()
        
        # 获取统计数据
        all_positions = store.get_all_positions()
        published_positions = store.get_published_positions()
        
        total_count = len(all_positions)
        published_count = len(published_positions)
        draft_count = total_count - published_count
        
    except Exception as e:
        # 如果无法连接Redis，显示默认值
        total_count = 0
        published_count = 0
        draft_count = 0
        st.warning(f"无法获取实时统计数据: {str(e)}")
    
    # 显示统计卡片
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown('<div class="feature-card">', unsafe_allow_html=True)
        st.markdown('<div class="stats-number">{}</div>'.format(total_count), unsafe_allow_html=True)
        st.markdown('<div class="stats-label">总职位数</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="feature-card">', unsafe_allow_html=True)
        st.markdown('<div class="stats-number">{}</div>'.format(published_count), unsafe_allow_html=True)
        st.markdown('<div class="stats-label">已发布职位</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="feature-card">', unsafe_allow_html=True)
        st.markdown('<div class="stats-number">{}</div>'.format(draft_count), unsafe_allow_html=True)
        st.markdown('<div class="stats-label">草稿职位</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()