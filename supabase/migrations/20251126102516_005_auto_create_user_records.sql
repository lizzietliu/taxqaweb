/*
  # Auto-create user records on signup

  1. Changes
    - Drop existing INSERT policies for user_profiles and user_subscriptions
    - Create database trigger to automatically create user_profiles and user_subscriptions when auth.users is created
    - Users no longer need permission to insert their own records
  
  2. Security
    - Records are created server-side via trigger, bypassing RLS
    - Users can only SELECT their own records
    - Service role retains full access
*/

-- Drop existing INSERT policies
DROP POLICY IF EXISTS "Users can create own profile" ON user_profiles;
DROP POLICY IF EXISTS "Users can create own subscription" ON user_subscriptions;

-- Create function to auto-create user records
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  -- Create user profile
  INSERT INTO public.user_profiles (id, email, full_name, company_name)
  VALUES (
    NEW.id,
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'full_name', ''),
    COALESCE(NEW.raw_user_meta_data->>'company_name', '')
  );

  -- Create user subscription
  INSERT INTO public.user_subscriptions (user_id, subscription_tier, subscription_status)
  VALUES (NEW.id, 'free', 'active');

  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create trigger on auth.users
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW
  EXECUTE FUNCTION public.handle_new_user();
