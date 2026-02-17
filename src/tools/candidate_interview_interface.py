"""候选人认证和面试查看界面"""
import streamlit as st
import sys
import os
from datetime import datetime
sys.path.append('/root/lanyun-tmp/ai-recruiting-agent')

from src.tools.interview_scheduler_db import get_scheduler_db

class CandidateInterviewInterface:
    def __init__(self):
        self.db = get_scheduler_db()
        self.init_session_state()
    
    def init_session_state(self):
        """初始化会话状态"""
        if 'candidate_logged_in' not in st.session_state:
            st.session_state.candidate_logged_in = False
        if 'candidate_user' not in st.session_state:
            st.session_state.candidate_user = None
    
    def show_login_register_page(self):
        """显示登录注册页面"""
        st.title("🎯 候选人面试管理系统")
        st.markdown("---")
        
        tab1, tab2 = st.tabs(["🔑 登录", "📝 注册"])
        
        with tab1:
            st.subheader("用户登录")
            username = st.text_input("用户名", key="login_username")
            password = st.text_input("密码", type="password", key="login_password")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("登录", type="primary", key="login_btn"):
                    if username and password:
                        user = self.db.authenticate_user(username, password)
                        if user:
                            st.session_state.candidate_logged_in = True
                            st.session_state.candidate_user = user
                            st.success(f"欢迎回来，{user['username']}！")
                            st.rerun()
                        else:
                            st.error("用户名或密码错误")
                    else:
                        st.warning("请输入用户名和密码")
            
            with col2:
                if st.button("访客查看", key="guest_view"):
                    st.info("访客模式：只能查看公开信息")
                    # 可以实现访客查看功能
        
        with tab2:
            st.subheader("新用户注册")
            new_username = st.text_input("用户名*", key="register_username")
            email = st.text_input("邮箱*", key="register_email")
            new_password = st.text_input("密码*", type="password", key="register_password")
            confirm_password = st.text_input("确认密码*", type="password", key="confirm_password")
            
            if st.button("注册", type="primary", key="register_btn"):
                if self.validate_registration(new_username, email, new_password, confirm_password):
                    if self.db.create_user(new_username, email, new_password):
                        st.success("注册成功！请登录")
                        st.session_state['active_tab'] = "🔑 登录"
                    else:
                        st.error("用户名或邮箱已存在")
                else:
                    st.error("请检查输入信息")
    
    def validate_registration(self, username, email, password, confirm_password):
        """验证注册信息"""
        if not all([username, email, password, confirm_password]):
            st.warning("所有字段都是必填的")
            return False
        
        if len(password) < 6:
            st.warning("密码长度至少6位")
            return False
        
        if password != confirm_password:
            st.warning("两次输入的密码不一致")
            return False
        
        if "@" not in email:
            st.warning("请输入有效的邮箱地址")
            return False
        
        return True
    
    def show_candidate_dashboard(self):
        """显示候选人仪表板"""
        user = st.session_state.candidate_user
        
        # 顶部用户信息
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            st.title(f"👋 欢迎，{user['username']}！")
        with col2:
            if st.button("🔄 刷新"):
                st.rerun()
        with col3:
            if st.button("🚪 退出登录"):
                st.session_state.candidate_logged_in = False
                st.session_state.candidate_user = None
                st.rerun()
        
        st.markdown("---")
        
        # 获取面试信息
        interviews = self.db.get_candidate_interviews(user['id'])
        
        # 统计信息
        total_interviews = len(interviews)
        upcoming_interviews = len([i for i in interviews if i['status'] == 'scheduled' 
                                  and datetime.fromisoformat(i['scheduled_time']) > datetime.now()])
        completed_interviews = len([i for i in interviews if i['status'] == 'completed'])
        
        # 显示统计卡片
        stat_col1, stat_col2, stat_col3 = st.columns(3)
        with stat_col1:
            st.metric("总面试数", total_interviews, "场")
        with stat_col2:
            st.metric("待面试", upcoming_interviews, "场")
        with stat_col3:
            st.metric("已完成", completed_interviews, "场")
        
        st.markdown("---")
        
        # 面试列表
        if interviews:
            st.subheader("📋 我的面试安排")
            
            for interview in interviews:
                self.display_interview_card(interview)
        else:
            st.info("📋 暂无面试安排")
            
            # 显示申请状态
            st.subheader("📄 我的申请状态")
            self.show_application_status()
    
    def display_interview_card(self, interview):
        """显示面试卡片"""
        scheduled_time = datetime.fromisoformat(interview['scheduled_time'])
        time_diff = scheduled_time - datetime.now()
        
        # 状态颜色
        status_colors = {
            'scheduled': '🟢',
            'completed': '🔵',
            'cancelled': '🔴'
        }
        
        status_emojis = {
            'scheduled': '🕒',
            'completed': '✅',
            'cancelled': '❌'
        }
        
        with st.expander(f"{status_emojis.get(interview['status'], '❓')} {interview['position_id']} - {scheduled_time.strftime('%Y-%m-%d %H:%M')}", 
                        expanded=interview['status'] == 'scheduled'):
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**📅 面试信息**")
                st.write(f"**时间**: {scheduled_time.strftime('%Y年%m月%d日 %H:%M')}")
                st.write(f"**时长**: {interview['duration']} 分钟")
                st.write(f"**类型**: {interview['interview_type']}")
                st.write(f"**状态**: {status_colors.get(interview['status'], '⚪')} {interview['status']}")
                
                # 倒计时显示
                if interview['status'] == 'scheduled':
                    if time_diff.days > 0:
                        st.info(f"⏰ 距离面试还有 {time_diff.days} 天 {time_diff.seconds//3600} 小时")
                    elif time_diff.seconds > 0:
                        hours = time_diff.seconds // 3600
                        minutes = (time_diff.seconds % 3600) // 60
                        st.warning(f"⏰ 距离面试还有 {hours} 小时 {minutes} 分钟")
                    else:
                        st.error("⏰ 面试时间已过")
            
            with col2:
                st.markdown("**👤 联系信息**")
                st.write(f"**HR**: {interview['hr_name']}")
                st.write(f"**邮箱**: {interview['hr_email']}")
                
                if interview['meeting_link']:
                    st.write(f"**会议链接**: [点击加入]({interview['meeting_link']})")
                if interview['location']:
                    st.write(f"**地点**: {interview['location']}")
            
            # 面试备注
            if interview['notes']:
                st.markdown("**📝 备注**")
                st.info(interview['notes'])
            
            # 操作按钮
            if interview['status'] == 'scheduled':
                st.markdown("---")
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("✅ 确认参加", key=f"confirm_{interview['id']}"):
                        st.success("已确认参加面试")
                with col2:
                    if st.button("❌ 申请改期", key=f"reschedule_{interview['id']}"):
                        st.warning("请联系HR申请改期")
                with col3:
                    if st.button("❓ 联系HR", key=f"contact_{interview['id']}"):
                        st.info(f"HR邮箱: {interview['hr_email']}")
    
    def show_application_status(self):
        """显示申请状态"""
        st.info("💡 您可以通过左侧菜单查看职位并提交申请")
        st.info("💡 AI初筛通过后，HR会为您安排面试")
        
        # 模拟申请状态显示
        with st.expander("🔍 查看申请示例", expanded=False):
            st.markdown("**申请状态说明**:")
            st.markdown("- 🟡 **审核中**: HR正在审核您的申请")
            st.markdown("- 🟢 **初筛通过**: AI初筛已通过，等待面试安排")
            st.markdown("- 🔴 **未通过**: 很抱歉，本次申请未通过")
            st.markdown("- 🟣 **已安排**: 面试已安排，请查看面试详情")
    
    def run(self):
        """运行候选人界面"""
        if not st.session_state.candidate_logged_in:
            self.show_login_register_page()
        else:
            self.show_candidate_dashboard()

# 创建全局实例
candidate_interface = CandidateInterviewInterface()

def show_candidate_interview_interface():
    """显示候选人面试界面的入口函数"""
    candidate_interface.run()

if __name__ == "__main__":
    # 测试运行
    show_candidate_interview_interface()