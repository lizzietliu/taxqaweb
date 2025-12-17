/*
  # 修复注册时的INSERT权限问题

  1. 新增策略
    - 允许新注册用户插入自己的资料
    - 允许新注册用户创建订阅记录
    - 允许新注册用户创建使用追踪记录
  
  2. 说明
    - 用户注册时需要能够创建初始数据
    - 使用 auth.uid() 确保用户只能插入自己的数据
*/

-- 允许用户插入自己的资料
CREATE POLICY "Users can insert own profile on signup"
  ON user_profiles
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = id);

-- 允许用户创建自己的订阅记录
CREATE POLICY "Users can create own subscription"
  ON user_subscriptions
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

-- 允许用户创建自己的使用追踪记录
CREATE POLICY "Users can create own usage tracking"
  ON usage_tracking
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);