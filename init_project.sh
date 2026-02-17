#!/bin/bash

echo "🚀 初始化AI招聘系统项目..."

# 检查Python版本
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到Python3，请先安装Python 3.11+"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "✅ Python版本: $PYTHON_VERSION"

# 创建虚拟环境
echo "🔧 创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 升级pip
echo "⬆️  升级pip..."
pip install --upgrade pip

# 安装依赖
echo "📦 安装项目依赖..."
pip install -r requirements.txt

# 创建必要的目录
echo "📁 创建数据目录..."
mkdir -p data/{applications,interviews,shared}
mkdir -p logs

# 检查模型目录
if [ ! -d "models/qwen3_8b" ]; then
    echo "⚠️  未找到Qwen3-8B模型，请从以下链接下载："
    echo "   https://www.modelscope.cn/models/Qwen/Qwen3-8B"
    echo "   并将模型文件解压到 models/qwen3_8b/ 目录"
fi

echo "✅ 项目初始化完成！"
echo ""
echo "下一步操作："
echo "1. 下载Qwen3-8B模型到 models/qwen3_8b/"
echo "2. 运行 bash start_services.sh 启动服务"
echo "3. 访问 http://localhost:8501 (HR界面) 和 http://localhost:8502 (候选人界面)"
