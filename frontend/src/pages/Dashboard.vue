<template>
  <div class="dashboard">
    <nav class="navbar">
      <h1>中国税务政策Q&A系统</h1>
      <button @click="logout" class="logout">登出</button>
    </nav>

    <div class="content">
      <div class="welcome">
        <h2>欢迎，{{ profile?.full_name || profile?.email }}</h2>
        <p>智能税务政策问答助手</p>
      </div>

      <div class="stats">
        <div class="stat">
          <div class="label">订阅等级</div>
          <div class="value">{{ subscription?.subscription_tier === 'premium' ? '高级' : '免费' }}</div>
        </div>
        <div class="stat">
          <div class="label">今日提问</div>
          <div class="value">{{ usage?.query_count_today || 0 }}/5</div>
        </div>
        <div class="stat">
          <div class="label">本月提问</div>
          <div class="value">{{ usage?.query_count_month || 0 }}</div>
        </div>
      </div>

      <button @click="$router.push('/chat')" class="cta">开始提问</button>

      <div class="info">
        <h3>系统功能</h3>
        <ul>
          <li>✓ AI驱动的中文税务政策问答</li>
          <li>✓ 实时更新的官方政策数据库</li>
          <li>✓ 免费版每天5次提问</li>
          <li>✓ 高级版无限提问</li>
        </ul>
      </div>

      <div class="disclaimer">
        <strong>免责声明：</strong>本系统为AI参考工具，复杂税务问题请咨询专业人士。
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { supabase } from '../utils/api';

const router = useRouter();
const profile = ref(null);
const subscription = ref(null);
const usage = ref(null);

onMounted(async () => {
  try {
    const { data: { user } } = await supabase.auth.getUser();
    if (!user) {
      router.push('/login');
      return;
    }

    const { data: profileData } = await supabase
      .from('user_profiles')
      .select('*')
      .eq('id', user.id)
      .maybeSingle();

    profile.value = profileData;

    const { data: subscriptionData } = await supabase
      .from('user_subscriptions')
      .select('*')
      .eq('user_id', user.id)
      .maybeSingle();

    subscription.value = subscriptionData;

    usage.value = { query_count_today: 0, query_count_month: 0 };
  } catch (err) {
    console.error(err);
  }
});

const logout = async () => {
  await supabase.auth.signOut();
  router.push('/login');
};
</script>

<style scoped>
.dashboard {
  min-height: 100vh;
}

.navbar {
  background: white;
  padding: 20px 40px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.navbar h1 {
  font-size: 20px;
  color: #333;
}

.logout {
  padding: 8px 20px;
  background: #e74c3c;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}

.content {
  max-width: 800px;
  margin: 40px auto;
  padding: 0 20px;
}

.welcome {
  background: white;
  padding: 30px;
  border-radius: 12px;
  margin-bottom: 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.welcome h2 {
  margin-bottom: 10px;
  color: #333;
}

.welcome p {
  color: #666;
}

.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.stat {
  background: white;
  padding: 25px;
  border-radius: 12px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.label {
  color: #666;
  margin-bottom: 10px;
}

.value {
  font-size: 28px;
  font-weight: 600;
  color: #667eea;
}

.cta {
  width: 100%;
  padding: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 12px;
  font-size: 18px;
  font-weight: 600;
  cursor: pointer;
  margin-bottom: 30px;
}

.info {
  background: white;
  padding: 25px;
  border-radius: 12px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.info h3 {
  margin-bottom: 15px;
  color: #333;
}

.info ul {
  list-style: none;
  color: #666;
  line-height: 2;
}

.disclaimer {
  background: #fff3cd;
  border: 1px solid #ffc107;
  padding: 15px;
  border-radius: 8px;
  color: #856404;
}
</style>