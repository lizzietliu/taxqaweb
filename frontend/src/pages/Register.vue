<template>
  <div class="container">
    <div class="card">
      <h1>中国税务政策Q&A系统</h1>
      <h2>创建新账户</h2>

      <form @submit.prevent="handleRegister">
        <div class="field">
          <label>邮箱 *</label>
          <input v-model="form.email" type="email" required />
        </div>

        <div class="field">
          <label>姓名</label>
          <input v-model="form.fullName" type="text" />
        </div>

        <div class="field">
          <label>公司名称</label>
          <input v-model="form.companyName" type="text" />
        </div>

        <div class="field">
          <label>密码 * (至少6位)</label>
          <input v-model="form.password" type="password" required minlength="6" />
        </div>

        <div v-if="error" class="error">{{ error }}</div>
        <div v-if="success" class="success">注册成功！正在跳转...</div>

        <button type="submit" :disabled="loading">
          {{ loading ? '注册中...' : '创建账户' }}
        </button>
      </form>

      <p class="link">
        已有账户？<router-link to="/login">立即登录</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { auth } from '../utils/api';

const router = useRouter();
const loading = ref(false);
const error = ref('');
const success = ref(false);

const form = ref({
  email: '',
  fullName: '',
  companyName: '',
  password: '',
});

const handleRegister = async () => {
  loading.value = true;
  error.value = '';

  try {
    await auth.register(form.value);
    success.value = true;
    setTimeout(() => router.push('/login'), 1500);
  } catch (err) {
    console.error('注册错误:', err);
    error.value = err.message || '注册失败';
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.card {
  background: white;
  padding: 40px;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
  width: 100%;
  max-width: 450px;
}

h1 {
  font-size: 20px;
  text-align: center;
  margin-bottom: 10px;
  color: #333;
}

h2 {
  font-size: 18px;
  text-align: center;
  margin-bottom: 30px;
  color: #666;
}

.field {
  margin-bottom: 20px;
}

label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: #333;
}

input {
  width: 100%;
  padding: 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
}

input:focus {
  outline: none;
  border-color: #667eea;
}

button {
  width: 100%;
  padding: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
}

button:disabled {
  opacity: 0.6;
}

.error {
  background: #fee;
  color: #c33;
  padding: 10px;
  border-radius: 6px;
  margin-bottom: 15px;
}

.success {
  background: #efe;
  color: #3c3;
  padding: 10px;
  border-radius: 6px;
  margin-bottom: 15px;
}

.link {
  text-align: center;
  margin-top: 20px;
  color: #666;
}

.link a {
  color: #667eea;
  text-decoration: none;
  font-weight: 600;
}
</style>