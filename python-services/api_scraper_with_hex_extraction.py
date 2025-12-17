import requests
import re
import time
import json
from datetime import datetime

def extract_hex_ids_from_json(json_data):
    """
    从JSON数据中提取32位十六进制字符串作为ID
    """
    ids = []
    
    # 方法1: 递归搜索JSON中的所有32位十六进制字符串
    def search_in_obj(obj):
        found = []
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                # 检查键名是否包含"id"
                if 'id' in key.lower():
                    if isinstance(value, str) and re.match(r'^[a-f0-9]{32}$', value, re.IGNORECASE):
                        found.append(value)
                # 递归搜索值
                found.extend(search_in_obj(value))
                
        elif isinstance(obj, list):
            for item in obj:
                found.extend(search_in_obj(item))
                
        elif isinstance(obj, str):
            # 在字符串中搜索32位十六进制
            hex_matches = re.findall(r'[^a-f0-9]([a-f0-9]{32})[^a-f0-9]', obj, re.IGNORECASE)
            found.extend(hex_matches)
            
        return found
    
    ids = search_in_obj(json_data)
    
    # 方法2: 如果方法1没找到，尝试直接搜索整个JSON字符串
    if not ids:
        json_str = json.dumps(json_data)
        ids = re.findall(r'[^a-f0-9]([a-f0-9]{32})[^a-f0-9]', json_str, re.IGNORECASE)
    
    # 去重
    return list(set(ids))

def api_scraper_with_hex_extraction(total_pages=20):
    """
    从API JSON响应中提取32位十六进制字符串作为ID
    """
    print(f"开始API爬取，目标: {total_pages}页")
    print("="*60)
    
    api_url = "https://12366.chinatax.gov.cn/nszx/onlinemessage/messagelist"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'X-Requested-With': 'XMLHttpRequest',
        'Origin': 'https://12366.chinatax.gov.cn',
        'Referer': 'https://12366.chinatax.gov.cn/nszx/onlinemessage/main',
    }
    
    all_ids = []
    session = requests.Session()
    session.headers.update(headers)
    
    for page in range(1, total_pages + 1):
        print(f"正在获取第 {page} 页...")
        
        data = {'currentPage': page}
        
        try:
            response = session.post(api_url, data=data, timeout=15)
            
            if response.status_code != 200:
                print(f"  请求失败: {response.status_code}")
                # 尝试继续下一页
                continue
            
            try:
                json_data = response.json()
            except json.JSONDecodeError:
                print(f"  响应不是有效的JSON")
                # 保存响应用于调试
                with open(f"error_page_{page}.txt", "w", encoding="utf-8") as f:
                    f.write(response.text)
                continue
            
            # 提取32位十六进制字符串作为ID
            page_ids = extract_hex_ids_from_json(json_data)
            
            if page_ids:
                all_ids.extend(page_ids)
                unique_count = len(set(all_ids))
                print(f"  成功! 找到 {len(page_ids)} 个ID，累计 {unique_count} 个唯一ID")
                
                # 显示找到的ID（如果是第一页）
                if page == 1:
                    print(f"  第一页ID示例: {page_ids[:3]}")
            else:
                print(f"  第 {page} 页没有找到ID")
                
                # 检查是否还有更多页
                if 'maxPage' in json_data:
                    max_page = json_data['maxPage']
                    if page >= max_page:
                        print(f"  已达到最大页数 {max_page}，停止爬取")
                        break
                else:
                    # 如果没有maxPage字段，但返回空数据，可能已到最后一页
                    if page > 1:
                        print(f"  可能已到最后一页，停止爬取")
                        break
            
            # 延迟，避免请求过快
            time.sleep(1.5)
            
        except Exception as e:
            print(f"  第 {page} 页出错: {e}")
            # 继续尝试下一页
            continue
    
    # 处理结果
    unique_ids = list(set(all_ids))
    
    print(f"\n" + "="*60)
    print(f"爬取完成!")
    print(f"成功获取 {len(all_ids)} 个ID（去重前）")
    print(f"总共找到 {len(unique_ids)} 个唯一ID")
    
    if unique_ids:
        # 保存结果
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"hex_api_ids_{len(unique_ids)}_{timestamp}.txt"
        
        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"# 从API JSON中提取32位十六进制字符串作为ID\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 总页数尝试: {total_pages}\n")
            f.write(f"# 总ID数: {len(unique_ids)}\n")
            f.write("="*50 + "\n\n")
            
            # 按字母顺序排序ID
            sorted_ids = sorted(unique_ids)
            
            for i, id_ in enumerate(sorted_ids, 1):
                f.write(f"{i:4d}. {id_}\n")
                
                # 每5个ID添加一行完整URL
                if i % 5 == 0:
                    url = f"https://12366.chinatax.gov.cn/nszx/onlinemessage/detail?id={id_}"
                    f.write(f"    详情页: {url}\n\n")
        
        print(f"结果已保存到: {filename}")
        
        # 同时保存为CSV格式
        csv_filename = f"hex_api_ids_{len(unique_ids)}_{timestamp}.csv"
        with open(csv_filename, "w", encoding="utf-8-sig") as f:
            f.write("序号,ID,详情页链接\n")
            for i, id_ in enumerate(sorted_ids, 1):
                url = f"https://12366.chinatax.gov.cn/nszx/onlinemessage/detail?id={id_}"
                f.write(f"{i},{id_},{url}\n")
        
        print(f"CSV格式已保存到: {csv_filename}")
        
        # 显示统计信息
        print("\n" + "="*60)
        print("统计摘要:")
        print(f"  文件名: {filename}")
        print(f"  ID数量: {len(unique_ids)}")
        print(f"  生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 显示一些ID
        print("\n前10个ID:")
        for i, id_ in enumerate(sorted_ids[:10], 1):
            print(f"  {i:2d}. {id_}")
        
        if len(sorted_ids) > 10:
            print(f"  ... 还有 {len(sorted_ids)-10} 个ID")
        
        # 验证ID格式
        print("\nID格式验证:")
        print(f"  所有ID都是32位十六进制: {all(re.match(r'^[a-f0-9]{32}$', id_, re.IGNORECASE) for id_ in sorted_ids)}")
        print(f"  ID长度分布: 全部 {len(sorted_ids[0]) if sorted_ids else 0} 位")
        
    else:
        print("❌ 没有找到任何ID")
    
    return unique_ids

# 运行爬虫
if __name__ == "__main__":
    # 先尝试爬取5页看看效果
    ids = api_scraper_with_hex_extraction(total_pages=5)
    
    if ids:
        # 如果成功，可以尝试爬取更多页
        print("\n" + "="*60)
        print("第一阶段成功！是否继续爬取更多页？")
        
        # 根据maxPage信息决定爬取多少页
        # 这里我们尝试再爬取10页
        more_ids = api_scraper_with_hex_extraction(total_pages=10)
        
        # 合并结果
        all_ids = list(set(ids + more_ids))
        print(f"\n合并所有结果: {len(all_ids)} 个唯一ID")