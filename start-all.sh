#!/bin/bash
echo "=== 启动完整系统 ==="
cd /tmp/cc-agent/60680109/project

# 清理
pkill -f "node.*index.js" 2>/dev/null
pkill -f "vite" 2>/dev/null
sleep 2

# 后端
echo "启动后端..."
cd backend
npm install --silent 2>&1 | tail -1
node index.js > /tmp/backend.log 2>&1 &
BACKEND_PID=$!
sleep 3

# 前端
echo "启动前端..."
cd ../frontend
npm install --silent 2>&1 | tail -1
npm run dev > /tmp/frontend.log 2>&1 &
FRONTEND_PID=$!
sleep 5

echo ""
echo "✅ 系统已启动"
echo "   后端: http://localhost:3000 (PID: $BACKEND_PID)"
echo "   前端: http://localhost:5173 (PID: $FRONTEND_PID)"
echo ""
echo "测试："
curl -s http://localhost:3000/
echo ""
