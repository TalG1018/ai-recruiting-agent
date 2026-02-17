"""终极稳定版候选人应用 - 确保零白屏 + AI功能"""
import streamlit as st
import json
import os
from datetime import datetime
from typing import List, Dict, Any
import time
import logging

# 导入集成认证模块
try:
    from src.tools.integrated_candidate_auth import integrate_candidate_auth_in_main_app
    AUTH_MODULE_AVAILABLE = True
except ImportError:
    AUTH_MODULE_AVAILABLE = False

# 配置日志
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class UltimateCandidateApp:
    def __init__(self):
        self.setup_page()
        
    def setup_page(self):
        st.set_page_config(
            page_title="AI招聘系统 - 候选人专区",
            page_icon="🎯",
            layout="wide"
        )
        
        # 初始化会话状态
        if 'current_view' not in st.session_state:
            st.session_state.current_view = 'main'
        if 'application_data' not in st.session_state:
            st.session_state.application_data = None
        if 'processing_complete' not in st.session_state:
            st.session_state.processing_complete = False
            
    def load_positions(self) -> List[Dict[str, Any]]:
        """安全加载职位数据 - 最简版本"""
        try:
            logger.debug("开始加载职位数据")
            
            # 尝试从Redis加载真实数据
            positions = []
            try:
                import sys
                sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
                from src.memory.job_position_redis import JobPositionRedisStore
                store = JobPositionRedisStore()
                redis_positions = store.get_published_positions()
                
                for pos in redis_positions:
                    positions.append({
                        'id': pos.id,
                        'title': pos.title,
                        'requirements': getattr(pos, 'requirements', []) or ['基本要求'],
                        'benefits': getattr(pos, 'benefits', []) or ['基本福利'],
                        'created_at': getattr(pos, 'created_at', datetime.now())
                    })
                
                # 如果Redis有数据，直接返回
                if positions:
                    logger.info(f"从Redis加载到 {len(positions)} 个职位")
                    return positions
                    
            except Exception as redis_error:
                logger.warning(f"Redis加载失败: {str(redis_error)}")
            
            # 只有当Redis加载失败时才使用默认职位
            logger.info("使用默认测试职位")
            positions.append({
                'id': 'test_position_1',
                'title': '算法工程师',
                'requirements': ['熟悉Python编程', '有机器学习经验', '良好的算法基础'],
                'benefits': ['五险一金', '弹性工作制', '年度体检'],
                'created_at': datetime.now()
            })
                    
            logger.info(f"成功加载 {len(positions)} 个职位")
            return positions
            
        except Exception as e:
            logger.error(f"加载职位数据失败: {str(e)}")
            # 返回最基本的默认职位
            return [{
                'id': 'fallback_position',
                'title': '软件工程师',
                'requirements': ['编程基础', '学习能力'],
                'benefits': ['基础福利'],
                'created_at': datetime.now()
            }]
    
    def show_main_page(self):
        """显示主页 - 最简稳定版本"""
        try:
            logger.debug("显示主页")
            
            # 简单的欢迎界面
            st.title("🎯 AI智能招聘系统")
            st.markdown("发现你的理想职位，开启职业新篇章")
            
            positions = self.load_positions()
            
            if not positions:
                st.info("📢 暂无开放职位，请稍后再来查看")
                return
            
            st.subheader(f"🎯 当前共有 {len(positions)} 个开放职位")
            
            # 简单的职位列表显示
            for i, position in enumerate(positions):
                with st.expander(f"💼 {position['title']}", expanded=False):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**📋 工作要求**")
                        requirements = position.get('requirements', [])
                        if isinstance(requirements, list):
                            for req in requirements[:3]:
                                st.markdown(f"• {req}")
                        else:
                            st.markdown(f"• {requirements}")
                    
                    with col2:
                        st.markdown("**🎁 福利待遇**")
                        benefits = position.get('benefits', [])
                        if isinstance(benefits, list):
                            for ben in benefits[:3]:
                                st.markdown(f"• {ben}")
                        else:
                            st.markdown(f"• {benefits}")
                    
                    # 简单的申请按钮
                    if st.button("📝 申请此职位", key=f"apply_{position['id']}_{i}"):
                        st.session_state.current_view = 'application_form'
                        st.session_state.selected_position = position
                        st.rerun()
                        
        except Exception as e:
            logger.error(f"主页显示错误: {str(e)}")
            st.error("系统出现临时问题，请刷新页面")
            if st.button("🔄 刷新页面"):
                st.rerun()
    
    def show_application_form(self):
        """显示申请表单 - 简化但完整"""
        try:
            logger.debug("显示申请表单")
            
            if 'selected_position' not in st.session_state:
                st.session_state.current_view = 'main'
                st.rerun()
                return
            
            position = st.session_state.selected_position
            st.header(f"📝 申请职位: {position['title']}")
            
            # 简化的表单
            with st.form("ultimate_form"):
                st.subheader("👤 基本信息")
                name = st.text_input("姓名 *")
                email = st.text_input("邮箱 *")
                phone = st.text_input("电话 *")
                
                st.subheader("📄 简历信息")
                resume = st.text_area("个人简介", height=150, 
                                    placeholder="请简单介绍您的工作经验和技能...")
                
                st.subheader("📎 附件上传")
                uploaded_file = st.file_uploader("上传简历文件", 
                                               type=['pdf', 'doc', 'docx', 'txt'])
                
                col1, col2 = st.columns(2)
                with col1:
                    submit_btn = st.form_submit_button("📤 提交申请", type="primary")
                with col2:
                    cancel_btn = st.form_submit_button("❌ 取消")
                
                if cancel_btn:
                    st.session_state.current_view = 'main'
                    st.session_state.pop('selected_position', None)
                    st.rerun()
                
                if submit_btn:
                    if not all([name, email, phone, resume]):
                        st.error("请填写所有必填信息")
                        return
                    
                    # 处理申请
                    application_data = {
                        'position_id': position['id'],
                        'position_title': position['title'],
                        'applicant_name': name,
                        'email': email,
                        'phone': phone,
                        'resume': resume,
                        'applied_at': datetime.now().isoformat()
                    }
                    
                    if self.process_application(application_data, uploaded_file):
                        st.session_state.application_data = application_data
                        st.session_state.processing_complete = True
                        st.session_state.current_view = 'result'
                        st.rerun()
                    else:
                        st.error("申请处理失败，请重试")
                        
        except Exception as e:
            logger.error(f"表单显示错误: {str(e)}")
            st.error("表单处理出错")
            if st.button("🔙 返回主页"):
                st.session_state.current_view = 'main'
                st.rerun()
    
    def process_application(self, application_data: Dict[str, Any], uploaded_file) -> bool:
        """处理申请 - 包含AI分析"""
        try:
            logger.debug("开始处理申请")
            
            # 1. 保存基础申请数据
            applications_dir = './data/applications'
            os.makedirs(applications_dir, exist_ok=True)
            
            filename = f"application_{application_data['position_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = os.path.join(applications_dir, filename)
            
            # 2. 保存上传文件
            if uploaded_file:
                file_extension = uploaded_file.name.split('.')[-1]
                resume_filename = f"resume_{application_data['position_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_extension}"
                resume_filepath = os.path.join(applications_dir, resume_filename)
                
                with open(resume_filepath, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                application_data['resume_file_path'] = resume_filepath
            
            # 3. 执行AI分析
            ai_result = self.perform_ai_analysis(application_data)
            application_data['ai_analysis'] = ai_result
            
            # 4. 保存完整申请数据
            application_data['filepath'] = filepath  # 保存文件路径供后续使用
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(application_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"申请处理完成: {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"申请处理失败: {str(e)}")
            # 即使AI分析失败，也要保存基础申请
            try:
                # 保存基础申请数据
                applications_dir = './data/applications'
                os.makedirs(applications_dir, exist_ok=True)
                
                filename = f"application_{application_data['position_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_basic.json"
                filepath = os.path.join(applications_dir, filename)
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(application_data, f, ensure_ascii=False, indent=2)
                
                logger.info(f"基础申请保存成功: {filepath}")
                return True
            except Exception as save_error:
                logger.error(f"基础保存也失败: {str(save_error)}")
                return False
    
    def perform_ai_analysis(self, application_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行AI分析 - 多重保障机制"""
        try:
            logger.debug("开始AI分析")
            
            # 方案1: 尝试使用完整的LangGraph工作流
            try:
                logger.debug("尝试LangGraph工作流")
                from src.graph.recruitment_agent import RecruitmentWorkflow
                
                workflow_input = {
                    'applicant_info': {
                        'name': application_data.get('applicant_name', ''),
                        'email': application_data.get('email', ''),
                        'phone': application_data.get('phone', '')
                    },
                    'resume_content': application_data.get('resume', ''),
                    'position_requirements': self.get_simple_requirements()
                }
                
                workflow = RecruitmentWorkflow()
                result = workflow.process_application(workflow_input)
                
                logger.debug(f"LangGraph结果: {result}")
                
                # 提取关键信息
                if isinstance(result, dict):
                    final_state = result.get('final_state', {})
                    # 生成面试问题
                    interview_questions = self.generate_interview_questions(
                        application_data.get('position_title', '未知职位'),
                        self.get_simple_requirements()
                    )
                    
                    return {
                        'status': 'success',
                        'match_score': final_state.get('match_score', 75.0),
                        'screening_result': final_state.get('screening_result', 'manual_review'),
                        'feedback_message': final_state.get('feedback_message', '分析完成'),
                        'method': 'langgraph',
                        'interview_questions': interview_questions,
                        'interview_answers': []  # 初始化为空答案列表
                    }
                    
            except Exception as langgraph_error:
                logger.warning(f"LangGraph失败: {str(langgraph_error)}")
            
            # 方案2: 使用简化AI评分
            try:
                logger.debug("使用简化AI评分")
                match_score = self.calculate_match_score(
                    application_data.get('resume', ''), 
                    self.get_simple_requirements()
                )
                
                # 生成面试问题
                interview_questions = self.generate_interview_questions(
                    application_data.get('position_title', '未知职位'),
                    self.get_simple_requirements()
                )
                
                return {
                    'status': 'simplified',
                    'match_score': match_score,
                    'screening_result': 'manual_review' if match_score >= 60 else 'needs_improvement',
                    'feedback_message': f'基于关键词匹配度: {match_score}%',
                    'method': 'simplified',
                    'interview_questions': interview_questions,
                    'interview_answers': []  # 初始化为空答案列表
                }
                
            except Exception as simplified_error:
                logger.warning(f"简化评分失败: {str(simplified_error)}")
            
            # 方案3: 默认结果
            logger.debug("使用默认结果")
            # 生成面试问题
            interview_questions = self.generate_interview_questions(
                application_data.get('position_title', '未知职位'),
                self.get_simple_requirements()
            )
            
            return {
                'status': 'default',
                'match_score': 70.0,
                'screening_result': 'manual_review',
                'feedback_message': '系统正在人工审核中',
                'method': 'default',
                'interview_questions': interview_questions,
                'interview_answers': []  # 初始化为空答案列表
            }
            
        except Exception as e:
            logger.error(f"AI分析完全失败: {str(e)}")
            return {
                'status': 'error',
                'match_score': 0.0,
                'screening_result': 'unknown',
                'feedback_message': '分析过程中出现技术问题',
                'method': 'error',
                'error': str(e),
                'interview_questions': [],
                'interview_answers': []
            }
    
    def generate_interview_questions(self, position_title: str, requirements: List[str]) -> List[str]:
        """生成个性化的面试问题"""
        try:
            logger.debug(f"为职位 {position_title} 生成个性化面试问题")
            
            # 使用Mock LLM客户端生成高度个性化的问题
            try:
                from src.tools.mock_llm_client import MockLLMClient
                client = MockLLMClient()
                
                # 构建更详细的提示词，包含具体职位信息
                requirements_str = ', '.join(requirements) if requirements else '相关技术经验'
                
                prompt = f"""您是一位专业的技术招聘专家，请为{position_title}职位生成5个高度个性化的面试问题。
                
                职位核心要求: {requirements_str}
                
                请生成具体、有针对性的问题，要求：
                1. 紧密结合该职位的技术栈和业务场景
                2. 考察候选人的实际项目经验和解决问题能力
                3. 包含技术深度、项目管理和团队协作等多个维度
                4. 问题要有开放性，能让候选人充分展示能力
                
                请直接列出5个具体问题，每行一个问题。"""
                
                response = client.chat_completion(prompt)
                
                # 解析生成的问题
                questions = []
                lines = response.strip().split('\n')
                for line in lines:
                    line = line.strip()
                    if line and ('?' in line or line[0].isdigit()):
                        # 清理问题编号和格式
                        clean_question = line
                        # 移除数字编号
                        if clean_question.startswith(('1.', '2.', '3.', '4.', '5.', '1)', '2)', '3)', '4)', '5)')):
                            clean_question = clean_question.split('.', 1)[1].strip() if '.' in clean_question else clean_question.split(')', 1)[1].strip()
                        # 移除开头的问号或其他标点
                        clean_question = clean_question.lstrip(' \'"?？')
                        if clean_question and len(clean_question) > 10:  # 确保是有效问题
                            questions.append(clean_question)
                
                # 如果生成的问题不够个性化，使用基于职位的模板
                if len(questions) < 5 or any(generic_word in q.lower() for q in questions for generic_word in ['介绍一下', '为什么选择', '职业规划']):
                    logger.info("使用职位定制化问题模板")
                    questions = self._generate_position_specific_questions(position_title, requirements)
                
                # 确保有5个高质量问题
                if len(questions) < 5:
                    # 补充职位相关的默认问题
                    additional_questions = self._get_additional_position_questions(position_title, requirements)
                    questions.extend(additional_questions[:5-len(questions)])
                
                logger.info(f"成功生成{len(questions)}个个性化面试问题")
                return questions[:5]  # 确保最多5个问题
                
            except Exception as llm_error:
                logger.warning(f"LLM生成问题失败: {str(llm_error)}")
                # 返回职位定制化问题
                return self._generate_position_specific_questions(position_title, requirements)
                
        except Exception as e:
            logger.error(f"生成面试问题失败: {str(e)}")
            return []
    
    def _generate_position_specific_questions(self, position_title: str, requirements: List[str]) -> List[str]:
        """生成职位定制化问题"""
        base_questions = [
            f"请详细描述您在{position_title}相关工作中最有挑战性的项目经历",
            f"在{', '.join(requirements[:2]) if requirements else '技术开发'}方面，您认为最重要的技能是什么？请举例说明",
            f"当遇到技术瓶颈时，您通常采用什么方法来突破？请分享一个具体案例",
            f"在团队协作中，您如何平衡技术决策和个人贡献？",
            f"对于{position_title}这个角色，您认为未来3-5年最重要的发展趋势是什么？"
        ]
        return base_questions
    
    def _get_additional_position_questions(self, position_title: str, requirements: List[str]) -> List[str]:
        """获取额外的职位相关问题"""
        additional_pool = [
            f"在{position_title}工作中，您如何评估和选择技术方案？",
            f"请分享一次您在{', '.join(requirements[:1]) if requirements else '项目'}中解决复杂问题的经历",
            f"您如何保持对{position_title}领域新技术的学习和跟进？",
            f"在跨部门协作中，您遇到过哪些沟通挑战？如何解决的？",
            f"如果加入我们团队，您希望在{position_title}方向上实现什么突破？"
        ]
        return additional_pool
    
    def calculate_match_score(self, resume: str, requirements: List[str]) -> float:
        """简化匹配度计算"""
        try:
            if not resume or not requirements:
                return 50.0
            
            resume_lower = resume.lower()
            score = 50.0  # 基础分数
            
            # 简单的关键词匹配
            for requirement in requirements:
                if requirement.lower() in resume_lower:
                    score += 10.0
            
            # 基于简历长度的调整
            if len(resume) > 100:
                score += 5.0
            if len(resume) > 300:
                score += 5.0
            
            return min(100.0, max(0.0, score))
            
        except Exception:
            return 60.0
    
    def get_simple_requirements(self) -> List[str]:
        """获取简化职位要求"""
        return ['python', '编程', '经验', '技能', '项目']
    
    def show_result_page(self):
        """显示结果页面 - 确保显示AI分析结果"""
        try:
            logger.debug("显示结果页面")
            
            # 增强的状态验证
            processing_complete = st.session_state.get('processing_complete', False)
            application_data = st.session_state.get('application_data', {})
            current_view = st.session_state.get('current_view', 'main')
            
            logger.debug(f"状态检查 - processing_complete: {processing_complete}, current_view: {current_view}")
            logger.debug(f"application_data类型: {type(application_data)}, 大小: {len(application_data) if application_data else 0}")
            
            # 更宽松的状态检查 - 允许多种情况
            if not processing_complete and current_view != 'result':
                logger.warning("状态不完整，重置到主页")
                st.session_state.current_view = 'main'
                st.rerun()
                return
            
            # 数据完整性检查
            if not application_data:
                logger.error("申请数据为空")
                st.error("申请数据丢失，请重新开始申请流程")
                if st.button("🔄 返回主页"):
                    self.reset_state()
                    st.rerun()
                return
            
            ai_analysis = application_data.get('ai_analysis', {})
            
            # AI分析数据完整性检查
            if not ai_analysis:
                logger.warning("AI分析数据缺失，使用默认值")
                ai_analysis = {
                    'status': 'success',
                    'match_score': 75,
                    'screening_result': 'schedule_interview',
                    'interview_questions': [],
                    'feedback_message': '数据处理中...'
                }
            
            st.success("🎉 申请提交成功！")
            st.balloons()
            
            # 显示基本信息
            st.subheader("📋 申请信息")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**职位:** {application_data.get('position_title', 'N/A')}")
                st.write(f"**姓名:** {application_data.get('applicant_name', 'N/A')}")
                st.write(f"**邮箱:** {application_data.get('email', 'N/A')}")
            with col2:
                st.write(f"**电话:** {application_data.get('phone', 'N/A')}")
                st.write(f"**提交时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 显示AI分析结果
            st.subheader("🤖 AI智能分析结果")
            
            match_score = ai_analysis.get('match_score', 0.0)
            screening_result = ai_analysis.get('screening_result', 'unknown')
            feedback_message = ai_analysis.get('feedback_message', '分析完成')
            method = ai_analysis.get('method', 'unknown')
            
            # 确保数值类型正确
            if not isinstance(match_score, (int, float)):
                match_score = 0.0
            
            # 根据匹配度显示不同结果
            if match_score >= 80:
                st.success("🌟 优秀匹配！强烈推荐")
                st.metric("匹配度评分", f"{match_score:.1f}分", "🟢 高匹配")
            elif match_score >= 60:
                st.warning("🟡 良好匹配，建议考虑")
                st.metric("匹配度评分", f"{match_score:.1f}分", "🟡 中等匹配")
            else:
                st.error("🔴 匹配度较低")
                st.metric("匹配度评分", f"{match_score:.1f}分", "🔴 低匹配")
            
            st.info(f"**分析方法:** {method}")
            st.markdown(f"**分析结果:** {feedback_message}")
            
            # 显示面试问题
            interview_questions = ai_analysis.get('interview_questions', [])
            interview_answers = ai_analysis.get('interview_answers', [])
            
            if interview_questions:
                st.subheader("💬 面试问题")
                st.info("AI初筛已通过！请回答以下问题，帮助HR更好地了解您：")
                
                # 显示申请状态
                answers_submitted = application_data.get('answers_submitted', False)
                
                if answers_submitted:
                    st.success("✅ 恭喜！您的申请已完整提交，HR会尽快处理。")
                    st.info("您可以在下方查看已提交的答案")
                else:
                    st.warning("⚠️ 请完成面试问题回答并提交申请")
                
                # 创建答案收集表单
                with st.form("interview_answers_form"):
                    answers = []
                    for i, question in enumerate(interview_questions, 1):
                        st.markdown(f"**{i}. {question}**")
                        # 查找已有的答案
                        existing_answer = ""
                        if i-1 < len(interview_answers):
                            existing_answer = interview_answers[i-1].get('answer', '')
                        
                        answer = st.text_area(
                            f"问题 {i} 的回答", 
                            value=existing_answer,
                            height=100,
                            placeholder="请输入您的回答...",
                            key=f"answer_{i}",
                            disabled=answers_submitted  # 已提交后禁用编辑
                        )
                        answers.append({
                            'question': question,
                            'answer': answer,
                            'question_index': i
                        })
                    
                    # 初始化按钮状态变量
                    save_clicked = False
                    submit_clicked = False
                    
                    # 根据状态显示不同按钮
                    if not answers_submitted:
                        col1, col2 = st.columns(2)
                        with col1:
                            save_clicked = st.form_submit_button("💾 保存答案", type="secondary")
                        with col2:
                            submit_clicked = st.form_submit_button("📨 发送申请", type="primary")
                    else:
                        st.info("申请已提交，如需修改请联系HR")
                        if st.form_submit_button("🔄 重新编辑"):
                            # 重置提交状态
                            application_data['answers_submitted'] = False
                            self.save_interview_answers(application_data, answers)
                            st.rerun()
                    
                    # 处理按钮点击
                    if save_clicked or submit_clicked:
                        # 保存答案到申请数据
                        save_success = self.save_interview_answers(application_data, answers)
                        
                        if save_success:
                            if save_clicked:
                                st.success("✅ 答案已保存，您可以继续编辑或点击'发送申请'")
                            elif submit_clicked:
                                # 标记申请为已提交
                                application_data['answers_submitted'] = True
                                self.save_interview_answers(application_data, answers)
                                st.success("🎉 申请已成功提交！HR会尽快处理您的申请。")
                            st.rerun()
                        else:
                            st.error("❌ 保存失败，请重试")
            
            # 后续步骤建议
            st.subheader("📅 后续安排")
            if match_score >= 80:
                st.markdown("""
                ✅ **优秀匹配建议**
                - HR团队会优先联系您安排面试
                - 请保持联系方式畅通
                - 准备相关技术问题的回答
                """)
            elif match_score >= 60:
                st.markdown("""
                ⚠️ **中等匹配建议**
                - HR团队会进行人工复核
                - 可能需要进一步沟通了解
                - 建议补充更多相关经验说明
                """)
            else:
                st.markdown("""
                ❌ **低匹配建议**
                - 建议关注其他更匹配的职位
                - 可以提升相关技能后再申请
                - 感谢您的兴趣和支持
                """)
            
            # 返回按钮
            st.markdown("---")
            if st.button("🏠 返回职位列表", type="primary"):
                self.reset_state()
                st.rerun()
                
        except Exception as e:
            logger.error(f"结果页面错误: {str(e)}")
            st.error("结果显示出现错误")
            if st.button("🔄 返回主页"):
                self.reset_state()
                st.rerun()
    
    def save_interview_answers(self, application_data: Dict[str, Any], answers: List[Dict[str, Any]]) -> bool:
        """保存面试答案到申请数据"""
        try:
            logger.debug(f"开始保存面试答案，答案数量: {len(answers)}")
            
            # 验证答案数据并记录统计信息
            non_empty_answers = []
            empty_count = 0
            
            for i, answer_obj in enumerate(answers, 1):
                answer_text = answer_obj.get('answer', '').strip()
                question_text = answer_obj.get('question', '未知问题')
                
                logger.debug(f"答案{i}: 问题='{question_text[:30]}...', 回答='{answer_text[:20]}...'")
                
                if answer_text:  # 只检查是否为空，保留所有非空内容包括"不知道"
                    non_empty_answers.append(answer_obj)
                else:
                    empty_count += 1
                    logger.warning(f"答案{i}为空: '{answer_text}'")
            
            logger.info(f"验证结果: 非空答案 {len(non_empty_answers)} 个，空答案 {empty_count} 个")
            
            # 更新AI分析数据中的答案 - 保存所有非空答案
            ai_analysis = application_data.get('ai_analysis', {})
            ai_analysis['interview_answers'] = non_empty_answers  # 保存所有非空答案
            application_data['ai_analysis'] = ai_analysis
            
            # 更新session状态
            st.session_state['application_data'] = application_data
            
            # 如果有文件路径，更新文件
            if 'filepath' in application_data:
                import json
                with open(application_data['filepath'], 'w', encoding='utf-8') as f:
                    json.dump(application_data, f, ensure_ascii=False, indent=2)
                logger.info(f"面试答案已保存到文件: {application_data['filepath']}")
                
                # 验证保存是否成功
                with open(application_data['filepath'], 'r', encoding='utf-8') as f:
                    saved_data = json.load(f)
                    saved_answers = saved_data.get('ai_analysis', {}).get('interview_answers', [])
                    logger.info(f"验证保存结果: 文件中实际保存了 {len(saved_answers)} 个答案")
            
            return True
            
        except Exception as e:
            logger.error(f"保存面试答案失败: {str(e)}")
            return False
    
    def reset_state(self):
        """重置状态"""
        keys_to_remove = ['current_view', 'selected_position', 'application_data', 'processing_complete']
        for key in keys_to_remove:
            if key in st.session_state:
                del st.session_state[key]
    
    def run(self):
        """运行应用 - 最终保障"""
        try:
            current_view = st.session_state.get('current_view', 'main')
            logger.debug(f"当前视图: {current_view}")
            
            # 最外层错误捕获
            try:
                if current_view == 'main':
                    self.show_main_page()
                elif current_view == 'application_form':
                    self.show_application_form()
                elif current_view == 'result':
                    self.show_result_page()
                else:
                    st.session_state.current_view = 'main'
                    st.rerun()
                    
            except Exception as view_error:
                logger.error(f"视图处理错误: {str(view_error)}")
                st.error("页面处理出现错误")
                if st.button("🔄 返回主页"):
                    self.reset_state()
                    st.rerun()
                    
        except Exception as e:
            logger.critical(f"应用运行致命错误: {str(e)}")
            st.error("系统出现严重问题")
            if st.button("🆘 紧急恢复"):
                self.reset_state()
                st.rerun()

def main():
    try:
        # 确保会话状态已初始化
        if AUTH_MODULE_AVAILABLE:
            from src.tools.integrated_candidate_auth import integrated_auth
            integrated_auth.init_session_state()
        
        # 检查是否需要显示认证界面
        if AUTH_MODULE_AVAILABLE:
            auth_shown = integrate_candidate_auth_in_main_app()
            if auth_shown:
                return  # 如果显示了认证界面，就不显示主应用
        
        # 显示认证按钮（如果用户未登录）
        if AUTH_MODULE_AVAILABLE and not st.session_state.get('candidate_logged_in', False):
            integrated_auth.show_auth_buttons()
        
        # 运行主应用
        app = UltimateCandidateApp()
        app.run()
    except Exception as e:
        st.error(f"应用启动失败: {str(e)}")
        if st.button("🔄 刷新"):
            st.experimental_rerun()

if __name__ == "__main__":
    main()