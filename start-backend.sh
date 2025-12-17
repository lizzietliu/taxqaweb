#!/bin/bash

echo "🚀 启动后端服务器..."
echo "================================"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR/backend"

echo "📋 检查并安装依赖..."
if [ ! -d "node_modules" ]; then
    echo "⏳ 首次运行，安装依赖中..."
    npm install
    echo "✅ 依赖安装完成"
else
    echo "✅ 依赖已存在"
fi

echo ""
echo "🔥 启动Express服务器..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "监听端口: 3000"
echo "API地址: http://localhost:3000"
echo "健康检查: http://localhost:3000/health"
echo ""
echo "⚠️  重要：保持此终端打开！"
echo "停止服务器: Ctrl+C"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

node index.js