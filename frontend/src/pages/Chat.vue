<template>
  <div class="chat">
    <nav class="navbar">
      <button @click="$router.push('/dashboard')" class="back">← 返回</button>
      <h1>税务政策问答</h1>
      <div></div>
    </nav>

    <div class="messages" ref="messagesEl">
      <div v-for="msg in messages" :key="msg.id" :class="['message', msg.type]">
        <div v-if="msg.type === 'user'" class="user-msg">
          {{ msg.content }}
        </div>
        <div v-else class="ai-msg">
          <div class="text">{{ msg.content }}</div>
          <div v-if="msg.confidence" class="confidence">置信度: {{ msg.confidence }}%</div>
        </div>
      </div>

      <div v-if="loading" class="loading">
        <span></span><span></span><span></span>
      </div>
    </div>

    <div class="input-area">
      <input
        v-model="question"
        @keyup.enter="askQuestion"
        placeholder="请输入您的税务问题..."
        :disabled="loading"
      />
      <button @click="askQuestion" :disabled="loading || !question.trim()">
        发送
      </button>
    </div>

    <div class="disclaimer">
      提示: 这是AI参考工具。复杂税务问题请咨询专业人士。
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue';
import { supabase } from '../utils/api';

const messages = ref([]);
const question = ref('');
const loading = ref(false);
const messagesEl = ref(null);

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesEl.value) {
      messagesEl.value.scrollTop = messagesEl.value.scrollHeight;
    }
  });
};

const currentSessionId = ref(null);

const askQuestion = async () => {
  if (!question.value.trim()) return;

  const userMsg = {
    id: Date.now(),
    type: 'user',
    content: question.value,
  };

  messages.value.push(userMsg);
  const q = question.value;
  question.value = '';
  loading.value = true;
  scrollToBottom();

  try {
    const { data: { session } } = await supabase.auth.getSession();
    if (!session) {
      throw new Error('未登录，请先登录');
    }

    const apiUrl = `${import.meta.env.VITE_SUPABASE_URL}/functions/v1/tax-qa`;

    const response = await fetch(apiUrl, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${session.access_token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        question: q,
        sessionId: currentSessionId.value,
      }),
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.error || '请求失败');
    }

    if (result.success) {
      currentSessionId.value = result.data.sessionId;

      messages.value.push({
        id: Date.now(),
        type: 'ai',
        content: result.data.response,
        confidence: result.data.confidence,
        isPremium: result.data.isPremium,
      });
    } else {
      throw new Error(result.error || '未知错误');
    }
  } catch (err) {
    console.error('提问错误:', err);
    messages.value.push({
      id: Date.now(),
      type: 'ai',
      content: err.message || '发生错误，请重试',
    });
  } finally {
    loading.value = false;
    scrollToBottom();
  }
};
</script>

<style scoped>
.chat {
  display: flex;
  flex-direction: column;
  height: 100vh;
}

.navbar {
  background: white;
  padding: 15px 25px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.navbar h1 {
  font-size: 18px;
  color: #333;
}

.back {
  padding: 6px 12px;
  background: #f5f5f5;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.message {
  display: flex;
}

.message.user {
  justify-content: flex-end;
}

.user-msg {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 12px 16px;
  border-radius: 16px;
  max-width: 70%;
}

.ai-msg {
  background: white;
  padding: 12px 16px;
  border-radius: 12px;
  max-width: 70%;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.text {
  white-space: pre-wrap;
  line-height: 1.6;
  color: #333;
}

.confidence {
  margin-top: 8px;
  font-size: 12px;
  color: #999;
}

.loading {
  display: flex;
  gap: 6px;
  padding: 15px;
}

.loading span {
  width: 8px;
  height: 8px;
  background: #667eea;
  border-radius: 50%;
  animation: bounce 1.4s infinite;
}

.loading span:nth-child(2) {
  animation-delay: 0.2s;
}

.loading span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes bounce {
  0%, 80%, 100% {
    opacity: 0.3;
    transform: translateY(0);
  }
  40% {
    opacity: 1;
    transform: translateY(-10px);
  }
}

.input-area {
  display: flex;
  gap: 10px;
  padding: 20px;
  background: white;
  border-top: 1px solid #ddd;
}

input {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid #ddd;
  border-radius: 24px;
  font-size: 14px;
}

input:focus {
  outline: none;
  border-color: #667eea;
}

button {
  padding: 12px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 24px;
  cursor: pointer;
  font-weight: 600;
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.disclaimer {
  background: #fffbea;
  padding: 10px 20px;
  text-align: center;
  font-size: 12px;
  color: #8f7900;
  border-top: 1px solid #ffe566;
}
</style>