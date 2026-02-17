"""
Email Sender Module
邮件发送工具模块，集成SendGrid服务
"""
import os
import logging
from typing import List, Dict, Optional, Union
from dataclasses import dataclass
from datetime import datetime
from dotenv import load_dotenv
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, Content

logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()


@dataclass
class EmailTemplate:
    """邮件模板数据结构"""
    subject: str
    body_html: str
    body_text: str


class EmailSender:
    """邮件发送器类"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: str = "AI Recruiting System"
    ):
        """
        初始化邮件发送器
        
        Args:
            api_key: SendGrid API密钥
            from_email: 发件人邮箱
            from_name: 发件人名称
        """
        self.api_key = api_key or os.getenv("SENDGRID_API_KEY")
        self.from_email = from_email or os.getenv("FROM_EMAIL")
        self.from_name = from_name
        
        if not self.api_key:
            raise ValueError("SendGrid API key is required")
        if not self.from_email:
            raise ValueError("From email is required")
        
        self.client = SendGridAPIClient(api_key=self.api_key)
        
        # 预定义邮件模板
        self.templates = self._initialize_templates()
    
    def _initialize_templates(self) -> Dict[str, EmailTemplate]:
        """初始化预定义邮件模板"""
        return {
            "interview_invitation": EmailTemplate(
                subject="面试邀请 - {{position}}职位",
                body_html="""
                <html>
                <body>
                    <h2>您好 {{candidate_name}}，</h2>
                    <p>感谢您申请我们公司的<strong>{{position}}</strong>职位。</p>
                    <p>我们很高兴地通知您，您的简历已经通过初步筛选，现邀请您参加面试。</p>
                    
                    <h3>面试安排：</h3>
                    <ul>
                        <li><strong>时间：</strong>{{interview_time}}</li>
                        <li><strong>地点：</strong>{{interview_location}}</li>
                        <li><strong>面试官：</strong>{{interviewer}}</li>
                    </ul>
                    
                    <p>请确认您能否按时参加。如有任何问题，请随时联系我们。</p>
                    
                    <p>期待与您的见面！</p>
                    
                    <p>此致<br>{{company_name}} HR团队</p>
                </body>
                </html>
                """,
                body_text="""
                您好 {{candidate_name}}，
                
                感谢您申请我们公司的{{position}}职位。
                我们很高兴地通知您，您的简历已经通过初步筛选，现邀请您参加面试。
                
                面试安排：
                - 时间：{{interview_time}}
                - 地点：{{interview_location}}
                - 面试官：{{interviewer}}
                
                请确认您能否按时参加。如有任何问题，请随时联系我们。
                
                期待与您的见面！
                
                此致
                {{company_name}} HR团队
                """
            ),
            
            "rejection_notice": EmailTemplate(
                subject="职位申请结果通知",
                body_html="""
                <html>
                <body>
                    <h2>您好 {{candidate_name}}，</h2>
                    <p>感谢您申请我们公司的<strong>{{position}}</strong>职位。</p>
                    <p>经过仔细评估，我们很遗憾地通知您，此次未能为您提供合适的机会。</p>
                    
                    <p>这并不意味着您的能力不足，而是目前的职位要求与您的背景匹配度不够理想。
                    我们会将您的简历保存在人才库中，如有更合适的职位机会，会及时与您联系。</p>
                    
                    <p>再次感谢您对我们公司的关注，祝您求职顺利！</p>
                    
                    <p>此致<br>{{company_name}} HR团队</p>
                </body>
                </html>
                """,
                body_text="""
                您好 {{candidate_name}}，
                
                感谢您申请我们公司的{{position}}职位。
                经过仔细评估，我们很遗憾地通知您，此次未能为您提供合适的机会。
                
                这并不意味着您的能力不足，而是目前的职位要求与您的背景匹配度不够理想。
                我们会将您的简历保存在人才库中，如有更合适的职位机会，会及时与您联系。
                
                再次感谢您对我们公司的关注，祝您求职顺利！
                
                此致
                {{company_name}} HR团队
                """
            ),
            
            "follow_up_request": EmailTemplate(
                subject="需要更多信息 - {{position}}职位申请",
                body_html="""
                <html>
                <body>
                    <h2>您好 {{candidate_name}}，</h2>
                    <p>感谢您申请我们公司的<strong>{{position}}</strong>职位。</p>
                    <p>为了更好地评估您的申请，我们需要您提供一些额外信息：</p>
                    
                    <ul>
                        {{#each requested_info}}
                        <li>{{this}}</li>
                        {{/each}}
                    </ul>
                    
                    <p>请您在{{deadline}}前回复此邮件并提供上述信息。</p>
                    <p>如有任何疑问，请随时联系我们。</p>
                    
                    <p>期待您的回复！</p>
                    
                    <p>此致<br>{{company_name}} HR团队</p>
                </body>
                </html>
                """,
                body_text="""
                您好 {{candidate_name}}，
                
                感谢您申请我们公司的{{position}}职位。
                为了更好地评估您的申请，我们需要您提供一些额外信息：
                
                {{requested_info}}
                
                请您在{{deadline}}前回复此邮件并提供上述信息。
                如有任何疑问，请随时联系我们。
                
                期待您的回复！
                
                此致
                {{company_name}} HR团队
                """
            )
        }
    
    def send_email(
        self,
        to_emails: Union[str, List[str]],
        template_name: str,
        template_vars: Dict[str, str],
        attachments: Optional[List[Dict[str, str]]] = None
    ) -> bool:
        """
        发送邮件
        
        Args:
            to_emails: 收件人邮箱（单个或列表）
            template_name: 模板名称
            template_vars: 模板变量
            attachments: 附件列表
            
        Returns:
            bool: 是否发送成功
        """
        try:
            # 获取模板
            if template_name not in self.templates:
                raise ValueError(f"模板不存在: {template_name}")
            
            template = self.templates[template_name]
            
            # 替换模板变量
            subject = self._render_template(template.subject, template_vars)
            html_content = self._render_template(template.body_html, template_vars)
            text_content = self._render_template(template.body_text, template_vars)
            
            # 创建邮件对象
            message = Mail(
                from_email=Email(self.from_email, self.from_name),
                to_emails=to_emails if isinstance(to_emails, list) else [to_emails],
                subject=subject,
                plain_text_content=text_content,
                html_content=html_content
            )
            
            # 添加附件（如果有）
            if attachments:
                for attachment in attachments:
                    message.add_attachment(attachment)
            
            # 发送邮件
            response = self.client.send(message)
            
            if response.status_code == 202:
                logger.info(f"邮件发送成功: {to_emails}")
                return True
            else:
                logger.error(f"邮件发送失败，状态码: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"发送邮件时出错: {str(e)}")
            return False
    
    def _render_template(self, template: str, variables: Dict[str, str]) -> str:
        """
        渲染模板变量
        
        Args:
            template: 模板字符串
            variables: 变量字典
            
        Returns:
            str: 渲染后的字符串
        """
        result = template
        for key, value in variables.items():
            placeholder = "{{" + key + "}}"
            result = result.replace(placeholder, str(value))
        return result
    
    def send_interview_invitation(
        self,
        candidate_email: str,
        candidate_name: str,
        position: str,
        interview_time: str,
        interview_location: str,
        interviewer: str,
        company_name: str = "公司名称"
    ) -> bool:
        """
        发送面试邀请邮件
        
        Args:
            candidate_email: 候选人邮箱
            candidate_name: 候选人姓名
            position: 职位名称
            interview_time: 面试时间
            interview_location: 面试地点
            interviewer: 面试官
            company_name: 公司名称
            
        Returns:
            bool: 是否发送成功
        """
        template_vars = {
            "candidate_name": candidate_name,
            "position": position,
            "interview_time": interview_time,
            "interview_location": interview_location,
            "interviewer": interviewer,
            "company_name": company_name
        }
        
        return self.send_email(
            to_emails=candidate_email,
            template_name="interview_invitation",
            template_vars=template_vars
        )
    
    def send_rejection_notice(
        self,
        candidate_email: str,
        candidate_name: str,
        position: str,
        company_name: str = "公司名称"
    ) -> bool:
        """
        发送拒绝通知邮件
        
        Args:
            candidate_email: 候选人邮箱
            candidate_name: 候选人姓名
            position: 职位名称
            company_name: 公司名称
            
        Returns:
            bool: 是否发送成功
        """
        template_vars = {
            "candidate_name": candidate_name,
            "position": position,
            "company_name": company_name
        }
        
        return self.send_email(
            to_emails=candidate_email,
            template_name="rejection_notice",
            template_vars=template_vars
        )
    
    def send_follow_up_request(
        self,
        candidate_email: str,
        candidate_name: str,
        position: str,
        requested_info: List[str],
        deadline: str,
        company_name: str = "公司名称"
    ) -> bool:
        """
        发送跟进请求邮件
        
        Args:
            candidate_email: 候选人邮箱
            candidate_name: 候选人姓名
            position: 职位名称
            requested_info: 请求的信息列表
            deadline: 截止日期
            company_name: 公司名称
            
        Returns:
            bool: 是否发送成功
        """
        # 格式化请求信息为字符串
        info_str = "\n".join([f"- {info}" for info in requested_info])
        
        template_vars = {
            "candidate_name": candidate_name,
            "position": position,
            "requested_info": info_str,
            "deadline": deadline,
            "company_name": company_name
        }
        
        return self.send_email(
            to_emails=candidate_email,
            template_name="follow_up_request",
            template_vars=template_vars
        )
    
    def validate_email(self, email: str) -> bool:
        """
        验证邮箱格式
        
        Args:
            email: 邮箱地址
            
        Returns:
            bool: 是否有效
        """
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None


# 全局邮件发送器实例
_email_sender: Optional[EmailSender] = None


def get_email_sender() -> EmailSender:
    """获取全局邮件发送器实例"""
    global _email_sender
    if _email_sender is None:
        _email_sender = EmailSender()
    return _email_sender


# 便捷函数
def send_interview_invite(
    candidate_email: str,
    candidate_name: str,
    position: str,
    interview_time: str,
    interview_location: str,
    interviewer: str
) -> bool:
    """便捷函数：发送面试邀请"""
    sender = get_email_sender()
    return sender.send_interview_invitation(
        candidate_email, candidate_name, position,
        interview_time, interview_location, interviewer
    )


def send_rejection(
    candidate_email: str,
    candidate_name: str,
    position: str
) -> bool:
    """便捷函数：发送拒绝通知"""
    sender = get_email_sender()
    return sender.send_rejection_notice(candidate_email, candidate_name, position)