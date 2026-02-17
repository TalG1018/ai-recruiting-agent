#!/bin/bash
# 面试安排系统集成测试启动脚本

echo "🚀 启动AI招聘面试安排集成系统..."

# 检查依赖
echo "🔍 检查依赖..."
if ! python -c "import bcrypt" 2>/dev/null; then
    echo "📦 安装bcrypt依赖..."
    pip install bcrypt
fi

# 启动Redis服务
echo "🔄 启动Redis数据库(持久化模式)..."
if ! pgrep -x "redis-server" > /dev/null; then
    redis-server /root/lanyun-tmp/ai-recruiting-agent/redis.conf --daemonize yes
    # 确保持久化配置生效
    sleep 1
    if redis-cli config set save "900 1 300 10 60 10000" >/dev/null 2>&1; then
        echo "✅ Redis服务启动成功(持久化已启用)"
    else
        echo "⚠️ Redis启动成功但持久化配置失败"
    fi
else
    echo "✅ Redis服务已在运行"
    # 检查持久化配置
    if redis-cli config get save | grep -q "900 1 300 10 60 10000"; then
        echo "✅ Redis持久化配置正常"
    else
        echo "⚠️ Redis持久化配置需要更新"
        redis-cli config set save "900 1 300 10 60 10000" >/dev/null 2>&1
    fi
fi

# 等待Redis启动
sleep 2

# 验证Redis连接
if redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis连接正常"
else
    echo "❌ Redis连接失败"
    exit 1
fi

# 启动服务
echo "サービ 启动候选人页面 (含认证功能)..."
streamlit run frontend/candidate_app.py --server.port 8502 & 
CANDIDATE_PID=$!

echo "サービ 启动HR管理后台 (增强版)..."
streamlit run enhanced_hr_app.py --server.port 8501 &
HR_PID=$!

# 演示应用已移除
echo "ℹ️  演示应用已移除，仅启动核心服务"

echo "✅ 所有服务启动完成！"
echo ""
echo "🌐 访问地址:"
echo "   候选人页面: http://localhost:8502"
echo "   HR管理后台: http://localhost:8501"
echo ""
echo "🔐 登录信息:"
echo "   HR账户: root / root123"
echo "   演示HR: hr_admin / hr123"
echo ""
echo "サービ 进程ID:"
echo "   候选人: $CANDIDATE_PID"
echo "   HR后台: $HR_PID"
echo ""
echo "⏹️  停止服务请按 Ctrl+C"

# 等待用户中断
wait