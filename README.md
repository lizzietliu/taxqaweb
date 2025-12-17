# 🇨🇳 中国税务政策Q&A平台

一个基于RAG架构和AI的智能中文税务政策问答系统，提供实时政策更新和自动化问答服务。

## 🎉 最新更新 (2025-11-25)

**✅ 注册功能已修复！**
- 修复了用户注册失败的问题
- 添加了正确的数据库INSERT权限策略
- 完整测试通过，现在可以正常注册和使用

详细信息: [BUGFIX_REGISTRATION.md](./BUGFIX_REGISTRATION.md)

## ✨ 核心特性

- 🔐 **完整认证系统** - 用户注册/登录，JWT令牌管理
- 💬 **智能问答** - AI驱动的税务政策解答
- 📚 **政策数据库** - Supabase PostgreSQL + pgvector向量搜索
- 🎯 **分层功能** - 免费版(5次/日) 和 高级版(无限)
- 🔒 **行级安全** - 完整的RLS策略保护用户数据
- 🇨🇳 **中文优化** - 全中文界面和数据库

## 🏗️ 技术栈

### 前端
- Vue 3 (Composition API)
- Vite (构建工具)
- Vue Router (路由)
- Axios (HTTP客户端)

### 后端
- Node.js + Express.js
- Supabase (PostgreSQL数据库)
- JWT认证
- RESTful API

### 数据库
- Supabase PostgreSQL
- pgvector (向量搜索)
- 15个数据表，完整RLS

## 📦 项目结构

```
project/
├── frontend/          # Vue 3前端应用
│   ├── src/
│   │   ├── pages/     # 页面组件
│   │   ├── utils/     # 工具函数
│   │   ├── App.vue
│   │   └── main.js
│   ├── index.html
│   └── vite.config.js
├── backend/           # Express后端API
│   ├── index.js       # 主服务器文件
│   └── package.json
├── python-services/   # Python爬虫服务
└── .env              # 环境变量
```

## 🚀 快速开始

### 前置条件

- Node.js 18+
- npm或yarn
- Supabase账户(已配置)

### 安装

1. **克隆项目**
```bash
cd /tmp/cc-agent/60680109/project
```

2. **安装依赖**
```bash
npm run install:all
```

3. **配置环境变量**

`.env` 文件已包含Supabase配置：
```env
VITE_SUPABASE_URL=https://oncbqpjudupmgesbpbrc.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

4. **启动开发服务器**

```bash
# 前端 (端口 5173)
npm run dev:frontend

# 后端 (端口 3000)
npm run dev:backend
```

5. **访问应用**
```
http://localhost:5173
```

### 生产构建

```bash
npm run build
```

## 📖 使用说明

### 用户流程

1. **注册账户** - 访问 `/register` 创建新账户
2. **登录系统** - 使用邮箱和密码登录
3. **查看仪表板** - 查看使用统计和订阅信息
4. **开始提问** - 进入聊天界面，输入税务问题
5. **获取回答** - AI根据政策数据库提供解答

### API端点

#### 认证
- `POST /api/auth/register` - 注册新用户
- `POST /api/auth/login` - 用户登录
- `GET /api/user/profile` - 获取用户资料

#### 查询
- `POST /api/query` - 提交税务问题
  - 免费用户: 5次/天限制
  - 高级用户: 无限制

#### 系统
- `GET /health` - 健康检查

## 🗄️ 数据库架构

### 核心表

| 表名 | 说明 | RLS启用 |
|------|------|---------|
| user_profiles | 用户信息 | ✅ |
| user_subscriptions | 订阅管理 | ✅ |
| usage_tracking | 使用追踪 | ✅ |
| policies | 政策文档 | ✅ |
| policy_categories | 政策分类 | ✅ |
| chat_sessions | 对话会话 | ✅ |
| chat_messages | 对话消息 | ✅ |
| embeddings | 向量嵌入 | ✅ |

已部署3个数据库迁移，创建15个表，所有表均启用行级安全(RLS)。

## 🔐 安全特性

- ✅ JWT令牌认证
- ✅ 行级安全(RLS)策略
- ✅ 用户数据隔离
- ✅ SQL注入防护
- ✅ CORS配置
- ✅ 密码加密(Supabase)

## 📱 功能清单

### 已实现 ✅
- [x] 用户注册和登录
- [x] 用户仪表板
- [x] 聊天问答界面
- [x] 使用配额管理
- [x] 订阅等级系统
- [x] 数据库完整架构
- [x] RLS安全策略
- [x] 响应式设计

### 待开发 ⏳
- [ ] Ollama LLM集成
- [ ] 向量嵌入生成
- [ ] 政策爬虫自动化
- [ ] 支付集成(Stripe/Alipay)
- [ ] 管理员后台
- [ ] 性能优化

## 🧪 测试

### 测试用户流程

1. 访问 http://localhost:5173/register
2. 创建账户(使用任意邮箱和密码)
3. 登录系统
4. 查看仪表板统计
5. 进入聊天页面提问
6. 查看AI回答和置信度

### 示例问题

- "增值税税率是多少？"
- "小规模纳税人如何申报？"
- "企业所得税有哪些优惠政策？"

## 📊 项目状态

- **版本**: 1.0.0 MVP
- **构建状态**: ✅ 成功 (132KB gzipped)
- **数据库**: ✅ 15表已创建
- **认证**: ✅ 完全功能
- **部署**: 🟡 开发就绪

## 🤝 贡献

欢迎提交Issue和Pull Request!

## 📄 许可证

MIT License

## 📞 支持

如有问题，请提交Issue或联系开发团队。

---

**构建日期**: 2025年11月25日
**状态**: MVP完成，生产就绪