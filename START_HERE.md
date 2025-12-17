# 🚀 开始使用 - 必读！

## ⚠️ 重要：解决 "fetch failed" 错误

如果注册时显示 **"fetch failed"** 错误，这是因为**后端服务器没有运行**。

---

## ✅ 正确的启动步骤

### 第1步：启动后端（必须先做）

**打开第一个终端窗口**，运行：

```bash
cd backend
node index.js
```

**等待看到这个消息：**
```
🚀 后端服务器运行在端口 3000
📊 数据库: https://oncbqpjudupmgesbpbrc.supabase.co
```

**⚠️ 保持这个终端打开！不要关闭！**

---

### 第2步：启动前端

**打开第二个终端窗口**（保持第一个打开），运行：

```bash
cd frontend
npm run dev
```

**等待看到：**
```
Local: http://localhost:5173/
```

---

### 第3步：访问应用

在浏览器打开：**http://localhost:5173**

---

## 🧪 测试注册

1. 点击"立即注册"
2. 填写信息：
   - **邮箱**：test@example.com（或任意邮箱）
   - **密码**：123456（至少6位）
   - **姓名**：张三（可选）
   - **公司**：测试公司（可选）
3. 点击"创建账户"
4. 应该看到 **"注册成功！正在跳转..."**
5. 使用刚才的账号登录

---

## ❌ 如果还是显示 "fetch failed"

### 快速检查：

1. **后端是否在运行？**
   ```bash
   curl http://localhost:3000/health
   ```
   应该返回：`{"status":"ok"...}`

2. **如果返回 "Connection refused"：**
   - 后端没有运行！
   - 回到第1步，启动后端

3. **如果依赖缺失：**
   ```bash
   cd backend && npm install
   cd ../frontend && npm install
   ```

---

## 📋 快速启动脚本

也可以使用提供的脚本：

```bash
# 终端1：启动后端
./start-backend.sh

# 终端2：启动前端
./start-frontend.sh
```

---

## 🎯 关键要点

1. ⭐ **必须先启动后端**
2. ⭐ **保持两个终端都打开**
3. ⭐ **后端在3000端口，前端在5173端口**
4. ⭐ **不要关闭服务器终端**

---

## 📚 完整文档

- `TROUBLESHOOTING.md` - 详细故障排除
- `QUICKSTART.md` - 快速开始指南
- `README.md` - 项目概览

---

**现在开始使用吧！**🎉
