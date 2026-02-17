"""简化职位创建模块"""
import streamlit as st
from datetime import datetime
from typing import Dict, Any
import json

def show_simple_position_creator():
    """显示简化职位创建界面"""
    st.header("📝 简化职位发布")
    
    # 检查是否正在编辑
    if 'simple_editing_position_id' in st.session_state and st.session_state.simple_editing_position_id:
        show_simple_edit_form()
        return
    
    # 简化的职位创建表单
    with st.form("simple_position_form"):
        st.subheader("🚀 发布新职位")
        
        # 职位名称
        title = st.text_input("💼 职位名称 *", 
                             placeholder="例如：Python开发工程师")
        
        # 工作要求
        st.subheader("📋 工作要求")
        requirements = st.text_area(
            "请输入工作要求 (每行一项)",
            height=200,
            placeholder="""熟练掌握Python编程
有3年以上开发经验
熟悉Django/Flask框架
具备良好的沟通能力"""
        )
        
        # 福利待遇
        st.subheader("🎁 福利待遇")
        benefits = st.text_area(
            "请输入福利待遇 (每行一项)",
            height=150,
            placeholder="""月薪15K-25K
五险一金
带薪年假
弹性工作制
定期团建活动"""
        )
        
        # 提交按钮
        submitted = st.form_submit_button("📤 发布职位", type="primary")
        
        if submitted:
            if not title.strip():
                st.error("❌ 请填写职位名称")
                return
            
            if not requirements.strip():
                st.error("❌ 请填写工作要求")
                return
                
            # 创建职位数据
            position_data = {
                'title': title.strip(),
                'requirements': [req.strip() for req in requirements.strip().split('\n') if req.strip()],
                'benefits': [ben.strip() for ben in benefits.strip().split('\n') if ben.strip()],
                'created_by': st.session_state.current_user,
                'created_at': datetime.now().isoformat(),
                'status': 'published'
            }
            
            # 保存到Redis
            success = save_simple_position_to_redis(position_data)
            
            if success:
                st.success("🎉 职位发布成功！")
                st.info("候选人页面已实时更新")
                # 清空表单
                st.session_state.simple_position_title = ""
                st.session_state.simple_position_requirements = ""
                st.session_state.simple_position_benefits = ""
                st.rerun()
            else:
                st.error("❌ 职位发布失败，请重试")

def save_simple_position_to_redis(position_data: Dict[str, Any]) -> bool:
    """保存简化职位到Redis"""
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        import uuid
        
        store = JobPositionRedisStore()
        position_id = str(uuid.uuid4())
        
        # 构建完整的职位数据
        full_position_data = {
            'id': position_id,
            'title': position_data['title'],
            'department': '',  # 简化版本不使用
            'location': '',    # 简化版本不使用
            'employment_type': '全职',
            'experience_required': '',
            'education_required': '',
            'salary_range': '',
            'jd_content': '',
            'requirements': position_data['requirements'],
            'benefits': position_data['benefits'],
            'skills_required': position_data['requirements'],  # 使用要求作为技能
            'created_by': position_data['created_by'],
            'status': position_data['status'],
            'created_at': position_data['created_at'],
            'updated_at': position_data['created_at'],
            'published_at': position_data['created_at']
        }
        
        # 直接存储到Redis
        position_key = f"job_positions:{position_id}"
        if store.redis.hmset(position_key, full_position_data):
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

def show_simple_edit_form():
    """显示简化编辑表单"""
    position_id = st.session_state.simple_editing_position_id
    
    # 从Redis获取职位数据
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        store = JobPositionRedisStore()
        position = store.get_position_by_id(position_id)
        
        if not position:
            st.error("未找到该职位")
            st.session_state.simple_editing_position_id = None
            st.rerun()
            return
            
    except Exception as e:
        st.error(f"获取职位数据失败: {str(e)}")
        return
    
    st.header(f"✏️ 编辑职位: {position.title}")
    
    # 使用唯一的表单key，包含时间戳确保唯一性
    import time
    timestamp = int(time.time() * 1000)
    form_key = f"simple_edit_form_{position_id}_{timestamp}"
    with st.form(form_key):
        # 职位名称
        title = st.text_input("💼 职位名称 *", 
                             value=getattr(position, 'title', ''))
        
        # 工作要求
        st.subheader("📋 工作要求")
        current_requirements = getattr(position, 'requirements', [])
        if isinstance(current_requirements, list):
            requirements_text = '\n'.join(current_requirements)
        else:
            requirements_text = str(current_requirements)
            
        requirements = st.text_area(
            "请输入工作要求 (每行一项)",
            value=requirements_text,
            height=200
        )
        
        # 福利待遇
        st.subheader("🎁 福利待遇")
        current_benefits = getattr(position, 'benefits', [])
        if isinstance(current_benefits, list):
            benefits_text = '\n'.join(current_benefits)
        else:
            benefits_text = str(current_benefits)
            
        benefits = st.text_area(
            "请输入福利待遇 (每行一项)",
            value=benefits_text,
            height=150
        )
        
        # 操作按钮
        col1, col2 = st.columns(2)
        with col1:
            save_btn = st.form_submit_button("💾 保存修改", type="primary")
        with col2:
            cancel_btn = st.form_submit_button("❌ 取消")
        
        if cancel_btn:
            st.session_state.simple_editing_position_id = None
            st.rerun()
            
        if save_btn:
            if not title.strip():
                st.error("❌ 请填写职位名称")
                return
                
            # 更新职位数据
            updated_data = {
                'title': title.strip(),
                'requirements': [req.strip() for req in requirements.strip().split('\n') if req.strip()],
                'benefits': [ben.strip() for ben in benefits.strip().split('\n') if ben.strip()],
                'updated_at': datetime.now().isoformat()
            }
            
            # 保存到Redis
            if update_simple_position_in_redis(position_id, updated_data):
                st.success("✅ 职位更新成功！")
                st.session_state.simple_editing_position_id = None
                st.rerun()
            else:
                st.error("❌ 更新失败，请重试")

def update_simple_position_in_redis(position_id: str, updated_data: Dict[str, Any]) -> bool:
    """更新Redis中的简化职位数据"""
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        
        store = JobPositionRedisStore()
        position_key = f"job_positions:{position_id}"
        
        # 更新字段
        update_fields = {}
        if 'title' in updated_data:
            update_fields['title'] = updated_data['title']
        if 'requirements' in updated_data:
            update_fields['requirements'] = json.dumps(updated_data['requirements'], ensure_ascii=False)
        if 'benefits' in updated_data:
            update_fields['benefits'] = json.dumps(updated_data['benefits'], ensure_ascii=False)
        if 'updated_at' in updated_data:
            update_fields['updated_at'] = updated_data['updated_at']
        
        if store.redis.hmset(position_key, update_fields):
            st.write(f"📊 职位 {position_id} 已更新")
            return True
        else:
            return False
            
    except Exception as e:
        st.error(f"更新Redis失败: {str(e)}")
        return False

def show_simple_position_list():
    """显示简化职位列表"""
    st.header("📋 已发布职位")
    
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        store = JobPositionRedisStore()
        positions = store.get_published_positions()
        
        if not positions:
            st.info("📭 暂无发布职位")
            return
            
        st.subheader(f"🎯 当前共有 {len(positions)} 个开放职位")
        
        # 显示职位列表
        for position in positions:
            with st.container():
                st.markdown(f"""
                <div style="
                    border: 2px solid #4CAF50;
                    border-radius: 10px;
                    padding: 20px;
                    margin: 15px 0;
                    background-color: #f8f9fa;
                ">
                <h3 style="margin-top: 0; color: #4CAF50">💼 {getattr(position, 'title', '未命名职位')}</h3>
                <p><strong>创建时间:</strong> {getattr(position, 'created_at', datetime.now()).strftime('%Y-%m-%d %H:%M')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # 显示要求和福利摘要
                requirements = getattr(position, 'requirements', [])
                benefits = getattr(position, 'benefits', [])
                
                if requirements:
                    with st.expander("📋 工作要求"):
                        for req in requirements[:3]:  # 只显示前3项
                            st.markdown(f"• {req}")
                        if len(requirements) > 3:
                            st.markdown(f"... 还有 {len(requirements) - 3} 项要求")
                
                if benefits:
                    with st.expander("🎁 福利待遇"):
                        for ben in benefits[:3]:  # 只显示前3项
                            st.markdown(f"• {ben}")
                        if len(benefits) > 3:
                            st.markdown(f"... 还有 {len(benefits) - 3} 项福利")
                
                # 操作按钮
                col1, col2 = st.columns(2)
                with col1:
                    # 使用唯一的key避免冲突
                    edit_key = f"simple_edit_{position.id}_{hash(str(position)) % 10000}"
                    if st.button("✏️ 编辑", key=edit_key):
                        st.session_state.simple_editing_position_id = position.id
                        st.rerun()
                
                with col2:
                    # 使用唯一的key避免冲突
                    delete_key = f"simple_delete_{position.id}_{hash(str(position)) % 10000}"
                    if st.button("🗑️ 删除", key=delete_key):
                        if delete_simple_position_from_redis(position.id):
                            st.success("职位已删除")
                            st.rerun()
                
                st.markdown("---")
                
    except Exception as e:
        st.error(f"获取职位列表失败: {str(e)}")

def delete_simple_position_from_redis(position_id: str) -> bool:
    """从Redis删除简化职位"""
    try:
        from src.memory.job_position_redis import JobPositionRedisStore
        
        store = JobPositionRedisStore()
        position_key = f"job_positions:{position_id}"
        
        # 删除职位数据
        store.redis.delete(position_key)
        # 从索引中移除
        store.redis.srem("job_positions:index", position_id)
        store.redis.srem("job_positions:published", position_id)
        
        st.write(f"📊 职位 {position_id} 已删除")
        return True
        
    except Exception as e:
        st.error(f"删除失败: {str(e)}")
        return False

# 为兼容性添加函数别名
manage_job_positions = show_simple_position_list
show_edit_form = show_simple_edit_form
publish_position_db = lambda x: True  # 简化版本中职位创建时已发布
delete_position_db = delete_simple_position_from_redis