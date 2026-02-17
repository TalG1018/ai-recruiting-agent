#!/bin/bash

echo "🛑 停止AI招聘系统服务..."

# 停止Streamlit应用
echo "🔄 停止Web服务..."
pkill -f "streamlit.*hr_app.py" 2>/dev/null
pkill -f "streamlit.*enhanced_hr_app.py" 2>/dev/null
pkill -f "streamlit.*candidate_app.py" 2>/dev/null
pkill -f "streamlit.*demo_interview_scheduler.py" 2>/dev/null
echo "✅ Web服务已停止"

# 停止Redis服务
echo "🔄 安全停止Redis数据库(保存数据)..."
if command -v redis-cli >/dev/null 2>&1; then
    if redis-cli ping >/dev/null 2>&1; then
        redis-cli shutdown save
        echo "✅ Redis数据已保存并停止"
    else
        echo "⚠️ Redis未响应，强制终止..."
        pkill -f "redis-server" 2>/dev/null
    fi
else
    echo "⚠️ Redis客户端不可用，强制终止..."
    pkill -f "redis-server" 2>/dev/null
fi

echo ""
echo "📊 当前运行的服务:"
echo "   Redis: $(pgrep -x redis-server > /dev/null && echo '运行中' || echo '已停止')"
echo "   HR后台: $(pgrep -f 'streamlit.*hr_app.py\|streamlit.*enhanced_hr_app.py' > /dev/null && echo '运行中' || echo '已停止')"
echo "   候选人: $(pgrep -f 'streamlit.*candidate_app.py' > /dev/null && echo '运行中 (含AI处理)' || echo '已停止')"
echo "   演示应用: $(pgrep -f 'streamlit.*demo_interview_scheduler.py' > /dev/null && echo '运行中' || echo '已停止')"
echo ""
echo "✅ 服务停止完成！"