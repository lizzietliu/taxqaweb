# 🔍 "fetch failed" 诊断指南

## 当前状态 ✅

两个服务器都在运行：
- ✅ 后端: http://localhost:3000 (PID: 268)
- ✅ 前端: http://localhost:5173 (PID: 283)
- ✅ 注册API测试通过

## 如果浏览器仍显示 "fetch failed"

### 第1步：打开浏览器开发者工具

1. 打开 http://localhost:5173
2. 按 **F12** 打开开发者工具
3. 点击 **Network** (网络) 标签
4. 点击 **Console** (控制台) 标签也打开

### 第2步：尝试注册

1. 点击"立即注册"
2. 填写邮箱和密码
3. 点击"创建账户"
4. **观察 Network 标签**

### 第3步：检查请求详情

在 Network 标签中查找 `register` 请求，检查：

#### 场景A：没有看到任何 register 请求
**原因：** 前端代码有语法错误或Vue组件没加载
**解决：**
```bash
# 查看前端日志
tail -50 /tmp/frontend-e2e.log

# 查看控制台错误（浏览器开发者工具 Console 标签）
```

#### 场景B：看到请求但状态是 (failed) 或红色
**点击该请求，查看详情：**

**如果显示 "CORS error"：**
```bash
# 后端应该已经配置了CORS，检查后端日志
tail -20 /tmp/backend-e2e.log
```

**如果显示 "ERR_CONNECTION_REFUSED"：**
```bash
# 后端没有运行，重启后端
cd backend
node index.js
```

**如果显示 "404 Not Found"：**
- **Request URL** 应该是: `http://localhost:5173/api/auth/register`
- 如果不是，说明前端代码路径错误

#### 场景C：请求成功但前端显示错误
**在 Console 标签查看错误信息**

### 第4步：验证请求路径

在 Network 标签中，点击 `register` 请求：

**正确的请求应该是：**
```
Request URL: http://localhost:5173/api/auth/register
Request Method: POST
Status Code: 200 OK (如果成功)
```

**如果 Request URL 不对：**
- 应该是 `http://localhost:5173/api/auth/register`
- 不应该是 `http://localhost:5173/auth/register` (缺少 /api)
- 不应该是 `http://localhost:3000/...` (应该通过代理)

### 第5步：检查响应

点击 Network 中的 register 请求，查看 **Response** 标签：

**成功的响应应该是：**
```json
{
  "message": "注册成功！请登录",
  "user": {
    "id": "...",
    "email": "..."
  }
}
```

**如果看到错误：**
- 复制完整的错误信息
- 查看 Console 标签的错误

## 常见问题诊断

### 问题1：请求 URL 是 /auth/register 而不是 /api/auth/register

**原因：** api.js 配置错误

**检查：** `frontend/src/utils/api.js`
```javascript
// 应该是这样
const api = axios.create({ baseURL: '/api' });
auth.register: (data) => api.post('/auth/register', data)

// 不应该是
register: (data) => axios.post('/api/auth/register', data)
```

### 问题2：Vite 代理不工作

**检查：** `frontend/vite.config.js`
```javascript
server: {
  proxy: {
    '/api': {
      target: 'http://localhost:3000',
      changeOrigin: true,
    },
  },
}
```

**重启前端：**
```bash
# 停止前端
kill 283

# 重新启动
cd frontend
npm run dev
```

### 问题3：后端没有收到请求

**检查后端日志：**
```bash
tail -f /tmp/backend-e2e.log
```

然后在浏览器重新尝试注册，看是否有日志输出。

## 请收集这些信息

如果问题仍然存在，请提供：

1. **浏览器 Console 标签的错误** (红色文字)
2. **Network 标签中 register 请求的详情**：
   - Request URL
   - Status Code
   - Response (响应内容)
3. **后端日志**：
   ```bash
   tail -50 /tmp/backend-e2e.log
   ```
4. **前端日志**：
   ```bash
   tail -50 /tmp/frontend-e2e.log
   ```

## 快速验证脚本

运行此命令验证配置：

```bash
cd /tmp/cc-agent/60680109/project

echo "=== 验证后端 ==="
curl -s http://localhost:3000/health

echo ""
echo "=== 验证注册API ==="
curl -s -X POST http://localhost:3000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"verify@test.com","password":"test123456"}'

echo ""
echo "=== 验证前端 ==="
curl -s -I http://localhost:5173 | head -1

echo ""
echo "=== 检查前端配置 ==="
grep -A 3 "baseURL" frontend/src/utils/api.js
grep -A 5 "register:" frontend/src/utils/api.js
```

## 终极测试

直接在浏览器 Console 中运行：

```javascript
// 在 http://localhost:5173 的浏览器控制台执行
const api = axios.create({ baseURL: '/api' });
api.post('/auth/register', {
  email: 'consoletest@test.com',
  password: 'test123456'
})
.then(res => console.log('SUCCESS:', res.data))
.catch(err => console.error('ERROR:', err.message, err));
```

这会告诉我们 api 实例是否正确配置。
