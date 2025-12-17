import requests
import json
import re

def debug_api_response():
    """
    调试API响应，查看实际返回的数据格式
    """
    print("调试API响应格式...")
    print("="*60)
    
    api_url = "https://12366.chinatax.gov.cn/nszx/onlinemessage/messagelist"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'X-Requested-With': 'XMLHttpRequest',
        'Origin': 'https://12366.chinatax.gov.cn',
        'Referer': 'https://12366.chinatax.gov.cn/nszx/onlinemessage/main',
        'Connection': 'keep-alive',
    }
    
    # 尝试第一页
    data = {'currentPage': 1}
    
    try:
        print(f"发送请求到: {api_url}")
        print(f"请求数据: {data}")
        
        response = requests.post(api_url, headers=headers, data=data, timeout=15)
        
        print(f"状态码: {response.status_code}")
        print(f"响应头: {response.headers.get('content-type', '未知')}")
        print(f"响应大小: {len(response.text)} 字符")
        
        # 尝试不同的解析方式
        print("\n尝试解析响应...")
        
        # 1. 尝试JSON解析
        try:
            json_data = response.json()
            print("✅ 成功解析为JSON")
            print(f"JSON数据结构: {type(json_data)}")
            
            # 显示JSON的键
            if isinstance(json_data, dict):
                print(f"JSON键: {list(json_data.keys())}")
                
                # 保存完整JSON
                with open("api_response.json", "w", encoding="utf-8") as f:
                    json.dump(json_data, f, ensure_ascii=False, indent=2)
                print("已保存完整JSON到 api_response.json")
                
                # 检查是否有data字段
                if 'data' in json_data:
                    data_content = json_data['data']
                    print(f"'data'字段类型: {type(data_content)}")
                    print(f"'data'字段长度: {len(str(data_content))}")
                    
                    # 如果是字符串，检查是否是HTML
                    if isinstance(data_content, str):
                        if '<' in data_content and '>' in data_content:
                            print("'data'字段包含HTML标签")
                            # 提取ID
                            ids = re.findall(r'detail\?id=([a-f0-9]{32})', data_content, re.IGNORECASE)
                            print(f"从data字段找到 {len(set(ids))} 个唯一ID")
                            
                            # 保存HTML
                            with open("api_data_html.html", "w", encoding="utf-8") as f:
                                f.write(data_content)
                            print("已保存data字段HTML到 api_data_html.html")
                        
                        # 显示前500字符
                        print(f"\ndata字段前500字符:")
                        print("-"*50)
                        print(data_content[:500])
                        print("-"*50)
                
                # 检查其他可能包含HTML的字段
                for key, value in json_data.items():
                    if key != 'data' and isinstance(value, str) and len(value) > 100:
                        if '<' in value and '>' in value:
                            print(f"字段 '{key}' 可能包含HTML")
                            ids = re.findall(r'detail\?id=([a-f0-9]{32})', value, re.IGNORECASE)
                            if ids:
                                print(f"  从 '{key}' 字段找到 {len(set(ids))} 个ID")
            
            elif isinstance(json_data, list):
                print(f"JSON是列表，长度: {len(json_data)}")
                print(f"第一个元素: {json_data[0] if json_data else '空列表'}")
                
        except json.JSONDecodeError:
            print("❌ 响应不是有效的JSON")
            
            # 2. 尝试作为文本分析
            text_content = response.text
            print(f"响应文本前1000字符:")
            print("-"*50)
            print(text_content[:1000])
            print("-"*50)
            
            # 检查是否是HTML
            if '<' in text_content and '>' in text_content:
                print("响应包含HTML标签")
                # 提取ID
                ids = re.findall(r'detail\?id=([a-f0-9]{32})', text_content, re.IGNORECASE)
                print(f"从响应中找到 {len(set(ids))} 个唯一ID")
                
                # 保存响应
                with open("api_response.html", "w", encoding="utf-8") as f:
                    f.write(text_content)
                print("已保存响应到 api_response.html")
        
        # 3. 检查响应中是否有ID
        all_ids = re.findall(r'detail\?id=([a-f0-9]{32})', response.text, re.IGNORECASE)
        unique_ids = list(set(all_ids))
        
        if unique_ids:
            print(f"\n✅ 总共在响应中找到 {len(unique_ids)} 个唯一ID")
            print("前10个ID:")
            for i, id_ in enumerate(unique_ids[:10], 1):
                print(f"  {i}. {id_}")
        else:
            print("\n❌ 响应中没有找到ID")
            
            # 检查是否有其他格式的ID
            print("搜索其他可能的ID格式...")
            # 尝试匹配32位十六进制字符串
            hex_pattern = r'[^a-f0-9]([a-f0-9]{32})[^a-f0-9]'
            hex_ids = re.findall(hex_pattern, response.text, re.IGNORECASE)
            if hex_ids:
                print(f"找到 {len(set(hex_ids))} 个32位十六进制字符串")
                print(f"示例: {hex_ids[0] if hex_ids else '无'}")
                
    except Exception as e:
        print(f"调试过程中出错: {e}")
        import traceback
        traceback.print_exc()

# 运行调试
debug_api_response()