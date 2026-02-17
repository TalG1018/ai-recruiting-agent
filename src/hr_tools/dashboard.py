"""
仪表板和统计模块
显示招聘统计数据和系统状态信息
"""
import streamlit as st
from datetime import datetime
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

def show_dashboard_header():
    """显示仪表板头部"""
    st.markdown('<div class="dashboard-header">', unsafe_allow_html=True)
    st.markdown(f"<h1>🎯 HR招聘管理后台</h1>", unsafe_allow_html=True)
    st.markdown(f"<p>欢迎，{st.session_state.current_user} | {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

def show_statistics_sidebar():
    """显示统计信息侧边栏"""
    st.sidebar.subheader("📊 招聘统计")
    
    # 获取职位统计
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        store = JobPositionRedisStore()
        all_positions = store.get_all_positions()
        published_positions = [p for p in all_positions if p.status == 'published']
        draft_positions = [p for p in all_positions if p.status == 'draft']
        
        st.sidebar.metric("总职位数", len(all_positions))
        st.sidebar.metric("已发布职位", len(published_positions))
        st.sidebar.metric("草稿职位", len(draft_positions))
        
        # 显示最近职位
        if published_positions:
            st.sidebar.subheader("📈 最近发布")
            for pos in published_positions[-3:]:
                st.sidebar.markdown(f"• {pos.title}")
                
    except Exception as e:
        st.sidebar.metric("总职位数", "0")
        st.sidebar.metric("已发布职位", "0")
        st.sidebar.metric("草稿职位", "0")
        logger.error(f"统计信息获取失败: {str(e)}")

def show_debug_info():
    """显示调试信息（仅在开发环境）"""
    if st.checkbox("🔍 显示调试信息"):
        st.subheader("🔧 系统调试信息")
        
        # 会话状态
        st.markdown("**会话状态:**")
        for key, value in st.session_state.items():
            st.markdown(f"- {key}: {type(value).__name__}")
        
        # 系统信息
        st.markdown("**系统信息:**")
        st.markdown(f"- 当前时间: {datetime.now()}")
        st.markdown(f"- Python版本: {__import__('sys').version}")
        
        # 数据库连接状态
        try:
            from src.memory.job_position_redis import JobPositionRedisStore
            store = JobPositionRedisStore()
            st.markdown("✅ Redis连接正常")
        except Exception as e:
            st.markdown(f"❌ Redis连接异常: {str(e)}")