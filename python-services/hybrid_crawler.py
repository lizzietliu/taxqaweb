#!/usr/bin/env python3
import json
import time
import random
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import os
import logging
from typing import Optional, Dict, List
import requests
from bs4 import BeautifulSoup

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('robust_crawler.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 全局的User-Agent列表
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0'
]

class RobustTaxCrawler:
    """稳健的税务爬虫 - 结合多种策略"""
    
    def __init__(self):
        self.base_url = "https://12366.chinatax.gov.cn/nszx/onlinemessage/detail?id="
        self.session_count = 0
        self.max_session_count = 50  # 每50个请求重启一次浏览器
        self.driver = None
        self.init_driver()
    
    def init_driver(self):
        """初始化浏览器驱动 - 使用最简配置"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        
        options = webdriver.ChromeOptions()
        
        # 基本配置 - 保持简单
        options.add_argument('--headless')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        
        # 随机选择User-Agent
        options.add_argument(f'--user-agent={random.choice(USER_AGENTS)}')
        
        # 禁用一些可能被检测的特征
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # 禁用图片加载，提高速度
        prefs = {"profile.managed_default_content_settings.images": 2}
        options.add_experimental_option("prefs", prefs)
        
        try:
            self.driver = webdriver.Chrome(options=options)
            
            # 设置超时
            self.driver.set_page_load_timeout(60)  # 60秒超时
            self.driver.set_script_timeout(30)
            
            # 执行脚本隐藏自动化痕迹
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            self.session_count = 0
            logger.info("初始化浏览器驱动")
            
        except Exception as e:
            logger.error(f"初始化浏览器失败: {e}")
            raise
    
    def try_direct_requests(self, message_id: str) -> Optional[Dict]:
        """尝试直接使用requests获取 - 更快更轻量"""
        url = f"{self.base_url}{message_id}"
        
        try:
            headers = {
                'User-Agent': random.choice(USER_AGENTS),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'max-age=0',
            }
            
            # 添加随机延迟
            time.sleep(random.uniform(1.0, 2.5))
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # 检查是否有错误页面
                page_text = soup.get_text()
                error_keywords = ['404', 'not found', 'error', '系统错误', '页面不存在']
                
                for keyword in error_keywords:
                    if keyword.lower() in page_text.lower():
                        logger.debug(f"requests检测到错误页面: {keyword}")
                        return None
                
                # 提取数据
                data = self.extract_from_soup(soup, message_id, url)
                
                if data and (data.get('question_content') or data.get('reply_content')):
                    data['extraction_method'] = 'requests'
                    return data
            
        except Exception as e:
            logger.debug(f"requests失败: {message_id}, {e}")
        
        return None
    
    def extract_from_soup(self, soup, message_id: str, url: str) -> Dict:
        """从BeautifulSoup对象提取数据"""
        data = {
            "message_id": message_id,
            "message_title": "",
            "message_time": "",
            "taxpayer_location": "",
            "question_content": "",
            "reply_agency": "",
            "reply_time": "",
            "reply_content": "",
            "source_url": url,
            "scraped_at": datetime.now().isoformat(),
            "extraction_method": ""
        }
        
        try:
            # 提取标题
            h1 = soup.find('h1')
            if h1:
                data['message_title'] = h1.get_text(strip=True)
            
            # 提取留言时间
            time_elem = soup.find('b', id='cjsj')
            if time_elem:
                data['message_time'] = time_elem.get_text(strip=True)
            
            # 提取表格数据
            table = soup.find('table', class_='tabform')
            if table:
                rows = table.find_all('tr')
                
                current_header = ""
                for row in rows:
                    th = row.find('th')
                    td = row.find('td')
                    
                    if th and td:
                        header_text = th.get_text(strip=True)
                        
                        # 根据表头提取数据
                        if '纳税人所属地' in header_text:
                            input_elem = td.find('input', id='nsrssd')
                            if input_elem:
                                data['taxpayer_location'] = input_elem.get('value', '').strip()
                            else:
                                data['taxpayer_location'] = td.get_text(strip=True)
                        
                        elif '问题内容' in header_text:
                            textarea = td.find('textarea')
                            if textarea:
                                data['question_content'] = textarea.get_text(strip=True)
                            else:
                                data['question_content'] = td.get_text(strip=True)
                        
                        elif '答复机构' in header_text:
                            input_elem = td.find('input')
                            if input_elem:
                                data['reply_agency'] = input_elem.get('value', '').strip()
                            else:
                                data['reply_agency'] = td.get_text(strip=True)
                        
                        elif '答复时间' in header_text:
                            input_elem = td.find('input')
                            if input_elem:
                                data['reply_time'] = input_elem.get('value', '').strip()
                            else:
                                data['reply_time'] = td.get_text(strip=True)
                        
                        elif '答复内容' in header_text:
                            textarea = td.find('textarea')
                            if textarea:
                                data['reply_content'] = textarea.get_text(strip=True)
                            else:
                                data['reply_content'] = td.get_text(strip=True)
        
        except Exception as e:
            logger.warning(f"解析HTML失败: {message_id}, {e}")
        
        return data
    
    def try_selenium_with_simple_check(self, message_id: str) -> Optional[Dict]:
        """使用selenium但简化检查"""
        url = f"{self.base_url}{message_id}"
        
        self.session_count += 1
        
        # 定期重启浏览器
        if self.session_count >= self.max_session_count:
            logger.info(f"达到最大请求数({self.max_session_count})，重启浏览器...")
            self.init_driver()
        
        try:
            logger.debug(f"使用selenium访问: {message_id}")
            
            # 访问页面
            self.driver.get(url)
            
            # 简单等待 - 不检查复杂条件
            time.sleep(random.uniform(3, 5))
            
            # 获取页面源码
            page_source = self.driver.page_source
            
            # 基本检查：页面是否太短
            if len(page_source) < 1000:
                logger.debug(f"页面内容过短: {message_id}")
                return None
            
            # 检查是否有明显的错误信息
            if any(keyword in page_source.lower() for keyword in ['404', 'not found', '系统错误', '页面不存在']):
                logger.debug(f"页面包含错误信息: {message_id}")
                return None
            
            # 使用BeautifulSoup解析
            soup = BeautifulSoup(page_source, 'html.parser')
            data = self.extract_from_soup(soup, message_id, url)
            
            if data and (data.get('question_content') or data.get('reply_content')):
                data['extraction_method'] = 'selenium'
                return data
            else:
                logger.debug(f"未提取到有效数据: {message_id}")
                return None
            
        except Exception as e:
            logger.debug(f"selenium访问失败: {message_id}, {e}")
            return None
    
    def crawl_message(self, message_id: str, max_retries: int = 2) -> Optional[Dict]:
        """爬取单个消息 - 混合策略"""
        
        strategies = [
            self.try_direct_requests,  # 首先尝试requests（更快）
            self.try_selenium_with_simple_check  # 然后尝试selenium
        ]
        
        for attempt in range(max_retries):
            for strategy_idx, strategy in enumerate(strategies):
                logger.debug(f"尝试策略 {strategy_idx+1}, 第{attempt+1}次重试: {message_id}")
                
                data = strategy(message_id)
                
                if data:
                    logger.info(f"策略{strategy_idx+1}成功: {message_id}")
                    return data
                
                # 策略间短暂延迟
                time.sleep(random.uniform(0.5, 1.5))
            
            # 重试前等待更长时间
            if attempt < max_retries - 1:
                wait_time = random.uniform(5, 10) * (attempt + 1)
                logger.info(f"第{attempt+1}次尝试失败，等待{wait_time:.1f}秒后重试: {message_id}")
                time.sleep(wait_time)
        
        logger.warning(f"所有策略均失败: {message_id}")
        return None
    
    def validate_data(self, data: Dict) -> bool:
        """验证数据有效性 - 放宽条件"""
        if not data:
            return False
        
        # 必须有message_id
        if not data.get('message_id'):
            return False
        
        # 至少要有问题或答复内容
        if not data.get('question_content') and not data.get('reply_content'):
            logger.debug(f"数据和答复内容都为空: {data.get('message_id')}")
            return False
        
        # 检查内容是否过短（可能是错误页面）
        question = data.get('question_content', '')
        reply = data.get('reply_content', '')
        
        if len(question) < 5 and len(reply) < 10:
            logger.debug(f"内容过短: {data.get('message_id')}")
            return False
        
        return True
    
    def run_crawler(self, id_file: str = 'hex_ids.txt',
                   output_file: str = 'tax_data_robust.jsonl',
                   progress_file: str = 'progress_robust.txt',
                   failed_file: str = 'failed_robust.txt',
                   start_index: int = 0,
                   batch_size: int = 100):
        """运行爬虫"""
        
        # 读取ID
        with open(id_file, 'r', encoding='utf-8') as f:
            all_ids = [line.strip() for line in f if line.strip()]
        
        logger.info(f"总共 {len(all_ids)} 个ID")
        
        # 加载进度
        processed_ids = set()
        if os.path.exists(progress_file):
            with open(progress_file, 'r', encoding='utf-8') as f:
                processed_ids = {line.strip() for line in f if line.strip()}
        
        # 加载失败ID（也跳过）
        if os.path.exists(failed_file):
            with open(failed_file, 'r', encoding='utf-8') as f:
                failed_ids = {line.strip() for line in f if line.strip()}
                processed_ids.update(failed_ids)
        
        logger.info(f"已处理 {len(processed_ids)} 个ID（成功+失败）")
        
        # 计算起始位置
        if start_index > 0:
            all_ids = all_ids[start_index:]
            logger.info(f"从第 {start_index+1} 个ID开始")
        
        success_count = 0
        failed_count = 0
        batch_start_time = time.time()
        
        try:
            with open(output_file, 'a', encoding='utf-8') as outfile, \
                 open(progress_file, 'a', encoding='utf-8') as progressfile, \
                 open(failed_file, 'a', encoding='utf-8') as failedfile:
                
                for i, message_id in enumerate(all_ids, 1):
                    global_i = i + start_index
                    
                    # 跳过已处理的
                    if message_id in processed_ids:
                        logger.info(f"跳过已处理: {message_id} ({global_i}/{len(all_ids) + start_index})")
                        continue
                    
                    logger.info(f"处理 {global_i}/{len(all_ids) + start_index}: {message_id}")
                    
                    # 爬取数据
                    data = self.crawl_message(message_id, max_retries=1)  # 只重试1次
                    
                    if data and self.validate_data(data):
                        # 保存数据
                        json.dump(data, outfile, ensure_ascii=False)
                        outfile.write('\n')
                        
                        # 记录进度
                        progressfile.write(f"{message_id}\n")
                        processed_ids.add(message_id)
                        
                        success_count += 1
                        
                        # 显示简短信息
                        title = data.get('message_title', '无标题')
                        if len(title) > 50:
                            title = title[:47] + '...'
                        logger.info(f"  成功: {title}")
                    else:
                        # 记录失败
                        failedfile.write(f"{message_id}\n")
                        processed_ids.add(message_id)
                        
                        failed_count += 1
                        logger.warning(f"  失败")
                    
                    # 批量统计
                    if i % batch_size == 0:
                        batch_time = time.time() - batch_start_time
                        avg_time = batch_time / batch_size
                        
                        logger.info(f"批次完成: 成功={success_count}, 失败={failed_count}")
                        logger.info(f"批次平均时间: {avg_time:.2f}秒/ID")
                        
                        # 休息一下
                        if i < len(all_ids):
                            rest_time = random.uniform(30, 60)
                            logger.info(f"休息 {rest_time:.1f} 秒...")
                            time.sleep(rest_time)
                        
                        batch_start_time = time.time()
                    
                    # 随机延迟
                    time.sleep(random.uniform(0.8, 2.0))
        
        except KeyboardInterrupt:
            logger.info("用户中断程序")
        except Exception as e:
            logger.error(f"运行异常: {e}")
        finally:
            # 关闭浏览器
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass
            
            # 输出统计
            total_processed = success_count + failed_count
            if total_processed > 0:
                success_rate = success_count / total_processed * 100
            else:
                success_rate = 0
            
            logger.info("=" * 60)
            logger.info(f"爬取完成!")
            logger.info(f"总共处理: {total_processed}")
            logger.info(f"成功: {success_count}")
            logger.info(f"失败: {failed_count}")
            logger.info(f"成功率: {success_rate:.2f}%")
            logger.info(f"数据文件: {output_file}")
            logger.info(f"进度文件: {progress_file}")
            logger.info(f"失败文件: {failed_file}")
            logger.info("=" * 60)

def main():
    """主函数"""
    import sys
    
    print("=" * 60)
    print("稳健版税务爬虫 v2.0")
    print("=" * 60)
    
    # 参数解析
    start_index = 0
    analyze = False
    
    if len(sys.argv) > 1:
        if sys.argv[1] == 'analyze':
            analyze = True
        else:
            try:
                start_index = int(sys.argv[1])
                print(f"将从第 {start_index+1} 个ID开始处理")
            except ValueError:
                print(f"参数错误: {sys.argv[1]}")
                return
    
    crawler = RobustTaxCrawler()
    
    if analyze:
        # 分析失败原因
        if not os.path.exists('failed_robust.txt'):
            print("没有失败记录")
            return
        
        with open('failed_robust.txt', 'r', encoding='utf-8') as f:
            failed_ids = [line.strip() for line in f if line.strip()]
        
        if not failed_ids:
            print("失败列表为空")
            return
        
        print(f"共有 {len(failed_ids)} 个失败ID")
        print("随机检查20个失败ID:")
        
        sample_ids = random.sample(failed_ids, min(20, len(failed_ids)))
        
        for i, message_id in enumerate(sample_ids, 1):
            print(f"\n{i}. ID: {message_id}")
            url = f"https://12366.chinatax.gov.cn/nszx/onlinemessage/detail?id={message_id}"
            
            try:
                headers = {'User-Agent': random.choice(USER_AGENTS)}
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code != 200:
                    print(f"  HTTP状态码: {response.status_code}")
                else:
                    print(f"  HTTP状态码: 200")
                    print(f"  页面大小: {len(response.text)} 字节")
                    
                    # 检查内容
                    if len(response.text) < 1000:
                        print("  页面内容过短")
                    elif '404' in response.text.lower():
                        print("  包含404错误")
                    elif 'not found' in response.text.lower():
                        print("  包含'not found'错误")
                    elif '系统错误' in response.text.lower():
                        print("  包含'系统错误'")
                    else:
                        print("  页面正常但可能解析失败")
                
            except requests.exceptions.Timeout:
                print("  访问超时")
            except Exception as e:
                print(f"  其他错误: {str(e)[:50]}")
            
            time.sleep(1)
    
    else:
        crawler.run_crawler(
            id_file='hex_ids.txt',
            output_file='tax_data_robust.jsonl',
            progress_file='progress_robust.txt',
            failed_file='failed_robust.txt',
            start_index=start_index,
            batch_size=50  # 较小的批次，便于监控
        )

if __name__ == "__main__":
    # 安装额外依赖
    # pip install requests beautifulsoup4
    main()