"""
HR认证和会话管理模块
处理用户登录、权限验证和会话状态管理
"""
import streamlit as st
import hashlib
from datetime import datetime
from typing import Optional

# 默认管理员账户
ADMIN_USERS = {
    "root": "root123" 
}

def hash_password(password: str) -> str:
    """密码哈希处理"""
    return hashlib.sha256(password.encode()).hexdigest()

def authenticate_user(username: str, password: str) -> bool:
    """验证用户凭据"""
    if username in ADMIN_USERS:
        return hash_password(password) == hash_password(ADMIN_USERS[username])
    return False

def initialize_hr_session():
    """初始化HR会话状态"""
    if 'hr_authenticated' not in st.session_state:
        st.session_state.hr_authenticated = False
    if 'current_user' not in st.session_state:
        st.session_state.current_user = None
    if 'workflow_step' not in st.session_state:
        st.session_state.workflow_step = 'requirements'
    if 'temp_title' not in st.session_state:
        st.session_state.temp_title = ""
    if 'temp_requirements' not in st.session_state:
        st.session_state.temp_requirements = []
    if 'temp_benefits' not in st.session_state:
        st.session_state.temp_benefits = {}

def show_login_page():
    """显示登录页面"""
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 2rem;
    ">
        <h1 style="margin: 0; color: white;">🔐 HR招聘管理系统</h1>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">
            专业的企业级招聘管理平台
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.subheader("👤 管理员登录")
        
        username = st.text_input("用户名", key="login_username")
        password = st.text_input("密码", type="password", key="login_password")
        
        if st.button("登录", type="primary", use_container_width=True):
            if authenticate_user(username, password):
                st.session_state.hr_authenticated = True
                st.session_state.current_user = username
                st.success(f"欢迎，{username}!")
                st.rerun()
            else:
                st.error("用户名或密码错误")

def check_login():
    """检查用户登录状态"""
    initialize_hr_session()
    return st.session_state.get('hr_authenticated', False)

def login(username: str, password: str) -> bool:
    """用户登录"""
    if authenticate_user(username, password):
        st.session_state.hr_authenticated = True
        st.session_state.current_user = username
        return True
    return False

def logout():
    """用户登出"""
    st.session_state.hr_authenticated = False
    st.session_state.current_user = None

def show_logout_button():
    """显示登出按钮"""
    if st.sidebar.button("🚪 退出登录"):
        logout()
        st.rerun()