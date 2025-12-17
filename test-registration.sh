#!/bin/bash

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║           测试注册功能 - 完整流程验证                         ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# 清理旧进程
echo "🧹 清理旧进程..."
pkill -f "node.*backend.*index.js" 2>/dev/null
sleep 1

# 检查并安装后端依赖
echo ""
echo "📦 检查后端依赖..."
cd backend
if [ ! -d "node_modules" ] || [ ! -d "node_modules/express" ]; then
    echo "⏳ 安装后端依赖..."
    npm install --silent
    echo "✅ 后端依赖已安装"
else
    echo "✅ 后端依赖存在"
fi

# 启动后端
echo ""
echo "🚀 启动后端服务器..."
node index.js > /tmp/backend-test.log 2>&1 &
BACKEND_PID=$!
echo "   后端PID: $BACKEND_PID"

# 等待后端启动
echo "⏳ 等待后端启动..."
sleep 3

# 检查后端健康
echo ""
echo "🏥 检查后端健康..."
HEALTH_CHECK=$(curl -s http://localhost:3000/health 2>&1)

if [[ "$HEALTH_CHECK" == *"status"*"ok"* ]]; then
    echo "✅ 后端运行正常"
    echo "   响应: $HEALTH_CHECK"
else
    echo "❌ 后端启动失败"
    echo "   错误日志:"
    cat /tmp/backend-test.log
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

# 测试注册API
echo ""
echo "🧪 测试注册API..."
TIMESTAMP=$(date +%s)
TEST_EMAIL="test${TIMESTAMP}@example.com"

REGISTER_RESULT=$(curl -s -X POST http://localhost:3000/api/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"${TEST_EMAIL}\",\"password\":\"test123456\",\"fullName\":\"测试用户\",\"companyName\":\"测试公司\"}")

echo "   测试邮箱: $TEST_EMAIL"
echo "   响应: $REGISTER_RESULT"

if [[ "$REGISTER_RESULT" == *"注册成功"* ]]; then
    echo "✅ 注册API测试通过"
else
    echo "❌ 注册API测试失败"
fi

# 清理
echo ""
echo "🧹 清理测试环境..."
kill $BACKEND_PID 2>/dev/null
sleep 1

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║                    测试完成                                   ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""
echo "📋 下一步："
echo "   1. 打开终端1: cd backend && node index.js"
echo "   2. 打开终端2: cd frontend && npm run dev"
echo "   3. 浏览器访问: http://localhost:5173"
echo "   4. 测试注册功能"
echo ""
