import { createClient } from 'npm:@supabase/supabase-js@2.39.3';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-Client-Info, Apikey',
};

Deno.serve(async (req: Request) => {
  if (req.method === 'OPTIONS') {
    return new Response(null, {
      status: 200,
      headers: corsHeaders,
    });
  }

  try {
    const supabaseUrl = Deno.env.get('SUPABASE_URL')!;
    const supabaseKey = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
    const supabase = createClient(supabaseUrl, supabaseKey);

    const authHeader = req.headers.get('Authorization');
    if (!authHeader) {
      throw new Error('未授权');
    }

    const token = authHeader.replace('Bearer ', '');
    const { data: { user }, error: authError } = await supabase.auth.getUser(token);

    if (authError || !user) {
      throw new Error('认证失败');
    }

    const { question, sessionId } = await req.json();
    if (!question) {
      throw new Error('问题不能为空');
    }

    const { data: subscription } = await supabase
      .from('user_subscriptions')
      .select('subscription_tier')
      .eq('user_id', user.id)
      .maybeSingle();

    const { data: usage } = await supabase
      .from('usage_tracking')
      .select('*')
      .eq('user_id', user.id)
      .maybeSingle();

    const today = new Date().toISOString().split('T')[0];
    const isNewDay = !usage?.last_query_date || usage.last_query_date !== today;

    if (subscription?.subscription_tier === 'free') {
      const count = isNewDay ? 1 : (usage?.query_count_today || 0) + 1;
      if (count > 5) {
        return new Response(
          JSON.stringify({ error: '今日免费额度已用完，请升级到高级版' }),
          { status: 429, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }
    }

    let session = null;
    if (sessionId) {
      const { data } = await supabase
        .from('chat_sessions')
        .select('*')
        .eq('id', sessionId)
        .maybeSingle();
      session = data;
    }

    if (!session) {
      const { data: newSession, error: sessionError } = await supabase
        .from('chat_sessions')
        .insert({
          user_id: user.id,
          is_premium: subscription?.subscription_tier === 'premium',
        })
        .select()
        .single();

      if (sessionError) throw sessionError;
      session = newSession;
    }

    const { data: policies } = await supabase
      .from('policies')
      .select('id, title_cn, content_cn, summary_cn, issuing_agency')
      .limit(3);

    const isPremium = subscription?.subscription_tier === 'premium';

    let response = '';
    let confidenceScore = 0;
    let usedPolicies = [];

    if (policies && policies.length > 0) {
      response = `关于"${question}"的问题，根据中国税务政策：\n\n`;

      const relevantPolicy = policies[0];
      usedPolicies = [{
        id: relevantPolicy.id,
        title: relevantPolicy.title_cn,
        agency: relevantPolicy.issuing_agency
      }];

      if (isPremium) {
        response += `**详细回答**（高级版）\n\n`;
        response += `根据 ${relevantPolicy.issuing_agency} 发布的《${relevantPolicy.title_cn}》：\n\n`;
        response += `${relevantPolicy.summary_cn || relevantPolicy.content_cn?.substring(0, 200) || '暂无详细内容'}\n\n`;
        response += `**相关建议**:\n`;
        response += `1. 建议咨询专业税务顾问以确认具体适用情况\n`;
        response += `2. 关注政策更新，确保遵循最新规定\n`;
        response += `3. 保留完整的税务文件和凭证\n`;
        confidenceScore = 85;
      } else {
        response += `根据相关税务政策规定（免费版仅提供概要）：\n\n`;
        response += `${relevantPolicy.summary_cn?.substring(0, 100) || '暂无概要信息'}...\n\n`;
        response += `💡 升级到高级版可获得：\n`;
        response += `- 完整的政策详情和解读\n`;
        response += `- 更多相关政策参考\n`;
        response += `- 个性化税务建议\n`;
        confidenceScore = 70;
      }
    } else {
      response = `感谢您的提问。关于"${question}"，我们目前正在完善相关税务政策数据库。\n\n`;
      response += `建议您：\n`;
      response += `1. 访问国家税务总局官网查询最新政策\n`;
      response += `2. 联系当地税务机关获取权威解答\n`;
      response += `3. 咨询专业税务顾问\n`;
      confidenceScore = 50;
    }

    const { data: message, error: msgError } = await supabase
      .from('chat_messages')
      .insert({
        session_id: session.id,
        user_id: user.id,
        user_question_cn: question,
        ai_response_cn: response,
        confidence_score: confidenceScore,
        is_premium_response: isPremium,
        response_status: 'completed',
        used_policies: usedPolicies,
      })
      .select()
      .single();

    if (msgError) throw msgError;

    const newCount = isNewDay ? 1 : (usage?.query_count_today || 0) + 1;

    if (usage) {
      await supabase
        .from('usage_tracking')
        .update({
          query_count_today: newCount,
          query_count_month: (usage.query_count_month || 0) + 1,
          last_query_date: today,
        })
        .eq('user_id', user.id);
    } else {
      await supabase
        .from('usage_tracking')
        .insert({
          user_id: user.id,
          query_count_today: newCount,
          query_count_month: 1,
          last_query_date: today,
        });
    }

    return new Response(
      JSON.stringify({
        success: true,
        data: {
          messageId: message.id,
          sessionId: session.id,
          response,
          confidence: confidenceScore,
          isPremium,
          usedPolicies,
        },
      }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  } catch (error) {
    console.error('Error:', error);
    return new Response(
      JSON.stringify({ error: error.message || '服务器错误' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
});
