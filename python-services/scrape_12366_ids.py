import requests
import re
import time
import random
import os
import json

def hex_scraper_with_checkpoint(max_pages=4566, resume=True):
    """
    带断点续爬功能的十六进制ID提取器
    
    参数:
        max_pages: 最大爬取页数
        resume: 是否从上次中断的地方继续爬取
    """
    print(f"断点续爬爬虫启动，目标: {max_pages}页")
    
    api_url = "https://12366.chinatax.gov.cn/nszx/onlinemessage/messagelist"
    
    # 配置文件
    checkpoint_file = "checkpoint.json"
    ids_file = "hex_ids.txt"
    
    # 准备多个User-Agent
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'
    ]
    
    # 加载已有ID
    existing_ids = set()
    if os.path.exists(ids_file) and resume:
        try:
            with open(ids_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for line in lines:
                    # 支持多种格式: "ID" 或 "序号. ID" 或 "ID, 其他信息"
                    line = line.strip()
                    if line:
                        # 提取32位十六进制ID
                        hex_match = re.search(r'([a-f0-9]{32})', line, re.IGNORECASE)
                        if hex_match:
                            existing_ids.add(hex_match.group(1).lower())
            print(f"已加载 {len(existing_ids)} 个已有ID")
        except Exception as e:
            print(f"加载已有ID时出错: {e}")
    
    # 加载断点
    start_page = 1
    if resume and os.path.exists(checkpoint_file):
        try:
            with open(checkpoint_file, "r", encoding="utf-8") as f:
                checkpoint = json.load(f)
                start_page = checkpoint.get("last_page", 1) + 1
                print(f"从断点继续: 第 {start_page} 页开始")
        except Exception as e:
            print(f"加载断点时出错: {e}")
            start_page = 1
    
    # 如果已经爬完所有页，询问是否重新开始
    if start_page > max_pages:
        print("所有页面已爬取完成！")
        choice = input("是否重新爬取？(y/n): ")
        if choice.lower() == 'y':
            start_page = 1
            existing_ids = set()
            print("重新开始爬取...")
        else:
            print("退出程序")
            return list(existing_ids)
    
    all_ids = existing_ids.copy()
    error_count = 0
    max_errors = 5
    consecutive_empty_pages = 0
    max_empty_pages = 3  # 连续空页数达到此值停止
    
    # 创建爬取日志
    log_file = "crawl_log.txt"
    with open(log_file, "a", encoding="utf-8") as log:
        log.write(f"\n=== 爬取开始于 {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
    
    for page in range(start_page, max_pages + 1):
        print(f"第 {page}/{max_pages} 页...")
        
        # 保存断点
        checkpoint = {
            "last_page": page,
            "total_ids": len(all_ids),
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        with open(checkpoint_file, "w", encoding="utf-8") as f:
            json.dump(checkpoint, f, ensure_ascii=False, indent=2)
        
        # 随机选择User-Agent
        headers = {
            'User-Agent': random.choice(user_agents),
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'X-Requested-With': 'XMLHttpRequest',
            'Referer': 'https://12366.chinatax.gov.cn/nszx/onlinemessage/main',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        
        try:
            response = requests.post(
                api_url, 
                headers=headers, 
                data={'currentPage': page}, 
                timeout=20,
                verify=True
            )
            
            # 记录日志
            log_entry = f"第{page}页: 状态码={response.status_code}"
            
            if response.status_code == 200:
                hex_ids = re.findall(r'[^a-f0-9]([a-f0-9]{32})[^a-f0-9]', response.text, re.IGNORECASE)
                hex_ids = [id_.lower() for id_ in set(hex_ids)]  # 统一小写
                
                # 过滤已存在的ID
                new_ids = [id_ for id_ in hex_ids if id_ not in all_ids]
                
                if new_ids:
                    all_ids.update(new_ids)
                    unique_count = len(all_ids)
                    print(f"  找到 {len(hex_ids)} 个ID，其中 {len(new_ids)} 个新ID，累计 {unique_count} 个唯一ID")
                    consecutive_empty_pages = 0  # 重置空页计数
                    
                    # 追加新ID到文件
                    with open(ids_file, "a", encoding="utf-8") as f:
                        for id_ in new_ids:
                            f.write(f"{id_}\n")
                    
                    log_entry += f", 新ID数={len(new_ids)}, 累计={unique_count}"
                else:
                    print(f"  当前页没有新ID")
                    consecutive_empty_pages += 1
                    log_entry += f", 无新ID"
                    
                    # 检查是否到达最后一页
                    if consecutive_empty_pages >= max_empty_pages:
                        print(f"  连续 {max_empty_pages} 页没有新ID，可能已到达末尾，停止爬取")
                        log_entry += f", 连续空页停止"
                        
                        # 保存最终检查点
                        final_checkpoint = {
                            "last_page": page,
                            "total_ids": len(all_ids),
                            "status": "completed",
                            "completed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "reason": "连续空页"
                        }
                        with open(checkpoint_file, "w", encoding="utf-8") as f:
                            json.dump(final_checkpoint, f, ensure_ascii=False, indent=2)
                        break
                
            elif response.status_code == 403:
                print(f"  403错误，被服务器拒绝访问")
                log_entry += f", 403错误"
                error_count += 1
                
                if error_count >= max_errors:
                    print(f"  连续{max_errors}次错误，暂停爬取")
                    log_entry += f", 错误过多停止"
                    break
                    
                # 遇到403错误时，等待更长时间
                wait_time = 60 + random.randint(1, 60)
                print(f"  等待{wait_time}秒后重试...")
                time.sleep(wait_time)
                
                # 重新尝试当前页
                page -= 1
                continue
                
            else:
                print(f"  请求失败，状态码: {response.status_code}")
                log_entry += f", 失败状态码={response.status_code}"
                error_count += 1
                
                if error_count >= max_errors:
                    print(f"  连续{max_errors}次错误，暂停爬取")
                    log_entry += f", 错误过多停止"
                    break
                    
                # 等待后继续
                time.sleep(10)
                continue
            
            # 记录日志
            with open(log_file, "a", encoding="utf-8") as log:
                log.write(log_entry + "\n")
            
            # 随机延迟，避免请求过于频繁
            delay = 3 + random.uniform(1, 5)
            time.sleep(delay)
            
            # 每10页显示一次进度
            if page % 10 == 0:
                progress = (page - start_page + 1) / (max_pages - start_page + 1) * 100
                print(f"  进度: {progress:.1f}% ({page}/{max_pages})")
                
                # 保存进度报告
                progress_file = f"progress_page_{page}.txt"
                with open(progress_file, "w", encoding="utf-8") as pf:
                    pf.write(f"当前页数: {page}\n")
                    pf.write(f"累计ID数: {len(all_ids)}\n")
                    pf.write(f"进度: {progress:.1f}%\n")
                    pf.write(f"时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                
        except requests.exceptions.Timeout:
            print(f"  请求超时")
            with open(log_file, "a", encoding="utf-8") as log:
                log.write(f"第{page}页: 请求超时\n")
            error_count += 1
            time.sleep(15)
            
        except requests.exceptions.ConnectionError:
            print(f"  连接错误")
            with open(log_file, "a", encoding="utf-8") as log:
                log.write(f"第{page}页: 连接错误\n")
            error_count += 1
            time.sleep(20)
            
        except Exception as e:
            print(f"  未知错误: {e}")
            with open(log_file, "a", encoding="utf-8") as log:
                log.write(f"第{page}页: 错误 {str(e)}\n")
            error_count += 1
            time.sleep(10)
            
            if error_count >= max_errors:
                print(f"  连续{max_errors}次错误，暂停爬取")
                break
    
    # 处理最终结果
    unique_ids = list(all_ids)
    unique_ids.sort()  # 按字母顺序排序
    
    # 更新最终检查点
    final_checkpoint = {
        "last_page": min(page, max_pages),
        "total_ids": len(unique_ids),
        "status": "completed",
        "completed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_pages_crawled": page - start_page + 1
    }
    with open(checkpoint_file, "w", encoding="utf-8") as f:
        json.dump(final_checkpoint, f, ensure_ascii=False, indent=2)
    
    if unique_ids:
        print(f"\n✅ 爬取完成! 总共爬取 {page - start_page + 1} 页")
        print(f"找到 {len(unique_ids)} 个唯一ID")
        
        # 保存格式化结果（带序号）
        formatted_file = "formatted_hex_ids.txt"
        with open(formatted_file, "w", encoding="utf-8") as f:
            for i, id_ in enumerate(unique_ids, 1):
                f.write(f"{i:4d}. {id_}\n")
                f.write(f"     链接: https://12366.chinatax.gov.cn/nszx/onlinemessage/detail?id={id_}\n\n")
        
        print(f"已保存格式化结果到 {formatted_file}")
        print(f"ID列表已保存到 {ids_file}")
        
        # 生成统计报告
        stats_file = "crawl_statistics.txt"
        with open(stats_file, "w", encoding="utf-8") as f:
            f.write(f"=== 爬取统计报告 ===\n")
            f.write(f"开始时间: {checkpoint.get('timestamp', 'N/A')}\n")
            f.write(f"完成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"爬取页数: {page - start_page + 1}\n")
            f.write(f"总ID数量: {len(unique_ids)}\n")
            f.write(f"开始页码: {start_page}\n")
            f.write(f"结束页码: {page}\n")
            f.write(f"错误次数: {error_count}\n")
        
        print(f"统计报告已保存到 {stats_file}")
        
        # 显示示例
        print("\nID示例 (前5个):")
        for i, id_ in enumerate(unique_ids[:5], 1):
            print(f"  {i}. {id_}")
    
    # 记录结束日志
    with open(log_file, "a", encoding="utf-8") as log:
        log.write(f"=== 爬取结束于 {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
        log.write(f"总ID数: {len(unique_ids)}\n")
        log.write(f"总页数: {page - start_page + 1}\n\n")
    
    return unique_ids


def resume_crawl():
    """恢复爬取函数"""
    print("恢复爬取选项:")
    print("1. 从上次中断的地方继续")
    print("2. 重新开始爬取")
    print("3. 查看当前进度")
    print("4. 退出")
    
    choice = input("请选择 (1-4): ")
    
    if choice == "1":
        print("从上次中断的地方继续爬取...")
        return hex_scraper_with_checkpoint(max_pages=4566, resume=True)
    elif choice == "2":
        confirm = input("确定要重新开始爬取吗？这将清空已有数据。(y/n): ")
        if confirm.lower() == 'y':
            # 删除旧文件
            for file in ["checkpoint.json", "hex_ids.txt", "formatted_hex_ids.txt"]:
                if os.path.exists(file):
                    os.remove(file)
            print("重新开始爬取...")
            return hex_scraper_with_checkpoint(max_pages=4566, resume=False)
        else:
            print("取消操作")
            return []
    elif choice == "3":
        # 显示当前进度
        if os.path.exists("checkpoint.json"):
            with open("checkpoint.json", "r", encoding="utf-8") as f:
                checkpoint = json.load(f)
                print(f"\n当前进度:")
                print(f"  最后爬取页: {checkpoint.get('last_page', 0)}")
                print(f"  累计ID数: {checkpoint.get('total_ids', 0)}")
                print(f"  状态: {checkpoint.get('status', 'unknown')}")
                print(f"  时间: {checkpoint.get('timestamp', 'N/A')}")
        else:
            print("没有找到进度文件")
        
        if os.path.exists("hex_ids.txt"):
            with open("hex_ids.txt", "r", encoding="utf-8") as f:
                lines = f.readlines()
                print(f"  已保存ID数: {len(lines)}")
        
        input("\n按回车键继续...")
        return resume_crawl()
    elif choice == "4":
        print("退出程序")
        return []
    else:
        print("无效选择，请重试")
        return resume_crawl()


# 主程序
if __name__ == "__main__":
    print("=" * 50)
    print("      税务网站十六进制ID爬取工具")
    print("=" * 50)
    print()
    
    # 检查是否有断点文件
    if os.path.exists("checkpoint.json"):
        print("检测到上次爬取中断，可以使用恢复功能")
    
    # 运行爬虫
    ids = resume_crawl()
    
    if ids:
        print(f"\n爬取完成！共获取 {len(ids)} 个ID")
        print(f"结果保存在: formatted_hex_ids.txt")
        print(f"原始ID列表: hex_ids.txt")
        print(f"进度日志: crawl_log.txt")