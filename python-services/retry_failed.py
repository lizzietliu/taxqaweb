#!/usr/bin/env python3
import os
from advanced_tax_crawler import AdvancedTaxCrawler

def retry_failed_ids():
    """重试失败的ID"""
    
    if not os.path.exists('failed_ids.txt'):
        print("没有找到 failed_ids.txt 文件")
        return
    
    # 读取失败的ID
    with open('failed_ids.txt', 'r', encoding='utf-8') as f:
        failed_ids = [line.strip() for line in f if line.strip()]
    
    if not failed_ids:
        print("没有失败的ID需要重试")
        return
    
    print(f"找到 {len(failed_ids)} 个失败的ID")
    print("开始重试...")
    
    # 创建爬虫
    crawler = AdvancedTaxCrawler(headless=True)
    
    # 重试失败的ID
    success_count = 0
    retry_failed = []
    
    with open('tax_messages.jsonl', 'a', encoding='utf-8') as outfile:
        for i, message_id in enumerate(failed_ids, 1):
            print(f"重试 {i}/{len(failed_ids)}: {message_id}")
            
            # 爬取数据
            tax_message = crawler.crawl_with_retry(message_id, max_retries=5)
            
            if tax_message:
                # 保存数据
                json.dump(tax_message.to_dict(), outfile, ensure_ascii=False)
                outfile.write('\n')
                success_count += 1
                print(f"  重试成功")
            else:
                retry_failed.append(message_id)
                print(f"  重试失败")
    
    # 更新失败列表
    if retry_failed:
        with open('failed_ids.txt', 'w', encoding='utf-8') as f:
            for id_ in retry_failed:
                f.write(f"{id_}\n")
    
    print(f"\n重试完成!")
    print(f"成功: {success_count}")
    print(f"仍然失败: {len(retry_failed)}")
    
    # 关闭爬虫
    crawler.driver.quit()

if __name__ == "__main__":
    retry_failed_ids()