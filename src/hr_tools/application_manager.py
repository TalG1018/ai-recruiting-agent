"""
申请管理模块 - 增强版（显示AI处理结果）
Enhanced Application Management Module with AI Processing Results
"""
import streamlit as st
import json
import os
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd

def get_all_applications() -> List[Dict[str, Any]]:
    """获取所有申请数据"""
    applications = []
    applications_dir = './data/applications'
    
    if not os.path.exists(applications_dir):
        return applications
    
    # 遍历所有申请文件
    for filename in os.listdir(applications_dir):
        if filename.endswith('.json') and filename.startswith('application_'):
            filepath = os.path.join(applications_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    app_data = json.load(f)
                    # 添加文件信息
                    app_data['filename'] = filename
                    app_data['file_path'] = filepath
                    
                    # 确保必要字段存在
                    if 'position_id' not in app_data:
                        app_data['position_id'] = 'unknown_position'
                    if 'position_title' not in app_data:
                        app_data['position_title'] = '未知职位'
                    if 'applicant_name' not in app_data:
                        app_data['applicant_name'] = '未知申请人'
                    if 'applied_at' not in app_data:
                        app_data['applied_at'] = datetime.now().isoformat()
                        
                    applications.append(app_data)
            except Exception as e:
                st.warning(f"读取申请文件失败 {filename}: {str(e)}")
    
    # 按申请时间排序（最新的在前）
    applications.sort(key=lambda x: x.get('applied_at', ''), reverse=True)
    return applications

def get_application_stats() -> Dict[str, int]:
    """获取申请统计数据"""
    applications = get_all_applications()
    
    # 安全地获取统计数据
    try:
        position_ids = []
        applicant_emails = []
        screening_results = []
        
        for app in applications:
            pos_id = app.get('position_id', 'unknown')
            email = app.get('email', 'unknown')
            
            if pos_id and pos_id != 'unknown':
                position_ids.append(pos_id)
            if email and email != 'unknown':
                applicant_emails.append(email)
            
            # 获取AI筛选结果
            workflow_result = app.get('workflow_result', {})
            final_state = workflow_result.get('final_state', {})
            screening_result = final_state.get('screening_result', 'unknown')
            screening_results.append(screening_result)
        
        stats = {
            'total_applications': len(applications),
            'today_applications': 0,
            'this_week_applications': 0,
            'unique_positions': len(set(position_ids)),
            'unique_applicants': len(set(applicant_emails)),
            'passed_screening': len([r for r in screening_results if r in ['schedule_interview', 'consider_alternative']]),
            'failed_screening': len([r for r in screening_results if r in ['reject_low_match', 'reject_incomplete']]),
            'pending_review': len([r for r in screening_results if r in ['manual_review', 'unknown']])
        }
        
        # 计算今日和本周申请数
        today = datetime.now().date()
        this_week = today.isocalendar()[1]
        
        for app in applications:
            try:
                app_date_str = app.get('applied_at', '')
                if app_date_str:
                    app_date = datetime.fromisoformat(app_date_str).date()
                    if app_date == today:
                        stats['today_applications'] += 1
                    
                    if app_date.isocalendar()[1] == this_week and app_date.year == today.year:
                        stats['this_week_applications'] += 1
            except (ValueError, TypeError):
                # 如果日期解析失败，跳过该申请
                continue
                
        return stats
    except Exception as e:
        st.error(f"统计申请数据时出错: {str(e)}")
        # 返回默认统计
        return {
            'total_applications': len(applications),
            'today_applications': 0,
            'this_week_applications': 0,
            'unique_positions': 0,
            'unique_applicants': 0,
            'passed_screening': 0,
            'failed_screening': 0,
            'pending_review': len(applications)
        }

def show_application_dashboard():
    """显示申请管理仪表板"""
    # 确保必要的会话状态已初始化
    if 'current_interview_candidate' not in st.session_state:
        st.session_state.current_interview_candidate = None
    if 'hr_interview_view' not in st.session_state:
        st.session_state.hr_interview_view = None
        
    st.subheader("📬 申请管理")
    
    # 获取统计数据
    try:
        stats = get_application_stats()
        
        # 显示统计卡片
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总申请数", stats['total_applications'])
        
        with col2:
            st.metric("今日申请", stats['today_applications'])
        
        with col3:
            st.metric("本周申请", stats['this_week_applications'])
        
        with col4:
            st.metric("职位数量", stats['unique_positions'])
        
        # 显示AI筛选结果统计
        st.markdown("### 🤖 AI筛选结果统计")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("🟢 通过初筛", stats['passed_screening'], "推荐面试")
        
        with col2:
            st.metric("🔴 未通过", stats['failed_screening'], "暂不考虑")
        
        with col3:
            st.metric("🟡 待复核", stats['pending_review'], "人工审核")
        
        # 显示申请列表
        show_application_list()
        
    except Exception as e:
        st.error(f"显示申请管理面板时出错: {str(e)}")
        st.info("请检查申请数据文件格式是否正确")

def show_application_list():
    """显示申请列表"""
    applications = get_all_applications()
    
    if not applications:
        st.info("📭 暂无申请数据")
        st.info("候选人提交的申请将显示在这里")
        return
    
    # 筛选选项
    st.markdown("### 🎯 申请筛选")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # 按职位筛选
        position_ids = list(set(app.get('position_id', 'unknown') for app in applications))
        selected_position = st.selectbox(
            "选择职位", 
            ['全部职位'] + [pos for pos in position_ids if pos != 'unknown'],
            key="position_filter"
        )
    
    with col2:
        # 按AI筛选结果筛选
        screening_options = ['全部状态', '🟢 通过初筛', '🔴 未通过', '🟡 待复核', '❓ 无结果']
        selected_screening = st.selectbox(
            "AI筛选结果", 
            screening_options,
            key="screening_filter"
        )
    
    with col3:
        # 按日期筛选
        date_options = ['全部时间', '今天', '最近7天', '最近30天']
        selected_date = st.selectbox(
            "时间范围", 
            date_options,
            key="date_filter"
        )
    
    # 应用筛选
    filtered_apps = applications.copy()
    
    if selected_position != '全部职位' and selected_position:
        filtered_apps = [app for app in filtered_apps if app.get('position_id') == selected_position]
    
    if selected_screening != '全部状态':
        screening_map = {
            '🟢 通过初筛': ['schedule_interview', 'consider_alternative'],
            '🔴 未通过': ['reject_low_match', 'reject_incomplete'],
            '🟡 待复核': ['manual_review'],
            '❓ 无结果': ['unknown']
        }
        target_results = screening_map.get(selected_screening, [])
        filtered_apps = [app for app in filtered_apps 
                        if get_screening_result(app) in target_results]
    
    if selected_date != '全部时间':
        filtered_apps = filter_by_date(filtered_apps, selected_date)
    
    # 显示筛选结果
    st.markdown(f"### 📋 申请列表 ({len(filtered_apps)} 条)")
    
    if not filtered_apps:
        st.info("没有符合条件的申请")
        return
    
    # 显示申请表格
    for i, app in enumerate(filtered_apps):
        # 安全获取字段值
        applicant_name = app.get('applicant_name', '未知申请人')
        position_title = app.get('position_title', '未知职位')
        screening_status = get_screening_display(get_screening_result(app))
        
        with st.expander(f"{screening_status} {applicant_name} - {position_title}", expanded=False):
            # 显示基本信息
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("**👤 申请人信息**")
                st.write(f"**姓名**: {app.get('applicant_name', '未提供')}")
                st.write(f"**邮箱**: {app.get('email', '未提供')}")
                st.write(f"**电话**: {app.get('phone', '未提供')}")
                
            with col2:
                st.markdown("**💼 职位信息**")
                st.write(f"**职位**: {app.get('position_title', '未知')}")
                st.write(f"**职位ID**: {app.get('position_id', '未知')}")
                
            with col3:
                st.markdown("**🤖 AI分析结果**")
                
                # 使用安全的辅助函数处理AI分析数据
                ai_data = extract_ai_analysis_data(app)
                
                st.write(f"**匹配度**: {ai_data['match_score']:.1f}分")
                st.write(f"**筛选结果**: {get_screening_display(ai_data['screening_result'])}")
                
                if ai_data['processed_at']:
                    try:
                        formatted_time = datetime.fromisoformat(ai_data['processed_at']).strftime("%Y-%m-%d %H:%M:%S")
                        st.write(f"**处理时间**: {formatted_time}")
                    except:
                        st.write(f"**处理时间**: {ai_data['processed_at']}")

            # 显示详细分析
            ai_data = extract_ai_analysis_data(app)
            if ai_data['has_data']:
                with st.expander("🔍 详细AI分析报告", expanded=False):
                    st.markdown("**AI分析意见:**")
                    st.info(ai_data['feedback_message'])
                    
                    # 显示技术细节
                    st.markdown("**技术细节:**")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**分析方法**: {ai_data['method']}")
                        st.write(f"**处理完成**: {ai_data['completed']}")
                    with col2:
                        if ai_data['processing_time']:
                            st.write(f"**处理时间**: {ai_data['processing_time']}")
            
            # 显示申请状态和面试问答
            interview_questions = app.get('ai_analysis', {}).get('interview_questions', [])
            interview_answers = app.get('ai_analysis', {}).get('interview_answers', [])
            answers_submitted = app.get('answers_submitted', False)
            
            # 显示申请完成状态
            if answers_submitted:
                st.success("✅ 申请已完整提交")
            else:
                st.warning("⚠️ 申请待完善（面试问题未提交）")
            
            if interview_questions:
                with st.expander("💬 面试问题与答案", expanded=not answers_submitted):  # 未提交时默认展开
                    if answers_submitted:
                        st.markdown("**📋 候选人完整面试回答:**")
                    else:
                        st.markdown("**📝 候选人面试回答（待提交）:**")
                    
                    answered_count = 0
                    for i, question in enumerate(interview_questions, 1):
                        st.markdown(f"**{i}. {question}**")
                        
                        # 查找对应的答案
                        answer_text = "尚未回答"
                        answer_found = False
                        has_content = False
                        
                        for answer_obj in interview_answers:
                            if answer_obj.get('question_index') == i:
                                answer_text = answer_obj.get('answer', '无回答内容')
                                answer_found = True
                                # 检查是否有实际内容
                                if answer_text.strip():
                                    has_content = True
                                    answered_count += 1
                                break
                        
                        if answer_found and has_content:
                            # 显示实际答案内容，包括"不知道"
                            if answer_text.lower().strip() == '不知道':
                                st.warning(f"⚠️ 候选人回答: {answer_text}")
                            else:
                                st.success(answer_text)
                        elif answer_found and not has_content:
                            st.warning("⚠️ 回答内容为空" if not answers_submitted else "❌ 空回答")
                        else:
                            st.warning("⚠️ 尚未回答" if not answers_submitted else "❌ 未回答")
                        
                        st.markdown("---")
                    
                    # 显示回答统计
                    if answers_submitted:
                        st.info(f"📊 回答完成度: {answered_count}/{len(interview_questions)} 个问题已回答")
                    else:
                        st.warning(f"📊 当前进度: {answered_count}/{len(interview_questions)} 个问题已回答")
            
            # 个人简介
            resume_content = app.get('resume', '')
            if resume_content:
                with st.expander("📄 个人简介", expanded=False):
                    # 生成唯一key，包含申请ID避免冲突
                    app_id = app.get('position_id', 'unknown')[:8]
                    st.text_area("个人简介内容", value=resume_content, height=150, disabled=True, key=f"resume_{i}_{app_id}")
            
            # 申请说明
            cover_letter = app.get('cover_letter', '')
            if cover_letter:
                with st.expander("💬 申请说明", expanded=False):
                    # 生成唯一key
                    app_id = app.get('position_id', 'unknown')[:8]
                    st.text_area("申请说明内容", value=cover_letter, height=100, disabled=True, key=f"cover_{i}_{app_id}")
            
            # 简历文件
            resume_files = get_resume_files(app.get('position_id', ''), app.get('filename', ''))
            if resume_files:
                st.markdown("**📎 附件简历**")
                for resume_file in resume_files:
                    file_path = os.path.join('./data/applications', resume_file)
                    if os.path.exists(file_path):
                        with open(file_path, "rb") as file:
                            # 生成唯一key
                            app_id = app.get('position_id', 'unknown')[:8]
                            st.download_button(
                                label=f"📥 下载简历: {resume_file}",
                                data=file,
                                file_name=resume_file,
                                mime="application/octet-stream",
                                key=f"download_{i}_{app_id}_{resume_file}"
                            )
            
            # 操作按钮
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("✅ 标记为已读", key=f"mark_read_{i}"):
                    st.success("已标记为已读")
            
            with col2:
                if st.button("📞 安排面试", key=f"schedule_interview_{i}"):
                    # 保存当前申请信息到会话状态
                    st.session_state.current_interview_candidate = {
                        'name': applicant_name,
                        'email': app.get('email', '未提供邮箱'),
                        'position': position_title,
                        'application_id': app.get('file_path', '未知申请ID')
                    }
                    # 切换到面试安排界面
                    st.session_state.hr_interview_view = 'schedule'
                    st.success(f"已选择候选人 {applicant_name} 进行面试安排")
                    st.info("请前往'🎯 面试安排'菜单完成具体安排")
            
            with col3:
                if st.button("🗑️ 删除申请", key=f"delete_app_{i}"):
                    if delete_application(app.get('file_path', '')):
                        st.success("申请已删除")
                        st.rerun()

def get_screening_result(app: Dict[str, Any]) -> str:
    """获取申请的筛选结果（兼容新旧格式）"""
    # 首先尝试新的ai_analysis格式
    ai_analysis = app.get('ai_analysis', {})
    if ai_analysis and ai_analysis.get('status'):
        return ai_analysis.get('screening_result', 'unknown')
    
    # 兼容旧的workflow_result格式
    workflow_result = app.get('workflow_result', {})
    final_state = workflow_result.get('final_state', {})
    return final_state.get('screening_result', 'unknown')

def get_screening_display(screening_result: str) -> str:
    """获取筛选结果的显示文本"""
    display_map = {
        'schedule_interview': '🟢 通过初筛',
        'consider_alternative': '🟢 通过初筛',
        'reject_low_match': '🔴 未通过',
        'reject_incomplete': '🔴 未通过',
        'manual_review': '🟡 待复核',
        'unknown': '❓ 无结果'
    }
    return display_map.get(screening_result, '❓ 未知状态')

def filter_by_date(applications: List[Dict], date_filter: str) -> List[Dict]:
    """根据日期筛选申请"""
    if date_filter == '今天':
        target_date = datetime.now().date()
        return [app for app in applications if is_same_date(app.get('applied_at', ''), target_date)]
    
    elif date_filter == '最近7天':
        target_date = datetime.now().date()
        week_ago = target_date.replace(day=max(target_date.day - 7, 1))
        return [app for app in applications if is_date_in_range(app.get('applied_at', ''), week_ago, target_date)]
    
    elif date_filter == '最近30天':
        target_date = datetime.now().date()
        month_ago = target_date.replace(day=max(target_date.day - 30, 1))
        return [app for app in applications if is_date_in_range(app.get('applied_at', ''), month_ago, target_date)]
    
    return applications

def is_same_date(date_str: str, target_date) -> bool:
    """判断是否为同一天"""
    try:
        if not date_str:
            return False
        app_date = datetime.fromisoformat(date_str).date()
        return app_date == target_date
    except:
        return False

def is_date_in_range(date_str: str, start_date, end_date) -> bool:
    """判断日期是否在范围内"""
    try:
        if not date_str:
            return False
        app_date = datetime.fromisoformat(date_str).date()
        return start_date <= app_date <= end_date
    except:
        return False

def get_resume_files(position_id: str, app_filename: str) -> List[str]:
    """获取关联的简历文件"""
    applications_dir = './data/applications'
    if not os.path.exists(applications_dir):
        return []
    
    resume_files = []
    if not app_filename:
        return resume_files
        
    try:
        app_timestamp = app_filename.split('_')[-1].replace('.json', '')
        
        for filename in os.listdir(applications_dir):
            if filename.startswith(f'resume_{position_id}_') and app_timestamp in filename:
                resume_files.append(filename)
    except:
        pass
    
    return resume_files

def delete_application(file_path: str) -> bool:
    """删除申请文件"""
    try:
        if not file_path or not os.path.exists(file_path):
            return False
            
        # 删除申请JSON文件
        os.remove(file_path)
        
        # 删除关联的简历文件
        applications_dir = os.path.dirname(file_path)
        app_filename = os.path.basename(file_path)
        
        try:
            position_id = app_filename.split('_')[1]
            app_timestamp = app_filename.split('_')[-1].replace('.json', '')
            
            for filename in os.listdir(applications_dir):
                if filename.startswith(f'resume_{position_id}_') and app_timestamp in filename:
                    resume_path = os.path.join(applications_dir, filename)
                    if os.path.exists(resume_path):
                        os.remove(resume_path)
        except:
            pass
            
        return True
    except Exception as e:
        st.error(f"删除申请失败: {str(e)}")
        return False

def extract_ai_analysis_data(app: Dict[str, Any]) -> Dict[str, Any]:
    """安全提取AI分析数据，避免变量作用域问题"""
    result = {
        'has_data': False,
        'match_score': 0,
        'screening_result': 'unknown',
        'feedback_message': '无分析结果',
        'method': '未知',
        'completed': '否',
        'processed_at': '',
        'processing_time': ''
    }
    
    try:
        # 首先尝试新的ai_analysis格式
        ai_analysis = app.get('ai_analysis', {})
        if ai_analysis and ai_analysis.get('status'):
            result.update({
                'has_data': True,
                'match_score': ai_analysis.get('match_score', 0),
                'screening_result': ai_analysis.get('screening_result', 'unknown'),
                'feedback_message': ai_analysis.get('feedback_message', '无分析结果'),
                'method': ai_analysis.get('method', '未知'),
                'completed': '是',
                'processed_at': '',  # ai_analysis格式通常没有此字段
                'processing_time': ai_analysis.get('processing_time', '')
            })
            return result
        
        # 兼容旧的workflow_result格式
        workflow_result = app.get('workflow_result', {})
        if workflow_result:
            final_state = workflow_result.get('final_state', {})
            result.update({
                'has_data': True,
                'match_score': final_state.get('match_score', 0),
                'screening_result': final_state.get('screening_result', 'unknown'),
                'feedback_message': final_state.get('feedback_message', '无分析结果'),
                'method': '传统工作流',
                'completed': '是' if workflow_result.get('workflow_completed', False) else '否',
                'processed_at': final_state.get('processing_time', ''),
                'processing_time': workflow_result.get('processing_time', '')
            })
            return result
            
    except Exception as e:
        # 发生任何错误都返回默认值
        print(f"提取AI分析数据时出错: {e}")
        
    return result

# 导出函数
__all__ = [
    'show_application_dashboard',
    'get_all_applications',
    'get_application_stats',
    'extract_ai_analysis_data'
]