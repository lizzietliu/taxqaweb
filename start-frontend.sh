#!/bin/bash

echo "🎨 启动前端开发服务器..."
echo "================================"
echo ""

cd frontend

echo "📋 检查依赖..."
if [ ! -d "node_modules" ]; then
    echo "⏳ 安装依赖中..."
    npm install
    echo "✅ 依赖安装完成"
else
    echo "✅ 依赖已存在"
fi

echo ""
echo "🔥 启动Vite开发服务器..."
echo "访问地址: http://localhost:5173"
echo "停止服务器: Ctrl+C"
echo ""
echo "================================"
echo ""

npm run dev