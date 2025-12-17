"""
policy_download_helper.py
政策文件下载辅助工具
"""

import pandas as pd
import requests
from urllib.parse import quote
import time
import os

class PolicyDownloadHelper:
    """政策文件下载辅助类"""
    
    # 常用政策下载源
    DOWNLOAD_SOURCES = {
        '国家税务总局': 'http://www.chinatax.gov.cn',
        '财政部': 'http://www.mof.gov.cn',
        '中国政府网': 'http://www.gov.cn',
        '北大法宝': 'http://www.pkulaw.cn',  # 可能需要订阅
        '法律法规数据库': 'http://flk.npc.gov.cn',
    }
    
    def __init__(self, policy_list_file: str):
        """初始化"""
        self.policy_list_file = policy_list_file
        self.policies = self.load_policy_list()
        
    def load_policy_list(self) -> pd.DataFrame:
        """加载政策列表"""
        if self.policy_list_file.endswith('.csv'):
            df = pd.read_csv(self.policy_list_file, encoding='utf-8-sig')
        else:
            # 从txt文件读取
            policies = []
            with open(self.policy_list_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        # 尝试解析引用次数
                        if '(' in line and '次' in line:
                            name_part = line.split('(')[0].strip('- ').strip()
                            count_part = line.split('(')[1].split('次')[0]
                            try:
                                count = int(count_part)
                            except:
                                count = 1
                        else:
                            name_part = line.strip('- ').strip()
                            count = 1
                        
                        policies.append({
                            'policy_name': name_part,
                            'citation_count': count
                        })
            
            df = pd.DataFrame(policies)
        
        return df
    
    def search_online(self, policy_name: str, source: str = '国家税务总局'):
        """在线搜索政策文件"""
        search_urls = {
            '国家税务总局': f'http://www.chinatax.gov.cn/search.html?q={quote(policy_name)}',
            '百度': f'https://www.baidu.com/s?wd={quote(policy_name + " 全文")}',
            '谷歌': f'https://www.google.com/search?q={quote(policy_name + " 全文 PDF")}',
        }
        
        if source in search_urls:
            url = search_urls[source]
            print(f"搜索链接: {url}")
            return url
        
        return None
    
    def generate_download_plan(self, output_file: str = "download_plan.md"):
        """生成下载计划"""
        print(f"共 {len(self.policies)} 个政策文件需要处理")
        
        # 按引用次数排序
        sorted_policies = self.policies.sort_values('citation_count', ascending=False)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# 税务政策文件下载计划\n\n")
            f.write("## 下载优先级建议\n\n")
            f.write("1. **优先下载组** (引用次数 ≥ 10): 系统核心依赖\n")
            f.write("2. **次要下载组** (3 ≤ 引用次数 < 10): 重要补充\n")
            f.write("3. **可选下载组** (引用次数 < 3): 按需下载\n\n")
            
            f.write("## 政策文件清单\n\n")
            
            # 分组
            high_priority = sorted_policies[sorted_policies['citation_count'] >= 10]
            medium_priority = sorted_policies[(sorted_policies['citation_count'] >= 3) & 
                                            (sorted_policies['citation_count'] < 10)]
            low_priority = sorted_policies[sorted_policies['citation_count'] < 3]
            
            f.write(f"### 1. 高频政策 ({len(high_priority)}个)\n\n")
            for idx, row in high_priority.iterrows():
                search_url = self.search_online(row['policy_name'])
                f.write(f"#### {row['policy_name']}\n")
                f.write(f"- 引用次数: {row['citation_count']}\n")
                f.write(f"- 搜索链接: [国家税务总局]({search_url})\n")
                f.write(f"- 建议命名: `policy_{idx:04d}_{row['citation_count']}.txt`\n")
                f.write(f"- 下载状态: □ 未完成  ✓ 已完成\n\n")
            
            f.write(f"### 2. 中频政策 ({len(medium_priority)}个)\n\n")
            for idx, row in medium_priority.iterrows():
                f.write(f"- {row['policy_name']} (引用 {row['citation_count']} 次)\n")
            
            f.write(f"\n### 3. 低频政策 ({len(low_priority)}个)\n\n")
            f.write(f"共 {len(low_priority)} 个文件，建议根据实际需要选择性下载\n")
            
            f.write("\n## 下载后处理建议\n\n")
            f.write("1. **文件命名**: 使用统一格式 `文号_政策名称.txt`\n")
            f.write("2. **文本清洗**: 移除页眉页脚、保留正文\n")
            f.write("3. **元数据**: 记录发布日期、生效日期、发布部门\n")
            f.write("4. **版本控制**: 记录政策修订历史\n")
        
        print(f"下载计划已生成: {output_file}")
        
    def create_database_schema(self):
        """创建政策知识库数据库模式"""
        schema = """
        -- 政策知识库数据库设计
        -- 表1: 政策文件基本信息
        CREATE TABLE IF NOT EXISTS tax_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_name TEXT NOT NULL,          -- 政策名称
            policy_number TEXT,                 -- 文号
            publish_year INTEGER,               -- 发布年份
            publish_date TEXT,                  -- 发布日期
            effective_date TEXT,                -- 生效日期
            issuing_authority TEXT,             -- 发布机关
            policy_type TEXT,                   -- 政策类型
            full_text TEXT,                     -- 全文内容
            file_path TEXT,                     -- 本地文件路径
            citation_count INTEGER DEFAULT 0,   -- 引用次数
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- 表2: 政策条款索引
        CREATE TABLE IF NOT EXISTS policy_clauses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_id INTEGER,                  -- 关联政策ID
            clause_number TEXT,                 -- 条款编号
            clause_title TEXT,                  -- 条款标题
            clause_content TEXT,                -- 条款内容
            start_page INTEGER,                 -- 起始页
            end_page INTEGER,                   -- 结束页
            keywords TEXT,                      -- 关键词
            FOREIGN KEY (policy_id) REFERENCES tax_policies(id)
        );
        
        -- 表3: 政策问答关联
        CREATE TABLE IF NOT EXISTS policy_qa_relations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id TEXT,                   -- 问题ID
            policy_id INTEGER,                  -- 政策ID
            clause_id INTEGER,                  -- 条款ID
            relevance_score FLOAT,              -- 相关性得分
            citation_context TEXT,              -- 引用上下文
            FOREIGN KEY (policy_id) REFERENCES tax_policies(id),
            FOREIGN KEY (clause_id) REFERENCES policy_clauses(id)
        );
        
        -- 表4: 政策向量索引
        CREATE TABLE IF NOT EXISTS policy_vectors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_id INTEGER,                  -- 政策ID
            clause_id INTEGER,                  -- 条款ID
            vector BLOB,                        -- 向量数据
            vector_dim INTEGER,                 -- 向量维度
            embedding_model TEXT,               -- 嵌入模型
            FOREIGN KEY (policy_id) REFERENCES tax_policies(id),
            FOREIGN KEY (clause_id) REFERENCES policy_clauses(id)
        );
        
        -- 创建索引
        CREATE INDEX idx_policy_name ON tax_policies(policy_name);
        CREATE INDEX idx_policy_number ON tax_policies(policy_number);
        CREATE INDEX idx_policy_type ON tax_policies(policy_type);
        CREATE INDEX idx_citation_count ON tax_policies(citation_count);
        CREATE INDEX idx_clause_keywords ON policy_clauses(keywords);
        CREATE INDEX idx_qa_question ON policy_qa_relations(question_id);
        """
        
        with open("policy_database_schema.sql", "w", encoding="utf-8") as f:
            f.write(schema)
        
        print("数据库模式已生成: policy_database_schema.sql")
        
        return schema

def main():
    """主函数"""
    print("税务政策下载辅助工具")
    print("=" * 50)
    
    # 使用提取器生成的政策统计文件
    POLICY_STATS_FILE = "extracted_policies/policy_statistics.csv"
    
    if not os.path.exists(POLICY_STATS_FILE):
        print(f"错误: 未找到政策统计文件 {POLICY_STATS_FILE}")
        print("请先运行 extract_tax_policies.py 生成政策列表")
        return
    
    helper = PolicyDownloadHelper(POLICY_STATS_FILE)
    
    # 1. 生成下载计划
    helper.generate_download_plan("policy_download_plan.md")
    
    # 2. 创建数据库模式
    helper.create_database_schema()
    
    # 3. 显示前10个政策的搜索链接
    print("\n高频政策搜索链接（前10个）:")
    print("-" * 50)
    
    top_policies = helper.policies.head(10)
    for idx, row in top_policies.iterrows():
        policy_name = row['policy_name']
        count = row['citation_count']
        
        print(f"\n{idx+1}. {policy_name} (引用 {count} 次)")
        search_url = helper.search_online(policy_name)
        print(f"   搜索: {search_url}")
    
    print("\n" + "=" * 50)
    print("建议操作:")
    print("1. 按照 download_plan.md 的优先级下载政策全文")
    print("2. 下载后保存为文本文件，统一命名格式")
    print("3. 使用数据库模式创建政策知识库")
    print("4. 将政策全文导入向量数据库用于RAG")

if __name__ == "__main__":
    main()