# python-services/tax_rag_engine.py
import os
import sys
from typing import List, Dict, Any, Optional
from openai import OpenAI
import time
from knowledge_base import TaxKnowledgeBase

class TaxRAGEngine:
    """税收政策RAG问答引擎核心类"""
    
    def __init__(self, model_type: str = "deepseek", kb_persist_dir: str = "./data/chroma_tax_db"):
        """
        初始化RAG引擎
        Args:
            model_type: 模型类型，支持 "deepseek", "glm"
            kb_persist_dir: 知识库存储目录
        """
        self.model_type = model_type
        self.kb = TaxKnowledgeBase(persist_dir=kb_persist_dir)
        self.initialize_llm_client()
        
        # 系统提示词模板 - 严格控制模型行为
        self.system_prompt = """你是一名专业的中国税收政策咨询专家，必须严格遵守以下规则：

【核心原则】
1. 准确性第一：所有回答必须基于提供的政策依据，绝不编造
2. 明确引用：必须注明政策文件名称、文号和具体条款
3. 严谨表述：使用专业、准确的税务术语，避免模糊用语
4. 风险提示：对于复杂或个案问题，提示用户咨询主管税务机关

【回答格式】
请按照以下结构组织回答：

【核心结论】
[直接、简洁的回答，包含关键数字和条件]

【政策依据】
1. 文件名称：《XXX》
   文号：XXX
   具体条款：XXX

2. [如有多个政策依据，继续列出]

【重要说明】
- 适用条件：[说明政策的适用对象、时间、条件等]
- 注意事项：[提示关键操作要点或常见误区]
- 风险提示：[如涉及不确定情况，提示进一步核实]

【如果政策依据不足】
如果提供的政策依据无法完全回答用户问题，请明确说明：
"根据提供的政策依据，无法完全确定该问题。建议咨询主管税务机关或拨打12366纳税服务热线。"
"""
    
    def initialize_llm_client(self):
        """初始化大模型客户端"""
        if self.model_type == "deepseek":
            # DeepSeek API（默认）
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if not api_key:
                api_key = "sk-xxxxxxxxxxxxxxxx"  # 请替换为你的API密钥或从环境变量读取
                print("⚠️  使用默认API密钥，建议设置DEEPSEEK_API_KEY环境变量")
            
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://api.deepseek.com/v1"
            )
            self.model_name = "deepseek-chat"
            
        elif self.model_type == "glm":
            # 智谱GLM API
            import zhipuai
            api_key = os.getenv("ZHIPUAI_API_KEY")
            if not api_key:
                raise ValueError("请设置ZHIPUAI_API_KEY环境变量")
            
            zhipuai.api_key = api_key
            self.client = zhipuai
            self.model_name = "glm-4"
            
        else:
            raise ValueError(f"不支持的模型类型: {self.model_type}")
        
        print(f"✅ {self.model_type.upper()} 模型客户端初始化完成")
    
    def build_rag_prompt(self, question: str, context_docs: List[Dict]) -> str:
        """构建RAG提示词"""
        # 格式化检索到的上下文
        context_str = ""
        if context_docs:
            context_str = "【检索到的相关政策依据】\n\n"
            for i, doc in enumerate(context_docs):
                content_preview = doc['content'][:200] + "..." if len(doc['content']) > 200 else doc['content']
                context_str += f"{i+1}. {content_preview}\n"
                context_str += f"   来源：{doc['metadata']['source']}（相似度：{doc['similarity']:.3f}）\n\n"
        else:
            context_str = "【检索结果】\n未找到相关税收政策。\n\n"
        
        # 完整的用户提示词
        user_prompt = f"""{self.system_prompt}

{context_str}
【用户问题】
{question}

请严格按照上述格式要求回答："""
        
        return user_prompt
    
    def call_llm_api(self, prompt: str) -> str:
        """调用大模型API生成回答"""
        if self.model_type == "deepseek":
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你是一名专业的中国税收政策咨询专家。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,  # 低温度减少随机性
                max_tokens=1500,
                stream=False
            )
            return response.choices[0].message.content
            
        elif self.model_type == "glm":
            response = self.client.model_api.invoke(
                model=self.model_name,
                prompt=[{"role": "user", "content": prompt}],
                temperature=0.1,
                top_p=0.7,
                max_tokens=1500
            )
            return response["data"]["choices"][0]["content"]
    
    def validate_answer_quality(self, answer: str, question: str, context_docs: List[Dict]) -> Dict[str, Any]:
        """评估答案质量"""
        quality_score = 0.0
        feedback = []
        
        # 检查1: 是否包含政策引用
        policy_keywords = ["公告", "文号", "文件", "条款", "规定"]
        has_policy_ref = any(keyword in answer for keyword in policy_keywords)
        if has_policy_ref:
            quality_score += 0.3
            feedback.append("✅ 包含政策引用")
        else:
            feedback.append("⚠️  缺少明确政策引用")
        
        # 检查2: 是否包含具体数字或条件
        number_keywords = ["%", "元", "万元", "每月", "每年", "不超过"]
        has_specific_info = any(keyword in answer for keyword in number_keywords)
        if has_specific_info:
            quality_score += 0.3
            feedback.append("✅ 包含具体数字/条件")
        else:
            feedback.append("⚠️  缺少具体数字/条件")
        
        # 检查3: 是否包含免责提示
        disclaimer_keywords = ["咨询主管税务机关", "12366", "个案", "具体核实"]
        has_disclaimer = any(keyword in answer for keyword in disclaimer_keywords)
        if has_disclaimer and len(context_docs) < 2:  # 资料不足时应有提示
            quality_score += 0.2
            feedback.append("✅ 包含适当风险提示")
        
        # 检查4: 答案长度适中
        answer_length = len(answer)
        if 100 <= answer_length <= 800:
            quality_score += 0.1
            feedback.append("✅ 答案长度适中")
        elif answer_length < 50:
            feedback.append("⚠️  答案可能过于简略")
        
        # 检查5: 是否使用专业术语
        tax_terms = ["应纳税额", "抵扣", "免征", "税率", "扣除", "申报", "汇算清缴"]
        professional_terms_count = sum(1 for term in tax_terms if term in answer)
        if professional_terms_count >= 2:
            quality_score += 0.1
            feedback.append("✅ 使用专业税务术语")
        
        # 限制在0-1之间
        quality_score = max(0.0, min(1.0, quality_score))
        
        confidence = "高" if quality_score >= 0.7 else "中" if quality_score >= 0.4 else "低"
        
        return {
            "score": quality_score,
            "confidence": confidence,
            "feedback": feedback,
            "has_policy_ref": has_policy_ref,
            "has_specific_info": has_specific_info
        }
    
    def process_question(self, question: str) -> Dict[str, Any]:
        """
        处理用户问题的完整RAG流程
        Returns: 包含回答、来源、质量评估的字典
        """
        print(f"\n🔍 处理问题：'{question}'")
        start_time = time.time()
        
        try:
            # 步骤1: 从知识库检索相关文档
            print("  1. 检索相关政策...")
            context_docs = self.kb.search_similar(question, top_k=3)
            
            if not context_docs:
                print("  ⚠️  未找到相关税收政策")
                return {
                    "answer": "抱歉，在知识库中未找到相关的税收政策依据。\n\n建议：\n1. 核实问题表述是否准确\n2. 咨询主管税务机关\n3. 拨打12366纳税服务热线",
                    "sources": [],
                    "confidence": 0.0,
                    "quality": {
                        "score": 0.0,
                        "confidence": "低",
                        "feedback": ["❌ 知识库中无相关依据"]
                    }
                }
            
            print(f"  2. 找到 {len(context_docs)} 个相关片段")
            
            # 步骤2: 构建提示词并调用模型
            print("  3. 构建提示词并调用AI模型...")
            prompt = self.build_rag_prompt(question, context_docs)
            answer = self.call_llm_api(prompt)
            
            # 步骤3: 提取引用的政策来源
            sources = []
            for doc in context_docs:
                if doc['similarity'] > 0.5:  # 相似度阈值
                    sources.append({
                        "source": doc['metadata']['source'],
                        "title": doc['metadata'].get('title', '未命名'),
                        "similarity": doc['similarity'],
                        "content_preview": doc['content'][:100] + "..."
                    })
            
            # 步骤4: 质量评估
            print("  4. 评估答案质量...")
            quality_assessment = self.validate_answer_quality(answer, question, context_docs)
            
            elapsed_time = time.time() - start_time
            print(f"✅ 处理完成，耗时：{elapsed_time:.2f}秒")
            print(f"   质量评分：{quality_assessment['score']:.2f} ({quality_assessment['confidence']}置信度)")
            
            return {
                "answer": answer,
                "sources": sources,
                "confidence": quality_assessment['score'],
                "quality": quality_assessment,
                "processing_time": elapsed_time
            }
            
        except Exception as e:
            print(f"❌ 处理过程中出错：{str(e)}")
            import traceback
            traceback.print_exc()
            
            return {
                "answer": f"处理问题时遇到错误：{str(e)}\n\n请稍后重试，或联系技术支持。",
                "sources": [],
                "confidence": 0.0,
                "quality": {
                    "score": 0.0,
                    "confidence": "低",
                    "feedback": [f"系统错误：{str(e)}"]
                },
                "error": str(e)
            }

# 测试函数
def test_rag_engine():
    """测试RAG引擎"""
    print("🧪 测试税收RAG问答引擎...")
    
    # 初始化引擎
    engine = TaxRAGEngine(model_type="deepseek")
    
    # 测试问题
    test_questions = [
        "小规模纳税人增值税免征额是多少？",
        "小型微利企业所得税有什么优惠？",
        "个人所得税专项附加扣除有哪些项目？",
        "一般纳税人增值税税率是多少？"  # 知识库中可能没有直接答案
    ]
    
    for question in test_questions:
        print(f"\n{'='*60}")
        print(f"测试问题：{question}")
        print(f"{'='*60}")
        
        result = engine.process_question(question)
        
        print(f"\n【AI回答】")
        print(result["answer"])
        
        if result["sources"]:
            print(f"\n【引用来源】")
            for source in result["sources"]:
                print(f"  • {source['source']} (相似度：{source['similarity']:.3f})")
        
        print(f"\n【质量评估】")
        print(f"  评分：{result['quality']['score']:.2f}")
        print(f"  置信度：{result['quality']['confidence']}")
        print(f"  反馈：{' | '.join(result['quality']['feedback'])}")
        
        input("\n按Enter键测试下一个问题...")

if __name__ == "__main__":
    # 直接运行此文件进行测试
    test_rag_engine()