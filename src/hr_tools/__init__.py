"""
HR管理系统工具包
包含认证、职位管理、招聘要求、福利待遇等核心功能模块
"""

__version__ = "1.0.0"
__author__ = "AI Recruiting System"

# 导出主要模块接口
from .auth import (
    authenticate_user,
    initialize_hr_session,
    show_login_page,
    show_logout_button
)

from .dashboard import (
    show_dashboard_header,
    show_statistics_sidebar,
    show_debug_info
)

from .requirements import (
    edit_job_requirements,
    show_requirements_preview
)

from .benefits import (
    edit_benefits_package,
    show_benefits_preview,
    create_and_publish_position
)

from .position_manager import (
    manage_job_positions,
    show_edit_form,
    publish_position_db,
    delete_position_db
)

from .talent_management import (
    analyze_candidate_resume,
    show_talent_analysis_interface,
    integrate_talent_management_in_hr,
    convert_dict_to_profile
)

__all__ = [
    'authenticate_user',
    'initialize_hr_session',
    'show_login_page',
    'show_logout_button',
    'show_dashboard_header',
    'show_statistics_sidebar',
    'show_debug_info',
    'edit_job_requirements',
    'show_requirements_preview',
    'edit_benefits_package',
    'show_benefits_preview',
    'create_and_publish_position',
    'manage_job_positions',
    'show_edit_form',
    'publish_position_db',
    'delete_position_db',
    'analyze_candidate_resume',
    'show_talent_analysis_interface',
    'integrate_talent_management_in_hr',
    'convert_dict_to_profile'
]