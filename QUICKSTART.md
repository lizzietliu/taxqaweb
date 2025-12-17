# 🚀 5分钟快速开始

## ⚡ 最重要的事

**如果注册显示 "fetch failed"，原因是后端没有运行！**

---

## ✅ 正确启动步骤

### 步骤1：安装依赖

```bash
# 安装后端依赖
cd backend
npm install

# 安装前端依赖  
cd ../frontend
npm install
```

### 步骤2：启动后端（必须先做！）

**打开第一个终端**：

```bash
cd backend
node index.js
```

**等待看到：**
```
🚀 后端服务器运行在端口 3000
```

⚠️ **保持此终端打开，不要关闭！**

### 步骤3：启动前端

**打开第二个终端**：

```bash
cd frontend
npm run dev
```

**等待看到：**
```
Local: http://localhost:5173/
```

### 步骤4：访问应用

浏览器打开：http://localhost:5173

---

## 🧪 测试注册

1. 点击"立即注册"
2. 填写邮箱和密码（至少6位）
3. 点击"创建账户"
4. 应该看到"注册成功！"

---

## ❌ 故障排查

### "fetch failed" 错误

```bash
# 检查后端是否运行
curl http://localhost:3000/health
```

如果显示 "Connection refused" → **后端没有运行！**

解决：回到步骤2，启动后端

---

## 🎯 关键要点

⭐ 必须先启动后端，再启动前端
⭐ 保持两个终端都打开
⭐ 后端端口：3000
⭐ 前端端口：5173

---

完整文档：START_HERE.md | TROUBLESHOOTING.md
