"""HR面试安排界面"""
import streamlit as st
import sys
import os
from datetime import datetime, timedelta
sys.path.append('/root/lanyun-tmp/ai-recruiting-agent')

from src.tools.interview_scheduler_db import get_scheduler_db
from src.tools.candidate_interview_interface import show_candidate_interview_interface

class HRInterviewScheduler:
    def __init__(self):
        self.db = get_scheduler_db()
        self.init_session_state()
    
    def init_session_state(self):
        """初始化会话状态"""
        if 'hr_interview_view' not in st.session_state:
            st.session_state.hr_interview_view = 'schedule'  # schedule, manage, calendar
    
    def show_hr_dashboard(self):
        """显示HR仪表板"""
        st.title("👔 HR面试管理中心")
        
        # 只显示面试安排功能
        self.show_schedule_interview()
    
    def show_schedule_interview(self):
        """显示面试安排界面"""
        st.subheader("📅 安排新面试")
        
        # 获取候选人列表（从现有申请中）
        candidates = self.get_eligible_candidates()
        
        if not candidates:
            st.info("📋 暂无可通过初筛的候选人")
            st.info("💡 请先在申请管理中筛选合适的候选人")
            return
        
        # 面试安排表单
        with st.form("interview_schedule_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**👤 候选人信息**")
                # 选择候选人
                candidate_options = [f"{c['name']} ({c['email']}) - {c['position']}" 
                                   for c in candidates]
                selected_candidate_idx = st.selectbox(
                    "选择候选人*",
                    range(len(candidate_options)),
                    format_func=lambda x: candidate_options[x]
                )
                selected_candidate = candidates[selected_candidate_idx]
                
                # 候选人详情
                with st.expander("查看候选人详情"):
                    st.write(f"**姓名**: {selected_candidate['name']}")
                    st.write(f"**邮箱**: {selected_candidate['email']}")
                    st.write(f"**申请职位**: {selected_candidate['position']}")
                    st.write(f"**匹配度**: {selected_candidate['match_score']}分")
                    st.write(f"**申请时间**: {selected_candidate['applied_at']}")
            
            with col2:
                st.markdown("**📅 面试安排**")
                # 时间选择
                available_slots = self.db.get_available_time_slots()
                selected_time_str = st.selectbox(
                    "选择面试时间*",
                    [slot.strftime("%Y-%m-%d %H:%M") for slot in available_slots],
                    help="只能选择未来的面试时间"
                )
                
                # 面试时长
                duration = st.slider("面试时长", 30, 180, 60, 15)
                
                # 面试类型
                interview_type = st.selectbox(
                    "面试类型",
                    ["技术面试", "HR面试", "综合面试", "高管面试"]
                )
            
            st.markdown("**📍 会议方式**")
            meeting_type = st.radio("会议方式", ["线上", "线下"])
            
            if meeting_type == "线上":
                meeting_link = st.text_input("视频会议链接", 
                                           placeholder="例如: https://meet.google.com/xxx-xxxx-xxx")
            else:
                location = st.text_input("面试地点", 
                                       placeholder="例如: 公司会议室A")
            
            # 备注
            notes = st.text_area("面试备注", 
                               placeholder="可添加面试注意事项、考察重点等",
                               height=100)
            
            # 提交按钮
            submitted = st.form_submit_button("🎯 安排面试", type="primary")
            
            if submitted:
                self.schedule_interview_action(selected_candidate, selected_time_str, duration,
                                             interview_type, meeting_type, meeting_link if meeting_type == "线上" else None,
                                             location if meeting_type == "线下" else None, notes)
        
        # 显示成功后的操作按钮（在表单外部）
        if st.session_state.get('interview_success', False):
            st.markdown("---")
            if st.button("➕ 安排下一个面试"):
                st.session_state.interview_success = False
                st.rerun()
            
            # 清除成功标志（延迟清除，让用户看到结果）
            import time
            time.sleep(2)
            if st.session_state.get('interview_success', False):
                st.session_state.interview_success = False
    
    def get_eligible_candidates(self):
        """获取可通过初筛的候选人"""
        candidates = []
        
        # 首先检查是否有从申请管理传递过来的候选人
        if 'current_interview_candidate' in st.session_state:
            try:
                candidate = st.session_state.current_interview_candidate
                # 添加调试信息
                print(f"DEBUG: Found candidate in session state: {candidate}")
                
                # 安全访问候选人信息
                candidates.append({
                    'id': len(candidates) + 1,
                    'name': candidate.get('name', '未知候选人'),
                    'email': candidate.get('email', '未提供邮箱'),
                    'position': candidate.get('position', '未知职位'),
                    'match_score': 85,  # 默认分数
                    'applied_at': '刚刚',
                    'application_id': candidate.get('application_id', 'unknown')
                })
                # 清除已使用的候选人信息
                del st.session_state.current_interview_candidate
            except Exception as e:
                print(f"DEBUG: Error processing candidate from session: {e}")
                # 如果出错，继续执行默认候选人逻辑
        

        # 如果没有从会话状态获取到候选人，则从申请数据中获取
        if not candidates:
            candidates = self.get_candidates_from_applications()
        
        return candidates
    
    def schedule_interview_action(self, candidate, time_str, duration, interview_type,
                                meeting_type, meeting_link, location, notes):
        """执行面试安排操作"""
        try:
            # 解析时间
            scheduled_time = datetime.strptime(time_str, "%Y-%m-%d %H:%M")
            
            # 获取当前HR用户ID（这里简化处理）
            hr_id = 1  # 实际应用中应该从会话中获取
            
            # 为候选人创建临时用户记录（如果不存在）
            candidate_user_id = self.ensure_candidate_user(candidate)
            
            # 安排面试
            interview_id = self.db.schedule_interview(
                candidate_id=candidate_user_id,
                hr_id=hr_id,
                position_id=candidate['application_id'],
                scheduled_time=scheduled_time,
                duration=duration,
                interview_type=interview_type,
                meeting_link=meeting_link,
                location=location,
                notes=notes
            )
            
            if interview_id:
                st.success(f"✅ 面试安排成功！")
                st.info(f"📧 已向 {candidate['name']} 发送面试邀请邮件")
                
                # 显示面试详情
                with st.expander("📋 面试详情", expanded=True):
                    st.write(f"**候选人**: {candidate['name']}")
                    st.write(f"**时间**: {scheduled_time.strftime('%Y年%m月%d日 %H:%M')}")
                    st.write(f"**时长**: {duration} 分钟")
                    st.write(f"**类型**: {interview_type}")
                    st.write(f"**方式**: {meeting_type}")
                    if meeting_link:
                        st.write(f"**会议链接**: {meeting_link}")
                    if location:
                        st.write(f"**地点**: {location}")
                    if notes:
                        st.write(f"**备注**: {notes}")
                
                # 设置成功标志
                st.session_state.interview_success = True
                st.session_state.last_candidate = candidate['name']
            else:
                st.error("❌ 面试安排失败，请重试")
                
        except Exception as e:
            st.error(f"❌ 安排面试时出错: {str(e)}")
    
    def ensure_candidate_user(self, candidate):
        """确保候选人在用户表中存在，如果不存在则创建"""
        try:
            # 检查用户是否已存在
            existing_user = self.db.get_user_by_email(candidate['email'])
            if existing_user:
                return existing_user['id']
            
            # 创建新用户
            username = f"candidate_{candidate['email'].split('@')[0]}"
            success = self.db.create_user(
                username=username,
                email=candidate['email'],
                password="temp123",  # 临时密码
                role="candidate"
            )
            
            if success:
                new_user = self.db.get_user_by_email(candidate['email'])
                return new_user['id']
            else:
                # 如果创建失败，返回一个临时ID
                return 99999
                
        except Exception:
            # 出错时返回临时ID
            return 99999
    
    def get_candidates_from_applications(self):
        """从申请数据中获取候选人"""
        try:
            # 导入申请管理模块
            from src.hr_tools.application_manager import get_all_applications
            applications = get_all_applications()
            
            candidates = []
            for i, app in enumerate(applications):
                # 只选择有AI分析且通过初筛的候选人
                screening_result = self.get_screening_result(app)
                if screening_result in ['schedule_interview', 'consider_alternative']:
                    candidates.append({
                        'id': 1000 + i,  # 使用较大的ID避免冲突
                        'name': app.get('applicant_name', '未知申请人'),
                        'email': app.get('email', '未提供邮箱'),
                        'position': app.get('position_title', '未知职位'),
                        'match_score': self.get_match_score(app),
                        'applied_at': app.get('applied_at', '未知时间'),
                        'application_id': app.get('file_path', 'unknown')
                    })
            
            return candidates
        except Exception as e:
            print(f"DEBUG: Error getting candidates from applications: {e}")
            return []
    
    def get_screening_result(self, app):
        """获取申请的筛选结果"""
        # 首先尝试新的ai_analysis格式
        ai_analysis = app.get('ai_analysis', {})
        if ai_analysis and ai_analysis.get('status'):
            return ai_analysis.get('screening_result', 'unknown')
        
        # 兼容旧的workflow_result格式
        workflow_result = app.get('workflow_result', {})
        final_state = workflow_result.get('final_state', {})
        return final_state.get('screening_result', 'unknown')
    
    def get_match_score(self, app):
        """获取匹配度分数"""
        # 首先尝试新的ai_analysis格式
        ai_analysis = app.get('ai_analysis', {})
        if ai_analysis and ai_analysis.get('status'):
            return ai_analysis.get('match_score', 0)
        
        # 兼容旧的workflow_result格式
        workflow_result = app.get('workflow_result', {})
        final_state = workflow_result.get('final_state', {})
        return final_state.get('match_score', 0)
    
        """显示日历视图"""
        st.subheader("📆 面试日历")
        st.info("日历视图功能待实现")
        # 可以集成第三方日历组件如plotly或者使用streamlit-calendar

# 创建全局实例
hr_scheduler = HRInterviewScheduler()

def show_hr_interview_scheduler():
    """显示HR面试安排界面的入口函数"""
    hr_scheduler.show_hr_dashboard()

if __name__ == "__main__":
    # 测试运行
    show_hr_interview_scheduler()