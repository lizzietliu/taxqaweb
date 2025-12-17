/*
  # Add UPDATE policy for usage_tracking

  1. Changes
    - Add policy for authenticated users to update their own usage tracking records
  
  2. Security
    - Users can only update their own records where user_id matches auth.uid()
*/

DROP POLICY IF EXISTS "Users can update own usage" ON usage_tracking;

CREATE POLICY "Users can update own usage"
  ON usage_tracking
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);
