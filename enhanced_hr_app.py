"""增强版HR应用 - 集成面试安排功能"""
import streamlit as st
import sys
import os
from datetime import datetime
sys.path.append('/root/lanyun-tmp/ai-recruiting-agent')

# 导入现有HR工具
from src.hr_tools.auth import check_login, show_login_page, show_logout_button

# 导入主界面函数
def show_main_interface():
    """显示主界面"""
    import streamlit as st
    # 页面头部
    st.markdown("""
    <div class="main-header">
        <h1>🏢 HR招聘管理系统</h1>
        <p>欢迎回来，{username}！</p>
    </div>
    """.format(username=st.session_state.current_user), unsafe_allow_html=True)
    
    # 显示统计信息
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("职位总数", "1", "0")
    with col2:
        st.metric("待处理申请", "0", "0")
    with col3:
        st.metric("今日访问", "0", "0")
    
    st.info("系统正在运行中...")
from src.tools.hr_interview_scheduler import show_hr_interview_scheduler

def main():
    st.set_page_config(
        page_title="AI招聘管理系统 - HR版",
        page_icon="👔",
        layout="wide"
    )
    
    # 检查登录状态
    if not check_login():
        show_login_page()
        return
    
    # 显示登出按钮
    show_logout_button()
    
    # 主界面导航
    st.sidebar.title("🧭 导航菜单")
    
    # 主要功能选项
    menu_options = [
        "📊 仪表板",
        "📋 职位管理", 
        "👥 申请管理",
        "🎯 面试安排",
        "📈 人才分析"
    ]
    
    selected_menu = st.sidebar.selectbox("选择功能", menu_options, key="main_menu")
    
    # 根据选择显示相应界面
    if selected_menu == "📊 仪表板":
        show_main_interface()
        
    elif selected_menu == "🎯 面试安排":
        st.header("🎯 面试安排中心")
        show_hr_interview_scheduler()
        
    elif selected_menu == "📋 职位管理":
        # 导入并显示职位管理功能
        from src.hr_tools.position_manager import show_simple_position_list, show_simple_position_creator
        tab1, tab2 = st.tabs(["📝 发布新职位", "📋 职位列表"])
        with tab1:
            show_simple_position_creator()
        with tab2:
            show_simple_position_list()
        
    elif selected_menu == "👥 申请管理":
        # 导入并显示申请管理功能
        from src.hr_tools.application_manager import show_application_dashboard
        show_application_dashboard()
        
    elif selected_menu == "📈 人才分析":
        # 导入并显示人才分析功能
        from src.hr_tools.talent_management import show_talent_analysis_interface
        show_talent_analysis_interface()
    
    # 底部信息
    st.sidebar.markdown("---")
    st.sidebar.info("""
    **系统信息:**
    - 当前用户: {username}
    - 系统版本: v2.0
    - 最后更新: 2026-02-16
    """.format(username=st.session_state.get('current_user', 'Unknown')))

if __name__ == "__main__":
    main()