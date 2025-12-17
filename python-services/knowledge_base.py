# python-services/knowledge_base_final.py
import os
import sys

# ==================== 关键：必须在所有import之前设置 ====================
# 设置境内镜像源（三选一，推荐第一个）
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'  # 推荐，速度最快
# os.environ['HF_ENDPOINT'] = 'https://aliendao.cn'  # 备选1
# os.environ['HF_ENDPOINT'] = 'https://mirrors.tuna.tsinghua.edu.cn/huggingface'  # 备选2

# 强制设置，覆盖库内部可能的默认值
os.environ['HF_HUB_OFFLINE'] = '0'
os.environ['TRANSFORMERS_OFFLINE'] = '0'

# 设置缓存路径到当前目录，避免权限问题
cache_dir = os.path.join(os.path.dirname(__file__), '.hf_cache')
os.environ['HF_HOME'] = cache_dir
os.environ['TRANSFORMERS_CACHE'] = cache_dir
os.environ['HUGGINGFACE_HUB_CACHE'] = cache_dir
os.environ['HF_DATASETS_CACHE'] = cache_dir

# 创建缓存目录
os.makedirs(cache_dir, exist_ok=True)

print("=" * 60)
print(f"📡 HF_ENDPOINT: {os.environ.get('HF_ENDPOINT')}")
print(f"📂 缓存目录: {cache_dir}")
print("=" * 60)

# ==================== 现在才导入依赖 ====================
import time
import json
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings

# 尝试导入sentence-transformers，带详细错误处理
try:
    from sentence_transformers import SentenceTransformer
    print("✅ 成功导入 SentenceTransformer")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    print("请安装: pip install sentence-transformers")
    sys.exit(1)
except Exception as e:
    print(f"❌ 导入时发生未知错误: {e}")
    sys.exit(1)

class TaxKnowledgeBase:
    """税收政策知识库 - 境内源优化版"""
    
    def __init__(self, persist_dir="./data/chroma_tax_db"):
        self.persist_dir = persist_dir
        os.makedirs(persist_dir, exist_ok=True)
        
        # 加载嵌入模型 - 使用境内源
        print("\n📚 正在从境内镜像加载文本嵌入模型...")
        print("   这可能需要几分钟，具体取决于网络速度")
        print("   如果卡住，请检查网络连接")
        
        start_time = time.time()
        self.embedding_model = self._load_embedding_model_with_retry()
        load_time = time.time() - start_time
        
        print(f"✅ 模型加载成功！耗时: {load_time:.1f}秒")
        print(f"   模型维度: {self.embedding_model.get_sentence_embedding_dimension()}")
        
        # 初始化ChromaDB
        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False)
        )
        
        self.collection = self.client.get_or_create_collection(
            name="tax_policies",
            metadata={"description": "中国税收政策文档库"}
        )
        
        print(f"💾 向量数据库就绪，现有 {self.collection.count()} 条记录")
    
    def _load_embedding_model_with_retry(self, max_retries=3):
        """带重试的模型加载，使用多个境内可用模型"""
        
        # 境内可用的中文模型列表（按推荐顺序）
        model_options = [
            {
                "name": "BAAI/bge-small-zh-v1.5",
                "desc": "百度中文小模型（推荐）",
                "size": "约300MB"
            },
            {
                "name": "shibing624/text2vec-base-chinese",
                "desc": "中文文本向量模型",
                "size": "约400MB"
            },
            {
                "name": "GanymedeNil/text2vec-large-chinese",
                "desc": "中文文本向量大模型",
                "size": "约800MB"
            },
            {
                "name": "paraphrase-multilingual-MiniLM-L12-v2",
                "desc": "多语言小模型",
                "size": "约500MB"
            }
        ]
        
        for attempt in range(max_retries):
            for model_info in model_options:
                try:
                    print(f"\n🔄 尝试 [{attempt+1}/{max_retries}]：{model_info['desc']}")
                    print(f"   模型: {model_info['name']} ({model_info['size']})")
                    print(f"   源: {os.environ.get('HF_ENDPOINT', '默认')}")
                    
                    # 设置超时和重试参数
                    import requests
                    import logging
                    
                    # 减少日志噪音
                    logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
                    logging.getLogger("urllib3").setLevel(logging.WARNING)
                    
                    # 加载模型
                    model = SentenceTransformer(
                        model_info['name'],
                        device='cpu',
                        cache_folder=os.environ.get('TRANSFORMERS_CACHE')
                    )
                    
                    print(f"   ✅ {model_info['desc']} 加载成功！")
                    return model
                    
                except Exception as e:
                    error_msg = str(e)
                    print(f"   ❌ 加载失败: {error_msg[:100]}...")
                    
                    # 如果是网络错误，等待后重试
                    if any(keyword in error_msg for keyword in ['timeout', 'connect', 'reset', 'refused']):
                        wait_time = 5 * (attempt + 1)
                        print(f"   ⏳ 网络问题，等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
                    
                    continue  # 尝试下一个模型
        
        # 所有尝试都失败
        raise ConnectionError(f"无法从境内源加载任何模型。请检查：\n"
                            f"1. 网络是否能访问 {os.environ.get('HF_ENDPOINT')}\n"
                            f"2. 尝试更换镜像源\n"
                            f"3. 或使用备用方案")
    
    def test_embedding(self):
        """测试嵌入功能"""
        print("\n🧪 测试嵌入功能...")
        test_text = "增值税小规模纳税人优惠政策"
        
        try:
            embedding = self.embedding_model.encode(test_text)
            print(f"✅ 嵌入测试成功！")
            print(f"   文本: '{test_text}'")
            print(f"   向量维度: {embedding.shape}")
            print(f"   示例值: {embedding[0]:.6f}, {embedding[1]:.6f}, ...")
            return True
        except Exception as e:
            print(f"❌ 嵌入测试失败: {e}")
            return False
    
    # 保持其他方法不变（chunk_text, add_document等）
    def chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
        """文本分块"""
        if len(text) <= chunk_size:
            return [text]
        
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            chunks.append(chunk)
            if i + chunk_size >= len(words):
                break
        
        return chunks
    
    def add_document(self, content: str, metadata: Dict[str, Any]):
        """添加文档到知识库"""
        chunks = self.chunk_text(content)
        
        # 生成嵌入
        embeddings = self.embedding_model.encode(chunks).tolist()
        
        # 准备数据
        doc_id = metadata.get("doc_id", f"doc_{self.collection.count() + 1}")
        ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [{**metadata, "chunk_index": i} for i in range(len(chunks))]
        
        # 添加到集合
        self.collection.add(
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"📄 添加文档 '{metadata.get('title', '未命名')}'，分割为 {len(chunks)} 块")
        return len(chunks)
    
    def search_similar(self, query: str, top_k: int = 3) -> List[Dict]:
        """搜索相似政策"""
        # 生成查询向量
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        # 搜索
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        # 格式化结果
        similar_docs = []
        if results["documents"]:
            for i in range(len(results["documents"][0])):
                similar_docs.append({
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "similarity": 1 - results["distances"][0][i]
                })
        
        return similar_docs

# 测试函数
def test_hf_mirror():
    """测试境内镜像是否工作"""
    print("\n" + "="*60)
    print("🧪 测试HuggingFace境内镜像连接")
    print("="*60)
    
    # 测试当前配置
    print(f"当前HF_ENDPOINT: {os.environ.get('HF_ENDPOINT', '未设置')}")
    print(f"当前缓存目录: {os.environ.get('TRANSFORMERS_CACHE', '默认')}")
    
    # 测试网络连接
    import requests
    test_urls = [
        "https://hf-mirror.com",
        "https://mirrors.tuna.tsinghua.edu.cn",
        "https://aliendao.cn"
    ]
    
    for url in test_urls:
        try:
            response = requests.get(url, timeout=5)
            print(f"🌐 {url} - {'✅ 可访问' if response.status_code == 200 else '⚠️  状态码: ' + str(response.status_code)}")
        except Exception as e:
            print(f"🌐 {url} - ❌ 无法访问: {e}")
    
    # 尝试初始化知识库
    print("\n🚀 尝试初始化知识库...")
    try:
        kb = TaxKnowledgeBase()
        if kb.test_embedding():
            print("\n🎉 所有测试通过！境内镜像配置成功！")
            return True
    except Exception as e:
        print(f"\n❌ 初始化失败: {e}")
        
        # 提供诊断建议
        print("\n🔍 诊断建议：")
        print("1. 检查防火墙/代理设置")
        print("2. 尝试不同的镜像源：")
        print("   - export HF_ENDPOINT=https://hf-mirror.com")
        print("   - export HF_ENDPOINT=https://aliendao.cn")
        print("3. 使用离线方案或ModelScope")
        
        return False

if __name__ == "__main__":
    test_hf_mirror()