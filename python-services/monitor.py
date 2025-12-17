#!/usr/bin/env python3
import os
import time
from datetime import datetime

def monitor_progress():
    """监控爬虫进度"""
    print("=" * 60)
    print("爬虫进度监控")
    print("=" * 60)
    
    while True:
        try:
            # 检查文件
            files = {
                'ID文件': 'hex_ids.txt',
                '数据文件': 'tax_messages.jsonl',
                '进度文件': 'progress.txt',
                '失败ID文件': 'failed_ids.txt',
                '日志文件': 'crawler.log'
            }
            
            for name, filepath in files.items():
                if os.path.exists(filepath):
                    size = os.path.getsize(filepath)
                    if filepath == 'tax_messages.jsonl':
                        # 计算行数
                        with open(filepath, 'r', encoding='utf-8') as f:
                            lines = sum(1 for _ in f)
                        print(f"{name}: {lines} 行 ({size:,} 字节)")
                    elif filepath == 'hex_ids.txt':
                        with open(filepath, 'r', encoding='utf-8') as f:
                            lines = sum(1 for _ in f)
                        print(f"{name}: {lines} 行 ({size:,} 字节)")
                    elif filepath == 'progress.txt':
                        with open(filepath, 'r', encoding='utf-8') as f:
                            lines = sum(1 for _ in f)
                        print(f"{name}: {lines} 行 ({size:,} 字节)")
                    else:
                        print(f"{name}: {size:,} 字节")
                else:
                    print(f"{name}: 不存在")
            
            print("-" * 40)
            
            # 显示当前时间
            print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 检查日志最后几行
            if os.path.exists('crawler.log'):
                with open('crawler.log', 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if lines:
                        print("日志最后5行:")
                        for line in lines[-5:]:
                            print(f"  {line.strip()}")
            
            print("=" * 60)
            print("按 Ctrl+C 退出监控")
            print()
            
            # 等待5秒
            time.sleep(5)
            
        except KeyboardInterrupt:
            print("\n监控结束")
            break
        except Exception as e:
            print(f"监控错误: {e}")
            time.sleep(10)

if __name__ == "__main__":
    monitor_progress()