# AI Recruiting Agent 智能招聘系统

一个基于LangGraph和Qwen3-8B大语言模型的智能招聘系统，集成了AI面试安排、候选人筛选和智能人才画像等功能。

## 🎯 系统特色

- **智能面试安排**: 自动化面试调度和候选人管理
- **AI驱动筛选**: 基于大语言模型的简历智能匹配
- **实时数据同步**: Redis数据库支持的实时信息更新
- **模块化设计**: 清晰的架构便于扩展和维护
- **轻量化部署**: 使用Qwen3-8B本地模型，无需外部API依赖

## 🏗️ 系统架构

### LangGraph工作流架构
```
┌─────────────────────────────────────────────────────────────┐
│                      用户界面 (Streamlit)                     │
├─────────────────────────────────────────────────────────────┤
│  候选人申请 ──→ AI筛选 ──→ 面试安排 ──→ HR管理面板            │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    LangGraph 工作流引擎                       │
│  ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐     │
│  │ 简历解析 │ → │ 能力评估 │ → │ 匹配评分 │ → │ 筛选决策 │     │
│  │ 节点    │   │ 节点    │   │ 节点    │   │ 节点    │     │
│  └─────────┘   └─────────┘   └─────────┘   └────┬────┘     │
│                                                  │          │
│                           ┌──────────┬──────────┼──────────┐
│                           ↓          ↓          ↓          │
│                      ┌─────────┐ ┌─────────┐ ┌─────────┐   │
│                      │安排面试 │ │人工审核 │ │拒绝申请 │   │
│                      │分支    │ │分支    │ │分支    │   │
│                      └────┬────┘ └────┬────┘ └─────────┘   │
│                           │          │                     │
│                      ┌────┴──────────┴────┐                │
│                      │     结果归档节点     │                │
│                      │ (数据存储/报告生成)  │                │
│                      └─────────────────────┘                │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                      工具层 (Tools)                          │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────┐ │
│  │ 文档解析器  │ │ LLM客户端  │ │ Redis存储  │ │ 面试调度  │ │
│  │ (简历处理)  │ │ (Qwen3-8B) │ │ (数据同步) │ │ (安排管理)│ │
│  └────────────┘ └────────────┘ └────────────┘ └──────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 技术栈

- **核心框架**: LangGraph, Streamlit, Python 3.11+
- **大语言模型**: Qwen3-8B (本地部署)
- **数据库**: Redis (持久化存储)
- **文档处理**: Unstructured, PyPDF, python-docx
- **前端框架**: Streamlit
- **依赖管理**: pip, virtual environment

## 🚀 快速开始

### 1. 环境准备

```bash
# 克隆项目
cd ai-recruiting-agent

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 下载模型

从ModelScope下载Qwen3-8B模型：
```bash
# 访问以下链接下载模型
https://www.modelscope.cn/models/Qwen/Qwen3-8B

# 将模型文件放置在以下目录
mkdir -p models/qwen3_8b
# 解压下载的模型文件到该目录
```

### 3. 启动服务

```bash
# 启动完整服务套件
bash start_services.sh

# 或单独启动各组件
# 启动候选人页面
streamlit run frontend/candidate_app.py --server.port 8502

# 启动HR管理后台
streamlit run enhanced_hr_app.py --server.port 8501
```

## 📁 项目结构

```
ai-recruiting-agent/
├── src/                    # 核心源码
│   ├── graph/             # LangGraph工作流
│   │   ├── state.py       # 状态定义
│   │   ├── nodes.py       # 节点实现
│   │   ├── edges.py       # 边缘逻辑
│   │   └── workflow.py    # 工作流编排
│   ├── tools/             # 工具封装
│   │   ├── document_parser.py    # 文档解析
│   │   ├── llm_client.py         # LLM客户端
│   │   ├── vector_store.py       # 向量存储
│   │   ├── interview_scheduler_db.py  # 面试调度数据库
│   │   └── hr_interview_scheduler.py  # HR面试调度器
│   ├── hr_tools/          # HR工具模块
│   │   ├── auth.py        # 认证模块
│   │   ├── dashboard.py   # 仪表板
│   │   ├── requirements.py # 招聘要求管理
│   │   ├── benefits.py    # 福利待遇管理
│   │   ├── position_manager.py    # 职位管理
│   │   └── application_manager.py # 申请管理
│   └── memory/            # 记忆系统
│       └── feedback_store.py   # 反馈存储
├── frontend/              # 前端界面
│   ├── candidate_app.py   # 候选人申请界面
│   └── hr_app.py          # HR管理界面
├── models/                # 模型文件
│   └── qwen3_8b/          # Qwen3-8B模型
├── data/                  # 数据存储
│   ├── applications/      # 申请数据
│   ├── interviews/        # 面试数据
│   └── shared/           # 共享数据
├── config/                # 配置文件
│   └── production.yaml   # 生产环境配置
├── requirements.txt       # 依赖包清单
├── start_services.sh     # 启动脚本
├── stop_services.sh      # 停止脚本
└── README.md             # 项目文档
```

## 🎯 核心功能模块

### 1. 候选人申请模块
- 在线职位浏览和申请
- 简历文件上传和解析
- AI智能匹配度评估
- 实时申请状态跟踪

### 2. HR管理模块
- 职位信息发布和管理
- 候选人申请筛选和评估
- 面试安排和调度
- 人才画像分析和可视化

### 3. AI筛选引擎
- 基于LangGraph的工作流处理
- Qwen3-8B大模型驱动的能力评估
- 多维度匹配度计算
- 智能筛选决策

### 4. 面试调度系统
- 自动化面试时间安排
- 候选人和HR双向协调
- 面试状态实时更新
- 历史面试数据管理

## ⚙️ 配置说明

主要配置项位于 `config/production.yaml`：

```yaml
# 数据库配置
database:
  redis_host: localhost
  redis_port: 6379
  redis_db: 0

# 模型配置
model:
  path: "./models/qwen3_8b"
  name: "qwen3-8b"

# 应用配置
app:
  candidate_port: 8502
  hr_port: 8501
```

## 🧪 测试

运行系统测试：
```bash
# 测试所有功能
python -m pytest tests/

# 测试特定模块
python -m pytest tests/test_interview_scheduler.py
```

## 📈 性能优化

### Redis持久化配置
系统默认启用Redis RDB持久化，确保数据安全：
- 自动保存间隔：每60秒或1000次写入
- 数据备份目录：项目根目录

### 模型优化
- 使用Qwen3-8B平衡性能和精度
- 本地部署避免网络延迟
- 支持模型量化以降低资源消耗

## 🔒 安全考虑

- 所有敏感数据加密存储
- 用户认证和权限控制
- 输入验证和SQL注入防护
- 定期安全审计和更新

## 🤝 贡献指南

欢迎贡献代码！请遵循以下流程：

1. Fork项目仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建Pull Request

## 📄 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 📞 联系方式

如有问题或建议，请通过以下方式联系我们：
- GitHub Issues: 提交bug报告或功能请求
- Email: tal021122@outlook.com

