"""集成版候选人认证和面试管理模块"""
import streamlit as st
import sys
import os
from datetime import datetime
sys.path.append('/root/lanyun-tmp/ai-recruiting-agent')

from src.tools.interview_scheduler_db import get_scheduler_db

class IntegratedCandidateAuth:
    def __init__(self):
        self.db = get_scheduler_db()
        self.init_session_state()
    
    def init_session_state(self):
        """初始化候选人会话状态"""
        if 'candidate_logged_in' not in st.session_state:
            st.session_state.candidate_logged_in = False
        if 'candidate_user' not in st.session_state:
            st.session_state.candidate_user = None
        if 'show_auth_interface' not in st.session_state:
            st.session_state.show_auth_interface = False
    
    def show_auth_buttons(self):
        """在候选人页面显示认证按钮"""
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("---")
            auth_col1, auth_col2 = st.columns(2)
            with auth_col1:
                if st.button("🔑 候选人登录", type="secondary"):
                    st.session_state.show_auth_interface = True
                    st.rerun()
            with auth_col2:
                if st.button("📝 新用户注册", type="primary"):
                    st.session_state.show_auth_interface = True
                    st.rerun()
            st.markdown("---")
    
    def show_auth_interface(self):
        """显示认证界面"""
        st.title("🎯 候选人认证中心")
        
        tab1, tab2 = st.tabs(["🔑 登录", "📝 注册"])
        
        with tab1:
            st.subheader("用户登录")
            username = st.text_input("用户名", key="candidate_login_username")
            password = st.text_input("密码", type="password", key="candidate_login_password")
            
            if st.button("登录", type="primary"):
                if username and password:
                    user = self.db.authenticate_user(username, password)
                    if user:
                        st.session_state.candidate_logged_in = True
                        st.session_state.candidate_user = user
                        st.success(f"欢迎回来，{user['username']}！")
                        st.session_state.show_auth_interface = False
                        st.rerun()
                    else:
                        st.error("用户名或密码错误")
                else:
                    st.warning("请输入用户名和密码")
        
        with tab2:
            st.subheader("新用户注册")
            new_username = st.text_input("用户名*", key="candidate_register_username")
            email = st.text_input("邮箱*", key="candidate_register_email")
            new_password = st.text_input("密码*", type="password", key="candidate_register_password")
            confirm_password = st.text_input("确认密码*", type="password", key="candidate_confirm_password")
            
            if st.button("注册", type="primary"):
                if self.validate_registration(new_username, email, new_password, confirm_password):
                    if self.db.create_user(new_username, email, new_password):
                        st.success("注册成功！请登录")
                        st.session_state.show_auth_interface = False
                        st.rerun()
                    else:
                        st.error("用户名或邮箱已存在")
                else:
                    st.error("请检查输入信息")
    
    def validate_registration(self, username, email, password, confirm_password):
        """验证注册信息"""
        if not all([username, email, password, confirm_password]):
            return False
        if len(password) < 6:
            return False
        if password != confirm_password:
            return False
        if "@" not in email:
            return False
        return True
    
    def show_user_menu(self):
        """显示已登录用户的菜单"""
        user = st.session_state.candidate_user
        if user:
            with st.sidebar:
                st.markdown(f"**👤 {user['username']}**")
                st.markdown(f"*{user['email']}*")
                
                # 面试管理按钮
                if st.button("📋 我的面试", key="my_interviews"):
                    st.session_state.current_view = 'interviews'
                    st.rerun()
                
                # 退出登录
                if st.button("🚪 退出登录", key="logout"):
                    st.session_state.candidate_logged_in = False
                    st.session_state.candidate_user = None
                    st.session_state.current_view = 'main'
                    st.rerun()
    
    def show_interview_dashboard(self):
        """显示面试仪表板"""
        user = st.session_state.candidate_user
        st.title(f"📋 {user['username']} 的面试管理")
        
        # 获取面试信息
        interviews = self.db.get_candidate_interviews(user['id'])
        
        # 统计信息
        total_interviews = len(interviews)
        upcoming_interviews = len([i for i in interviews if i['status'] == 'scheduled' 
                                  and datetime.fromisoformat(i['scheduled_time']) > datetime.now()])
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("总面试数", total_interviews, "场")
        with col2:
            st.metric("待面试", upcoming_interviews, "场")
        
        st.markdown("---")
        
        if interviews:
            for interview in interviews:
                self.display_interview_card(interview)
        else:
            st.info("📋 暂无面试安排")
            st.info("💡 通过AI初筛后，HR会为您安排面试")
    
    def display_interview_card(self, interview):
        """显示面试卡片"""
        scheduled_time = datetime.fromisoformat(interview['scheduled_time'])
        time_diff = scheduled_time - datetime.now()
        
        status_emojis = {
            'scheduled': '🕒',
            'completed': '✅',
            'cancelled': '❌'
        }
        
        with st.expander(f"{status_emojis.get(interview['status'], '❓')} {interview['position_id']} - {scheduled_time.strftime('%Y-%m-%d %H:%M')}"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**📅 面试信息**")
                st.write(f"**时间**: {scheduled_time.strftime('%Y年%m月%d日 %H:%M')}")
                st.write(f"**时长**: {interview['duration']} 分钟")
                st.write(f"**类型**: {interview['interview_type']}")
                st.write(f"**状态**: {interview['status']}")
                
                if interview['status'] == 'scheduled' and time_diff.days > 0:
                    st.info(f"⏰ 距离面试还有 {time_diff.days} 天")
            
            with col2:
                st.markdown("**👤 联系信息**")
                st.write(f"**HR**: {interview['hr_name']}")
                st.write(f"**邮箱**: {interview['hr_email']}")
                
                if interview['meeting_link']:
                    st.write(f"**会议链接**: [点击加入]({interview['meeting_link']})")
                if interview['location']:
                    st.write(f"**地点**: {interview['location']}")
            
            if interview['status'] == 'scheduled':
                st.markdown("---")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✅ 确认参加", key=f"confirm_{interview['id']}"):
                        st.success("已确认参加面试")
                with col2:
                    if st.button("❓ 联系HR", key=f"contact_{interview['id']}"):
                        st.info(f"HR邮箱: {interview['hr_email']}")

# 创建全局实例
integrated_auth = IntegratedCandidateAuth()

def show_integrated_candidate_auth():
    """显示集成的候选人认证功能"""
    return integrated_auth

def integrate_candidate_auth_in_main_app():
    """在主候选人应用中集成认证功能"""
    # 这个函数将在主应用中调用
    auth_manager = show_integrated_candidate_auth()
    
    # 如果用户已登录，显示用户菜单
    if st.session_state.candidate_logged_in:
        auth_manager.show_user_menu()
        
        # 如果在面试视图，显示面试仪表板
        if st.session_state.get('current_view') == 'interviews':
            auth_manager.show_interview_dashboard()
            return True  # 表示显示面试界面
    
    # 如果需要显示认证界面
    elif st.session_state.show_auth_interface:
        auth_manager.show_auth_interface()
        return True  # 表示显示认证界面
    
    # 否则显示正常的职位申请流程
    return False

if __name__ == "__main__":
    # 测试运行
    st.set_page_config(page_title="集成认证测试")
    integrate_candidate_auth_in_main_app()