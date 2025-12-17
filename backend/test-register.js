import { createClient } from '@supabase/supabase-js';

const supabaseUrl = 'https://oncbqpjudupmgesbpbrc.supabase.co';
const supabaseAnonKey = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9uY2JxcGp1ZHVwbWdlc2JwYnJjIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjQwNDA5ODgsImV4cCI6MjA3OTYxNjk4OH0.ea3fl90iEmYNHwGAcBG8sxr-nc1DNsvw-gY1egDoaCo';

const supabase = createClient(supabaseUrl, supabaseAnonKey);

async function testRegister() {
  console.log('测试Supabase注册...');
  
  const testEmail = 'test' + Date.now() + '@example.com';
  const testPassword = '123456789';
  
  const { data, error } = await supabase.auth.signUp({
    email: testEmail,
    password: testPassword,
  });
  
  if (error) {
    console.error('❌ 注册失败:', error.message);
    console.error('错误详情:', error);
  } else {
    console.log('✅ 注册成功!');
    console.log('用户ID:', data.user?.id);
    console.log('邮箱:', data.user?.email);
  }
}

testRegister();
