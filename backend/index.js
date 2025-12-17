import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';
import { createClient } from '@supabase/supabase-js';
const axios = require('axios');

dotenv.config({ path: '../.env' });

const AI_ENGINE_URL = process.env.AI_ENGINE_URL || 'http://localhost:8000';
const app = express();
const PORT = process.env.PORT || 3000;

const supabaseUrl = process.env.VITE_SUPABASE_URL;
const supabaseAnonKey = process.env.VITE_SUPABASE_ANON_KEY;

const supabase = createClient(supabaseUrl, supabaseAnonKey);

app.use(cors());
app.use(express.json());

app.get('/', (req, res) => {
  res.json({
    status: 'running',
    message: '中国税务政策Q&A系统后端API',
    endpoints: {
      health: 'GET /health',
      register: 'POST /api/auth/register',
      login: 'POST /api/auth/login',
      profile: 'GET /api/user/profile',
      query: 'POST /api/query'
    }
  });
});

app.get('/health', (req, res) => {
  res.json({ status: 'ok', message: '中国税务政策Q&A系统运行正常' });
});

app.post('/api/auth/register', async (req, res) => {
  try {
    console.log('收到注册请求 Body:', JSON.stringify(req.body));
    console.log('Content-Type:', req.headers['content-type']);
    const { email, password, fullName, companyName } = req.body;

    if (!email || !password) {
      console.log('验证失败 - email:', email, 'password:', password ? '有' : '无');
      return res.status(400).json({
        error: '请提供邮箱和密码',
        debug: { receivedEmail: !!email, receivedPassword: !!password, body: req.body }
      });
    }

    const { data: authData, error: authError } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: {
          full_name: fullName,
          company_name: companyName,
        }
      }
    });

    if (authError) {
      console.error('注册错误:', authError);
      return res.status(400).json({ error: authError.message });
    }

    if (!authData.user || !authData.session) {
      return res.status(400).json({ error: '注册失败，请重试' });
    }

    const userId = authData.user.id;
    const accessToken = authData.session.access_token;

    // 使用用户的access token创建认证客户端
    const authenticatedClient = createClient(supabaseUrl, supabaseAnonKey, {
      global: {
        headers: {
          Authorization: `Bearer ${accessToken}`
        }
      }
    });

    const { error: profileError } = await authenticatedClient
      .from('user_profiles')
      .insert({
        id: userId,
        email,
        full_name: fullName || '',
        company_name: companyName || '',
      });

    if (profileError) {
      console.error('创建用户资料错误:', profileError);
      return res.status(500).json({ error: '创建用户资料失败: ' + profileError.message });
    }

    const { error: subscriptionError } = await authenticatedClient
      .from('user_subscriptions')
      .insert({
        user_id: userId,
        subscription_tier: 'free',
      });

    if (subscriptionError) {
      console.error('创建订阅错误:', subscriptionError);
      return res.status(500).json({ error: '创建订阅失败: ' + subscriptionError.message });
    }

    const { error: usageError } = await authenticatedClient
      .from('usage_tracking')
      .insert({
        user_id: userId,
        query_count_month: 0,
        query_count_today: 0,
      });

    if (usageError) {
      console.error('创建使用追踪错误:', usageError);
      return res.status(500).json({ error: '创建使用追踪失败: ' + usageError.message });
    }

    res.json({
      message: '注册成功！请登录',
      user: {
        id: authData.user.id,
        email: authData.user.email
      }
    });
  } catch (error) {
    console.error('注册异常:', error);
    res.status(500).json({ error: '服务器错误: ' + error.message });
  }
});

app.post('/api/auth/login', async (req, res) => {
  try {
    const { email, password } = req.body;

    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (error) return res.status(401).json({ error: error.message });

    res.json({ session: data.session, user: data.user });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/user/profile', async (req, res) => {
  try {
    const token = req.headers.authorization?.split(' ')[1];
    const { data: { user } } = await supabase.auth.getUser(token);

    const { data: profile } = await supabase
      .from('user_profiles')
      .select('*')
      .eq('id', user.id)
      .single();

    const { data: subscription } = await supabase
      .from('user_subscriptions')
      .select('*')
      .eq('user_id', user.id)
      .single();

    const { data: usage } = await supabase
      .from('usage_tracking')
      .select('*')
      .eq('user_id', user.id)
      .single();

    res.json({ profile, subscription, usage });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/api/query', authenticateToken, async (req, res) => {
  const userId = req.user.id; // 从JWT认证中间件获取用户ID
  const { question, conversationId } = req.body; // 从前端获取问题

  // 1. 参数基础验证
  if (!question || question.trim().length === 0) {
    return res.status(400).json({ 
      success: false, 
      error: '问题内容不能为空。' 
    });
  }

  // 2. (可选但推荐) 检查用户当日提问配额
  // 根据你的数据库设计，查询 usage_tracking 表
  // 这里是一个示例逻辑，你需要根据你的表结构调整SQL
  try {
    const { data: usageData, error: usageError } = await supabase
      .from('usage_tracking')
      .select('count')
      .eq('user_id', userId)
      .gte('created_at', new Date().toISOString().split('T')[0]) // 今天
      .single();

    const maxQueries = 5; // 免费用户配额，可以从订阅表读取
    if (!usageError && usageData && usageData.count >= maxQueries) {
      return res.status(403).json({
        success: false,
        error: `今日免费提问次数（${maxQueries}次）已用完。请升级套餐或明日再来。`
      });
    }
  } catch (err) {
    console.error('检查用户配额时出错:', err);
    // 这里可以选择让流程继续，或者严格一点直接返回错误
  }

  // 3. 调用Python AI服务获取答案
  try {
    const aiResponse = await axios.post(`${AI_ENGINE_URL}/query`, {
      question: question.trim(),
      user_id: userId,
      conversation_id: conversationId || null // 传递会话ID以支持多轮对话
    }, {
      timeout: 30000 // 设置30秒超时，处理复杂问题可能需要较长时间
    });

    // 4. (可选) 成功获取AI答案后，记录本次使用
    // 更新 usage_tracking 表，计数+1
    // 以及将问答记录存入 chat_sessions 和 chat_messages 表

    // 5. 将AI服务的响应格式适配并返回给前端
    res.json({
      success: true,
      data: {
        answer: aiResponse.data.answer,
        sources: aiResponse.data.sources || [], // 政策依据
        confidence: aiResponse.data.confidence,
        // 保持与前端Chat.vue期望的字段兼容
        id: new Date().getTime(), // 临时ID，或使用数据库插入后的真实ID
        createdAt: new Date().toISOString(),
        conversationId: conversationId
      }
    });

  } catch (error) {
    console.error('调用AI引擎服务失败:', error.message);

    // 更精细的错误处理
    let statusCode = 500;
    let userMessage = '智能问答服务暂时不可用，请稍后再试。';

    if (error.code === 'ECONNREFUSED') {
      userMessage = 'AI计算引擎未启动。请确保Python服务已在运行。';
    } else if (error.code === 'ECONNABORTED' || error.response?.status === 504) {
      userMessage = '请求超时，问题可能过于复杂，请简化后重试。';
    } else if (error.response?.status === 503) {
      userMessage = 'AI引擎正在初始化，请等待几秒钟后刷新。';
    } else if (error.response?.data?.detail) {
      // 传递Python服务返回的具体错误
      userMessage = `AI处理出错: ${error.response.data.detail}`;
    }

    res.status(statusCode).json({ 
      success: false, 
      error: userMessage 
    });
  }
});