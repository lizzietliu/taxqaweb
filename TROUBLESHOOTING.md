# 🔧 故障排除指南

## ❌ 问题：注册时显示 "fetch failed"

### 原因
前端无法连接到后端API服务器，通常是因为：
1. **后端服务器没有运行** ⭐ 最常见
2. 端口被占用
3. CORS配置问题
4. 网络连接问题

---

## ✅ 解决方案

### 🎯 快速修复（推荐）

**第1步：启动后端服务器**

打开**第一个终端**：
```bash
./start-backend.sh
```

或者手动启动：
```bash
cd backend
node index.js
```

**等待看到以下信息：**
```
🚀 后端服务器运行在端口 3000
📊 数据库: https://oncbqpjudupmgesbpbrc.supabase.co
```

**第2步：启动前端服务器**

打开**第二个终端**：
```bash
./start-frontend.sh
```

或者手动启动：
```bash
cd frontend
npm run dev
```

**等待看到：**
```
Local: http://localhost:5173/
```

**第3步：测试注册**

1. 在浏览器打开 http://localhost:5173
2. 点击"立即注册"
3. 填写信息并提交
4. 应该成功注册

---

## 🔍 详细诊断

### 检查1: 后端是否运行？

运行以下命令：
```bash
curl http://localhost:3000/health
```

**期望结果：**
```json
{"status":"ok","message":"中国税务政策Q&A系统运行正常"}
```

**如果显示 "Connection refused"：**
- ❌ 后端没有运行
- ✅ 解决：按照上面的步骤启动后端

### 检查2: 端口3000是否被占用？

```bash
lsof -i :3000
```

**如果端口被占用：**
- 终止占用的进程，或
- 修改后端端口（编辑 `backend/index.js` 的 PORT 变量）

### 检查3: 前端是否在运行？

访问 http://localhost:5173

**如果无法访问：**
- 确保前端服务器已启动
- 检查端口5173是否被占用

### 检查4: 依赖是否安装？

```bash
# 检查后端依赖
cd backend && npm list express

# 检查前端依赖
cd frontend && npm list vue
```

**如果显示错误：**
```bash
# 重新安装后端依赖
cd backend && rm -rf node_modules && npm install

# 重新安装前端依赖
cd frontend && rm -rf node_modules && npm install
```

---

## 🐛 常见错误和解决方案

### 错误1: "fetch failed"
**原因：** 后端未运行
**解决：** 启动后端服务器

### 错误2: "CORS policy"
**原因：** CORS配置问题
**解决：** 后端已配置CORS，确保两个服务器都在运行

### 错误3: "Cannot find module 'express'"
**原因：** 后端依赖未安装
**解决：**
```bash
cd backend
npm install
```

### 错误4: "Cannot find module 'vue'"
**原因：** 前端依赖未安装
**解决：**
```bash
cd frontend
npm install
```

### 错误5: "EADDRINUSE: port 3000 already in use"
**原因：** 端口被占用
**解决：**
```bash
# 查找占用进程
lsof -i :3000

# 终止进程（替换PID）
kill -9 <PID>
```

---

## ✅ 验证一切正常

运行以下检查列表：

```bash
# 1. 检查后端健康
curl http://localhost:3000/health
# 应该返回: {"status":"ok"...}

# 2. 检查前端可访问
curl -I http://localhost:5173
# 应该返回: HTTP/1.1 200 OK

# 3. 测试注册API（用唯一邮箱）
curl -X POST http://localhost:3000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test'$(date +%s)'@example.com","password":"123456"}'
# 应该返回: {"message":"注册成功！请登录"...}
```

---

## 📋 完整启动检查清单

- [ ] 后端服务器运行在端口 3000
- [ ] 前端服务器运行在端口 5173
- [ ] 可以访问 http://localhost:5173
- [ ] 后端健康检查返回正常
- [ ] 没有控制台错误
- [ ] 两个终端都保持打开状态

---

## 🆘 还是不行？

### 方法1: 完全重置

```bash
# 停止所有服务
killall node

# 清理并重新安装
cd backend && rm -rf node_modules && npm install
cd ../frontend && rm -rf node_modules && npm install

# 重新启动
# 终端1:
cd backend && node index.js

# 终端2:
cd frontend && npm run dev
```

### 方法2: 检查环境变量

确保 `.env` 文件存在且包含：
```env
VITE_SUPABASE_URL=https://oncbqpjudupmgesbpbrc.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...
```

### 方法3: 查看日志

**后端日志：**
- 查看终端输出
- 查找任何错误消息

**前端日志：**
- 打开浏览器开发者工具 (F12)
- 查看 Console 标签
- 查看 Network 标签中的失败请求

---

## 💡 预防措施

**每次使用前：**
1. 确保两个服务器都在运行
2. 检查没有端口冲突
3. 保持终端窗口打开

**最佳实践：**
- 使用提供的启动脚本
- 不要关闭服务器终端
- 开发时保持浏览器控制台打开

---

## 📞 获取帮助

如果以上方法都不起作用：

1. 检查是否有错误日志
2. 确认 Node.js 版本 >= 18
3. 确认网络连接正常
4. 尝试重启电脑

---

**最后更新：** 2025年11月26日