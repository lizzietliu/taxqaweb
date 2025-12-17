#!/bin/bash
echo "🚀 启动税务AI问答引擎..."
echo "================================"

cd /tmp/cc-agent/60680109/project/python-services

# 激活虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✅ 虚拟环境已激活"
else
    echo "⚠️  虚拟环境不存在，正在创建..."
    python -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
fi

# 检查并安装依赖
if [ ! -f "requirements_installed.flag" ]; then
    echo "📦 安装Python依赖..."
    pip install -r requirements.txt
    touch requirements_installed.flag
    echo "✅ 依赖安装完成"
else
    echo "✅ 依赖已安装"
fi

# 启动FastAPI服务
echo ""
echo "🔥 启动AI引擎服务器..."
echo "监听端口: 8000"
echo "API文档: http://localhost:8000/docs"
echo "健康检查: http://localhost:8000/health"
echo ""
echo "⚠️  重要：保持此终端打开！"
echo "停止服务器: Ctrl+C"
echo "================================"

uvicorn app:app --reload --host 0.0.0.0 --port 8000