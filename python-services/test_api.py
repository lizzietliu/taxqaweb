#!/usr/bin/env python3
import requests
import json
import time
import random
from datetime import datetime
import os
import logging
import re

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('requests_crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def test_api():
    """测试API是否可用"""
    url = "https://12366.chinatax.gov.cn/nszx/onlinemessage/detail"
    
    # 测试几个ID
    test_ids = [
        "82faa03f6b174f1ca3226b2bafdf5558",
        "ccd71bfd77b1434bba0abcbfed5ed912"
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    for test_id in test_ids:
        try:
            params = {'id': test_id}
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            print(f"\n测试ID: {test_id}")
            print(f"状态码: {response.status_code}")
            print(f"响应大小: {len(response.text)} 字节")
            print(f"编码: {response.encoding}")
            
            # 检查内容
            if response.status_code == 200:
                content = response.text
                if len(content) > 1000:
                    # 尝试提取一些信息
                    title_match = re.search(r'<h1[^>]*>(.*?)</h1>', content, re.DOTALL)
                    if title_match:
                        print(f"标题: {title_match.group(1).strip()[:100]}")
                    
                    # 检查是否有表格
                    if '<table' in content:
                        print("✓ 包含表格")
                    
                    # 保存测试文件
                    with open(f'test_{test_id}.html', 'w', encoding='utf-8') as f:
                        f.write(content)
                    print(f"✓ 保存到 test_{test_id}.html")
                else:
                    print("✗ 内容过短")
            else:
                print(f"✗ 请求失败: {response.status_code}")
                
        except Exception as e:
            print(f"✗ 测试异常: {e}")
        
        time.sleep(2)

if __name__ == "__main__":
    test_api()