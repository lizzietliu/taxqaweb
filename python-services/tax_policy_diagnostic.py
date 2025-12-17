"""
tax_policy_diagnostic.py
国家税务总局法规库爬虫 - 诊断与修复脚本
目标：找出正确的列表项选择器
"""

import requests
from bs4 import BeautifulSoup
import re

def diagnose_list_page(url):
    """诊断列表页，找出可用的选择器"""
    print(f"\n🔍 正在诊断列表页: {url}")
    print("-" * 60)
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = 'utf-8'
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        print(f"页面标题: {soup.title.string if soup.title else '无'}")
        
        # 方法1: 直接查找所有 <li> 标签
        all_li = soup.find_all('li')
        print(f"\n📋 方法1: 找到 {len(all_li)} 个 <li> 标签")
        
        # 显示部分<li>的内容结构
        for i, li in enumerate(all_li[:5]):  # 只看前5个
            li_text = li.get_text(strip=True, separator=' ')
            if li_text and len(li_text) > 20:  # 只显示有内容的
                print(f"  [{i}] {li_text[:80]}...")
                # 检查是否有链接
                links = li.find_all('a')
                if links:
                    print(f"     包含链接: {len(links)} 个")
                    for link in links[:2]:
                        print(f"       - {link.get('href', '')[:50]}")
        
        # 方法2: 查找所有包含"href"属性的<a>标签
        print(f"\n🔗 方法2: 查找所有链接")
        all_links = soup.find_all('a', href=True)
        policy_links = []
        
        for link in all_links:
            href = link['href']
            text = link.get_text(strip=True)
            # 筛选可能是政策链接的（根据URL模式）
            if ('content.html' in href or '/zcfgk/' in href) and len(text) > 5:
                policy_links.append((text[:80], href))
        
        print(f"  找到 {len(policy_links)} 个可能的政策链接")
        for i, (text, href) in enumerate(policy_links[:5]):
            print(f"  [{i}] {text}")
            print(f"      -> {href}")
        
        # 方法3: 查找常见的列表容器
        print(f"\n🗂️  方法3: 查找列表容器")
        container_selectors = [
            'ul.list', 'div.list', 'div.list-con', 
            'div.content-list', '.list-wrap', '.list-box',
            'tbody', 'table'  # 也可能是表格形式
        ]
        
        for selector in container_selectors:
            containers = soup.select(selector)
            if containers:
                print(f"  找到 '{selector}': {len(containers)} 个")
                for i, container in enumerate(containers[:2]):
                    items = container.find_all(['li', 'tr', 'div'])
                    print(f"    容器[{i}]有 {len(items)} 个子项")
                    
                    # 显示容器HTML结构的前200字符
                    html_preview = str(container)[:200]
                    print(f"    结构预览: {html_preview}...")
        
        # 方法4: 查找所有可能包含日期的元素
        print(f"\n📅 方法4: 查找日期元素")
        date_patterns = [r'\d{4}-\d{2}-\d{2}', r'\d{4}年\d{1,2}月\d{1,2}日']
        
        for pattern in date_patterns:
            date_elements = soup.find_all(string=re.compile(pattern))
            if date_elements:
                print(f"  找到日期格式 '{pattern}': {len(date_elements)} 个")
                for i, date_elem in enumerate(date_elements[:3]):
                    parent = date_elem.parent
                    parent_text = parent.get_text(strip=True, separator=' ') if parent else str(date_elem)
                    print(f"    [{i}] {parent_text[:100]}")
        
        # 输出页面结构的关键部分
        print(f"\n📄 页面结构摘要")
        print("  整个<body>标签的子标签:")
        body = soup.body
        if body:
            for child in body.children:
                if hasattr(child, 'name') and child.name:
                    print(f"    - <{child.name} class='{child.get('class', [''])[0]}' id='{child.get('id', '')}'>")
        
        return soup
        
    except Exception as e:
        print(f"❌ 诊断失败: {e}")
        return None

def test_simple_parser(url):
    """测试一个简单的解析器"""
    print(f"\n🧪 测试简单解析器")
    print("-" * 60)
    
    headers = {'User-Agent': 'Mozilla/5.0'}
    resp = requests.get(url, headers=headers, timeout=10)
    resp.encoding = 'utf-8'
    soup = BeautifulSoup(resp.text, 'html.parser')
    
    # 最简单的解析策略：查找所有可能是政策项的容器
    candidates = []
    
    # 策略1: 查找有链接和日期的<li>元素
    all_li = soup.find_all('li')
    for li in all_li:
        links = li.find_all('a')
        if links:
            # 查找日期（根据您提供的结构）
            date_spans = li.find_all(string=re.compile(r'\d{4}-\d{2}-\d{2}'))
            if date_spans or li.find('p', class_=re.compile(r'cwrq|date')):
                title = links[0].get_text(strip=True)
                href = links[0].get('href', '')
                date_text = date_spans[0] if date_spans else "未知日期"
                
                if title and 'content.html' in href:
                    candidates.append({
                        'title': title,
                        'url': href if href.startswith('http') else f"https://fgk.chinatax.gov.cn{href}",
                        'date': str(date_text)
                    })
    
    print(f"找到 {len(candidates)} 个政策项")
    
    if candidates:
        print("\n📋 解析结果示例:")
        for i, item in enumerate(candidates[:5]):
            print(f"  [{i+1}] {item['title'][:60]}...")
            print(f"      日期: {item['date']}")
            print(f"      URL: {item['url'][:80]}...")
    
    return candidates

def create_fixed_crawler():
    """根据诊断结果创建修复版爬虫"""
    print(f"\n🔧 创建修复版爬虫代码")
    print("-" * 60)
    
    fixed_code = '''
class FixedTaxCrawler:
    """修复版爬虫 - 使用更通用的选择器"""
    
    def parse_list_page(self, html, list_url):
        """修复的列表页解析方法"""
        from bs4 import BeautifulSoup
        import re
        from urllib.parse import urljoin
        
        soup = BeautifulSoup(html, 'html.parser')
        policy_links = []
        base_url = "https://fgk.chinatax.gov.cn"
        
        # 策略1: 直接查找所有包含政策链接的<a>标签
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link['href']
            text = link.get_text(strip=True)
            
            # 筛选条件：链接包含content.html，且标题有一定长度
            if ('content.html' in href or '/zcfgk/c100009/' in href) and len(text) > 10:
                # 查找可能的发布日期（在同一父元素内）
                parent = link.parent
                date = None
                
                # 查找日期文本
                date_match = re.search(r'\\d{4}-\\d{2}-\\d{2}', parent.get_text() if parent else '')
                if date_match:
                    date = date_match.group(0)
                
                # 构建完整URL
                if href.startswith('/'):
                    full_url = urljoin(base_url, href)
                else:
                    full_url = href
                
                policy_links.append({
                    'title': text,
                    'url': full_url,
                    'publish_date': date or '未知',
                    'source_url': list_url
                })
        
        # 去重
        unique_links = []
        seen_urls = set()
        for link in policy_links:
            if link['url'] not in seen_urls:
                seen_urls.add(link['url'])
                unique_links.append(link)
        
        print(f"解析到 {len(unique_links)} 个政策链接")
        return unique_links
    
    def run_test(self):
        """测试方法"""
        test_url = "https://fgk.chinatax.gov.cn/zcfgk/c100009/listflfg_fg.html"
        # 这里应该添加获取页面的代码
        # html = self.fetch_page(test_url)
        # links = self.parse_list_page(html, test_url)
        # print(f"测试结果: 找到 {len(links)} 个链接")
'''
    
    print("已生成修复代码框架。关键改进:")
    print("1. 使用更通用的链接查找策略")
    print("2. 基于URL模式('content.html')筛选政策链接")
    print("3. 使用正则表达式提取日期")
    print("4. 自动处理URL路径")
    
    return fixed_code

def main():
    """主诊断程序"""
    print("=" * 70)
    print("国家税务总局法规库爬虫诊断工具")
    print("=" * 70)
    
    # 测试的URL
    test_urls = [
        "https://fgk.chinatax.gov.cn/zcfgk/c100009/listflfg_fg.html",  # 法律
        "https://fgk.chinatax.gov.cn/zcfgk/c100010/listflfg_fg.html",  # 行政法规
    ]
    
    for url in test_urls[:1]:  # 先测试第一个
        # 运行诊断
        diagnose_list_page(url)
        
        # 测试简单解析器
        test_simple_parser(url)
        
        # 提供修复建议
        fixed_code = create_fixed_crawler()
        
        # 询问是否保存修复代码
        save = input("\n💾 是否将修复代码保存到文件? (y/n): ")
        if save.lower() == 'y':
            with open('tax_crawler_fixed.py', 'w', encoding='utf-8') as f:
                f.write(fixed_code)
            print("✅ 修复代码已保存到 'tax_crawler_fixed.py'")
        
        # 只测试第一个URL
        break
    
    print("\n" + "=" * 70)
    print("诊断完成！请根据上面的输出:")
    print("1. 查看实际页面结构")
    print("2. 确定正确的选择器")
    print("3. 使用提供的修复代码框架修改爬虫")
    print("=" * 70)

if __name__ == "__main__":
    main()