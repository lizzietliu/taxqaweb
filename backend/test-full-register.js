import { createClient } from '@supabase/supabase-js';

const supabaseUrl = 'https://oncbqpjudupmgesbpbrc.supabase.co';
const supabaseAnonKey = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9uY2JxcGp1ZHVwbWdlc2JwYnJjIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjQwNDA5ODgsImV4cCI6MjA3OTYxNjk4OH0.ea3fl90iEmYNHwGAcBG8sxr-nc1DNsvw-gY1egDoaCo';

const supabase = createClient(supabaseUrl, supabaseAnonKey);

async function testFullRegistration() {
  console.log('🧪 测试完整注册流程...\n');
  
  const testEmail = 'test' + Date.now() + '@example.com';
  const testPassword = '123456789';
  const fullName = '测试用户';
  const companyName = '测试公司';
  
  console.log('📝 第1步: 创建认证账户...');
  const { data: authData, error: authError } = await supabase.auth.signUp({
    email: testEmail,
    password: testPassword,
  });
  
  if (authError) {
    console.error('❌ 认证失败:', authError.message);
    return;
  }
  
  console.log('✅ 认证账户创建成功');
  console.log('   用户ID:', authData.user.id);
  console.log('   邮箱:', authData.user.email);
  
  const userId = authData.user.id;
  const session = authData.session;
  
  // 使用session token进行后续操作
  const authenticatedClient = createClient(supabaseUrl, supabaseAnonKey, {
    global: {
      headers: {
        Authorization: `Bearer ${session.access_token}`
      }
    }
  });
  
  console.log('\n📝 第2步: 创建用户资料...');
  const { error: profileError } = await authenticatedClient
    .from('user_profiles')
    .insert({
      id: userId,
      email: testEmail,
      full_name: fullName,
      company_name: companyName,
    });
  
  if (profileError) {
    console.error('❌ 用户资料创建失败:', profileError.message);
  } else {
    console.log('✅ 用户资料创建成功');
  }
  
  console.log('\n📝 第3步: 创建订阅记录...');
  const { error: subscriptionError } = await authenticatedClient
    .from('user_subscriptions')
    .insert({
      user_id: userId,
      subscription_tier: 'free',
    });
  
  if (subscriptionError) {
    console.error('❌ 订阅记录创建失败:', subscriptionError.message);
  } else {
    console.log('✅ 订阅记录创建成功');
  }
  
  console.log('\n📝 第4步: 创建使用追踪记录...');
  const { error: usageError } = await authenticatedClient
    .from('usage_tracking')
    .insert({
      user_id: userId,
      query_count_month: 0,
      query_count_today: 0,
    });
  
  if (usageError) {
    console.error('❌ 使用追踪创建失败:', usageError.message);
  } else {
    console.log('✅ 使用追踪创建成功');
  }
  
  console.log('\n🎉 注册流程测试完成！');
  console.log('📧 测试账户:', testEmail);
  console.log('🔑 密码:', testPassword);
}

testFullRegistration();
