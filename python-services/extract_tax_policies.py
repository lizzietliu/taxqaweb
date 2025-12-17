"""
extract_tax_policies.py
从税务问答JSONL数据中提取政策文件名称和文号
"""

import json
import re
import pandas as pd
from collections import defaultdict, Counter
from typing import List, Dict, Tuple, Set
import os
from datetime import datetime
import csv

class TaxPolicyExtractor:
    """税务政策文件提取器"""
    
    def __init__(self):
        # 定义税务政策文件的正则表达式模式
        self.patterns = {
            # 标准格式：财税〔2023〕1号、国家税务总局公告2023年第1号
            'standard': [
                # 财税〔YYYY〕NN号
                r'(财税〔\d{4}〕\d+号)',
                # 财政部公告YYYY年第NN号
                r'(财政部公告\d{4}年第\d+号)',
                # 国家税务总局公告YYYY年第NN号
                r'(国家税务总局公告\d{4}年第\d+号)',
                # 国家税务总局令第NN号
                r'(国家税务总局令第\d+号)',
                # 税总发〔YYYY〕NN号
                r'(税总发〔\d{4}〕\d+号)',
                # 税总函〔YYYY〕NN号
                r'(税总函〔\d{4}〕\d+号)',
            ],
            
            # 法律和条例：中华人民共和国XX法、XX条例
            'laws': [
                r'(中华人民共和国[^，。；：\s]{2,10}法)',
                r'(《[^》]{2,15}法》)',
                r'([^，。；：\s]{2,10}条例)',
                r'(《[^》]{2,15}条例》)',
            ],
            
            # 管理办法、规定、通知等
            'regulations': [
                # 《XXX管理办法》
                r'(《[^》]{2,20}管理办法》)',
                # 《XXX管理规定》
                r'(《[^》]{2,20}管理规定》)',
                # 《XXX实施办法》
                r'(《[^》]{2,20}实施办法》)',
                # 关于XXX的通知
                r'(《关于[^》]{5,30}的通知》)',
                # 关于XXX的公告
                r'(《关于[^》]{5,30}的公告》)',
                # XXX通知（财税〔XXXX〕XX号）
                r'([^，。；：\s]{5,30}通知\s*（[^）]+）)',
            ],
            
            # 其他常见格式
            'other': [
                # 国税发〔YYYY〕NN号
                r'(国税发〔\d{4}〕\d+号)',
                # 国税函〔YYYY〕NN号
                r'(国税函〔\d{4}〕\d+号)',
                # 海关总署公告YYYY年第NN号
                r'(海关总署公告\d{4}年第\d+号)',
                # 发改价格〔YYYY〕NN号
                r'(发改价格〔\d{4}〕\d+号)',
                # 人社部发〔YYYY〕NN号
                r'(人社部发〔\d{4}〕\d+号)',
            ]
        }
        
        # 政策文件类型映射
        self.policy_types = {
            '财税': '财税规范性文件',
            '国家税务总局公告': '税务部门规章',
            '财政部公告': '财政规范性文件',
            '国家税务总局令': '税务部门规章',
            '中华人民共和国': '法律',
            '条例': '行政法规',
            '管理办法': '部门规章',
            '规定': '规范性文件',
            '通知': '规范性文件',
            '公告': '规范性文件',
        }
    
    def extract_from_text(self, text: str) -> List[Dict]:
        """从单段文本中提取政策文件"""
        policies = []
        
        # 按行分割，避免跨行匹配问题
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 尝试所有模式
            for category, patterns in self.patterns.items():
                for pattern in patterns:
                    matches = re.findall(pattern, line)
                    for match in matches:
                        if isinstance(match, tuple):
                            match = match[0]  # 处理分组匹配的情况
                        
                        # 清理和标准化
                        policy = self.clean_policy_name(match)
                        if policy and policy not in [p['name'] for p in policies]:
                            policies.append({
                                'name': policy,
                                'type': self.detect_policy_type(policy),
                                'category': category,
                                'context': line[:200] + '...' if len(line) > 200 else line,
                                'matched_pattern': pattern
                            })
        
        return policies
    
    def clean_policy_name(self, policy_str: str) -> str:
        """清理政策名称"""
        # 移除多余的空白字符
        policy_str = re.sub(r'\s+', ' ', policy_str.strip())
        
        # 处理括号格式统一化
        policy_str = policy_str.replace('(', '（').replace(')', '）')
        
        # 确保《》括号匹配
        if policy_str.startswith('《') and not policy_str.endswith('》'):
            policy_str += '》'
        elif not policy_str.startswith('《') and policy_str.endswith('》'):
            policy_str = '《' + policy_str
        
        return policy_str
    
    def detect_policy_type(self, policy_name: str) -> str:
        """检测政策文件类型"""
        for key, p_type in self.policy_types.items():
            if key in policy_name:
                return p_type
        return '其他'
    
    def extract_year_number(self, policy_name: str) -> Tuple[str, str]:
        """从政策名称中提取年份和文号"""
        year, number = None, None
        
        # 匹配财税〔2023〕1号 格式
        year_match = re.search(r'〔(\d{4})〕', policy_name)
        if year_match:
            year = year_match.group(1)
        
        # 匹配文号
        num_match = re.search(r'(\d+)号', policy_name)
        if num_match:
            number = num_match.group(1)
        
        # 匹配公告2023年第1号 格式
        if not year:
            year_match = re.search(r'公告(\d{4})年', policy_name)
            if year_match:
                year = year_match.group(1)
        
        return year, number
    
    def process_jsonl_file(self, input_file: str, output_dir: str = "extracted_policies"):
        """处理整个JSONL文件"""
        print(f"开始处理文件: {input_file}")
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 存储所有提取的政策
        all_policies = []
        policy_counter = Counter()
        question_policy_map = defaultdict(list)
        
        # 读取和解析JSONL
        total_lines = 0
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                total_lines += 1
        
        print(f"文件总行数: {total_lines}")
        
        with open(input_file, 'r', encoding='utf-8') as f:
            for i, line in enumerate(tqdm(f, total=total_lines, desc="处理进度")):
                try:
                    data = json.loads(line.strip())
                    
                    # 提取问题ID和内容
                    question_id = data.get('message_id', f'line_{i}')
                    question_content = data.get('question_content', '')
                    reply_content = data.get('reply_content', '')
                    
                    # 从回复内容中提取政策
                    policies = self.extract_from_text(reply_content)
                    
                    for policy in policies:
                        policy['question_id'] = question_id
                        policy['question_preview'] = question_content[:100] + '...' if len(question_content) > 100 else question_content
                        policy['source'] = 'reply'
                        
                        all_policies.append(policy)
                        policy_counter[policy['name']] += 1
                        question_policy_map[question_id].append(policy['name'])
                    
                    # 也可以从问题中提取（可选）
                    question_policies = self.extract_from_text(question_content)
                    for policy in question_policies:
                        policy['question_id'] = question_id
                        policy['question_preview'] = question_content[:100] + '...' if len(question_content) > 100 else question_content
                        policy['source'] = 'question'
                        
                        all_policies.append(policy)
                        policy_counter[policy['name']] += 1
                        question_policy_map[question_id].append(policy['name'])
                        
                except json.JSONDecodeError:
                    print(f"第 {i+1} 行JSON解析错误")
                    continue
        
        print(f"\n提取完成!")
        print(f"共提取到 {len(all_policies)} 条政策引用")
        print(f"唯一政策文件数: {len(policy_counter)}")
        
        # 保存结果
        self.save_results(all_policies, policy_counter, question_policy_map, output_dir)
        
        return all_policies, policy_counter
    
    def save_results(self, all_policies, policy_counter, question_policy_map, output_dir):
        """保存提取结果"""
        
        # 1. 保存所有政策引用（详细记录）
        detailed_file = os.path.join(output_dir, "policy_references_detailed.csv")
        detailed_df = pd.DataFrame(all_policies)
        detailed_df.to_csv(detailed_file, index=False, encoding='utf-8-sig')
        print(f"详细引用记录已保存: {detailed_file}")
        
        # 2. 保存政策文件统计（按引用频率排序）
        stats_file = os.path.join(output_dir, "policy_statistics.csv")
        stats_data = []
        
        for policy_name, count in policy_counter.most_common():
            year, number = self.extract_year_number(policy_name)
            policy_type = self.detect_policy_type(policy_name)
            
            stats_data.append({
                'policy_name': policy_name,
                'citation_count': count,
                'year': year,
                'document_number': number,
                'policy_type': policy_type,
                'priority_level': '高' if count > 10 else ('中' if count > 3 else '低')
            })
        
        stats_df = pd.DataFrame(stats_data)
        stats_df.to_csv(stats_file, index=False, encoding='utf-8-sig')
        print(f"政策统计已保存: {stats_file}")
        
        # 3. 保存高频政策列表（用于优先下载）
        top_policies_file = os.path.join(output_dir, "top_policies_for_download.txt")
        with open(top_policies_file, 'w', encoding='utf-8') as f:
            f.write("# 高频税务政策文件下载清单\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 总唯一政策数: {len(policy_counter)}\n")
            f.write("=" * 80 + "\n\n")
            
            # 按引用次数分组
            high_freq = [(name, count) for name, count in policy_counter.items() if count >= 10]
            medium_freq = [(name, count) for name, count in policy_counter.items() if 3 <= count < 10]
            low_freq = [(name, count) for name, count in policy_counter.items() if count < 3]
            
            f.write("## 高频政策 (引用次数 ≥ 10)\n")
            for name, count in sorted(high_freq, key=lambda x: x[1], reverse=True):
                f.write(f"- {name} (引用 {count} 次)\n")
            
            f.write("\n## 中频政策 (3 ≤ 引用次数 < 10)\n")
            for name, count in sorted(medium_freq, key=lambda x: x[1], reverse=True):
                f.write(f"- {name} (引用 {count} 次)\n")
            
            f.write("\n## 低频政策 (引用次数 < 3)\n")
            f.write(f"共 {len(low_freq)} 个文件，建议根据实际需要选择性下载\n")
        
        print(f"下载清单已保存: {top_policies_file}")
        
        # 4. 保存问题-政策映射
        mapping_file = os.path.join(output_dir, "question_policy_mapping.json")
        with open(mapping_file, 'w', encoding='utf-8') as f:
            json.dump(question_policy_map, f, ensure_ascii=False, indent=2)
        print(f"问题-政策映射已保存: {mapping_file}")
        
        # 5. 生成报告
        self.generate_report(policy_counter, output_dir)
    
    def generate_report(self, policy_counter, output_dir):
        """生成分析报告"""
        report_file = os.path.join(output_dir, "extraction_report.md")
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# 税务政策文件提取报告\n\n")
            f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("## 统计概览\n\n")
            f.write(f"- **唯一政策文件数**: {len(policy_counter)}\n")
            
            # 按类型统计
            type_counter = Counter()
            for policy_name in policy_counter.keys():
                policy_type = self.detect_policy_type(policy_name)
                type_counter[policy_type] += 1
            
            f.write("\n## 按类型分布\n\n")
            for p_type, count in type_counter.most_common():
                f.write(f"- **{p_type}**: {count} 个 ({count/len(policy_counter)*100:.1f}%)\n")
            
            # 按年份统计
            year_counter = Counter()
            for policy_name in policy_counter.keys():
                year, _ = self.extract_year_number(policy_name)
                if year:
                    year_counter[year] += 1
            
            if year_counter:
                f.write("\n## 按年份分布\n\n")
                for year, count in sorted(year_counter.items(), reverse=True):
                    f.write(f"- **{year}年**: {count} 个\n")
            
            # 高频政策TOP 20
            f.write("\n## 高频引用政策 TOP 20\n\n")
            f.write("| 排名 | 政策文件 | 引用次数 | 类型 |\n")
            f.write("|------|----------|----------|------|\n")
            
            for i, (policy_name, count) in enumerate(policy_counter.most_common(20), 1):
                policy_type = self.detect_policy_type(policy_name)
                f.write(f"| {i} | {policy_name} | {count} | {policy_type} |\n")
            
            f.write("\n## 后续步骤建议\n\n")
            f.write("1. **优先下载高频政策**：从引用次数≥10的政策开始\n")
            f.write("2. **建立政策知识库**：将下载的全文存入向量数据库\n")
            f.write("3. **定期更新**：关注新发布的税务政策文件\n")
            f.write("4. **验证覆盖度**：检查系统未能回答的问题，补充缺失政策\n")
        
        print(f"分析报告已生成: {report_file}")


def main():
    """主函数"""
    print("=" * 60)
    print("税务政策文件提取工具")
    print("=" * 60)
    
    # 配置
    INPUT_FILE = "tax_qa.jsonl"  # 您的原始数据文件
    OUTPUT_DIR = "extracted_policies"  # 输出目录
    
    # 检查输入文件
    if not os.path.exists(INPUT_FILE):
        print(f"错误: 输入文件 '{INPUT_FILE}' 不存在")
        print("请确保文件在当前目录，或修改INPUT_FILE变量")
        return
    
    # 初始化提取器
    extractor = TaxPolicyExtractor()
    
    # 处理文件
    try:
        all_policies, policy_counter = extractor.process_jsonl_file(INPUT_FILE, OUTPUT_DIR)
        
        # 显示摘要信息
        print("\n" + "=" * 60)
        print("提取摘要:")
        print("=" * 60)
        
        print(f"总政策引用数: {len(all_policies)}")
        print(f"唯一政策文件数: {len(policy_counter)}")
        
        # 显示TOP 10政策
        print("\n引用最多的10个政策文件:")
        for i, (policy_name, count) in enumerate(policy_counter.most_common(10), 1):
            print(f"{i:2d}. {policy_name} (被引用 {count} 次)")
        
        print(f"\n所有结果已保存到 '{OUTPUT_DIR}' 目录")
        print("\n下一步建议:")
        print("1. 查看 'top_policies_for_download.txt' 获取下载清单")
        print("2. 根据引用频率优先下载高频政策")
        print("3. 使用 'policy_statistics.csv' 指导知识库建设优先级")
        
    except Exception as e:
        print(f"处理过程中出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 如果tqdm未安装，提供一个简单的替代进度条
    try:
        from tqdm import tqdm
    except ImportError:
        print("注意: 未安装tqdm库，将使用简单进度显示")
        print("建议安装: pip install tqdm")
        
        # 简单的tqdm替代
        class SimpleTqdm:
            def __init__(self, iterable=None, total=None, desc=""):
                self.iterable = iterable
                self.total = total
                self.desc = desc
                self.count = 0
                self.start_time = datetime.now()
                
            def __iter__(self):
                if self.iterable is not None:
                    for item in self.iterable:
                        self.count += 1
                        if self.count % 100 == 0:
                            elapsed = (datetime.now() - self.start_time).seconds
                            print(f"\r{self.desc}: {self.count}/{self.total} ({elapsed}s)", end="")
                        yield item
                    print()
                    
            def __enter__(self):
                return self
                
            def __exit__(self, *args):
                pass
                
            def update(self, n=1):
                self.count += n
                
        tqdm = SimpleTqdm
    
    main()