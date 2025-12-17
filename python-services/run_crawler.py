import json
import time
import random
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException, StaleElementReferenceException
import os
import logging
from typing import Optional, Dict, List, Set
from dataclasses import dataclass, asdict

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crawler.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class TaxMessage:
    """税务消息数据类"""
    message_id: str
    message_title: str = ""
    message_time: str = ""
    taxpayer_location: str = ""
    question_content: str = ""
    reply_agency: str = ""
    reply_time: str = ""
    reply_content: str = ""
    source_url: str = ""
    scraped_at: str = ""
    extraction_method: str = "selenium_js"
    
    def to_dict(self):
        return asdict(self)

class AdvancedTaxCrawler:
    """高级税务网站爬虫"""
    
    def __init__(self, headless=True, max_workers=1):
        """初始化爬虫"""
        self.driver = None
        self.headless = headless
        self.base_url = "https://12366.chinatax.gov.cn/nszx/onlinemessage/detail?id="
        self.max_workers = max_workers
        self.session_count = 0
        self.max_session_requests = 100  # 每个会话的最大请求数
        
    def create_driver(self):
        """创建新的WebDriver实例"""
        options = webdriver.ChromeOptions()
        
        if self.headless:
            options.add_argument('--headless=new')  # 使用新的headless模式
        
        # 基本配置
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-notifications')
        options.add_argument('--disable-popup-blocking')
        
        # 反反爬配置
        options.add_argument('--disable-web-security')
        options.add_argument('--allow-running-insecure-content')
        options.add_argument('--disable-features=IsolateOrigins,site-per-process')
        
        # 设置User-Agent
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
        options.add_argument(f'--user-agent={random.choice(user_agents)}')
        
        # 实验性选项
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # 禁用密码管理器等
        prefs = {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.default_content_setting_values.notifications": 2
        }
        options.add_experimental_option("prefs", prefs)
        
        try:
            driver = webdriver.Chrome(options=options)
            
            # 执行JavaScript来隐藏自动化痕迹
            driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': '''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                    Object.defineProperty(navigator, 'plugins', {
                        get: () => [1, 2, 3, 4, 5]
                    });
                    Object.defineProperty(navigator, 'languages', {
                        get: () => ['zh-CN', 'zh']
                    });
                '''
            })
            
            # 设置超时
            driver.set_page_load_timeout(45)
            driver.set_script_timeout(30)
            driver.implicitly_wait(5)  # 隐式等待
            
            self.session_count = 0
            logger.info("创建新的WebDriver实例")
            return driver
            
        except Exception as e:
            logger.error(f"创建WebDriver失败: {e}")
            raise
    
    def restart_driver(self):
        """重启WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("关闭旧的WebDriver")
            except:
                pass
        
        time.sleep(random.uniform(2, 5))
        self.driver = self.create_driver()
    
    def check_page_status(self, driver) -> bool:
        """检查页面状态，返回是否正常"""
        try:
            # 检查是否有错误提示
            page_source = driver.page_source.lower()
            
            error_keywords = [
                '系统繁忙', '系统错误', '页面错误', '404', 
                'not found', 'error', 'exception', '超时',
                'timeout', '无法访问', '访问失败', 'service unavailable',
                'bad gateway', 'gateway timeout', '503', '502', '500',
                '403 forbidden', 'access denied'
            ]
            
            for keyword in error_keywords:
                if keyword in page_source:
                    logger.warning(f"检测到页面异常: {keyword}")
                    return False
            
            # 检查页面标题是否异常
            title = driver.title.lower()
            if 'error' in title or '404' in title or '找不到' in title:
                return False
            
            # 检查是否有主要元素
            required_elements = [
                ".articletitle", 
                ".tabform", 
                "table",
                "textarea",
                "input"
            ]
            
            for selector in required_elements:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"检查页面状态失败: {e}")
            return False
    
    def safe_find_element(self, driver, by, value, timeout=10):
        """安全查找元素，避免异常"""
        try:
            element = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return element
        except Exception:
            return None
    
    def safe_get_attribute(self, element, attribute):
        """安全获取元素属性"""
        try:
            if element:
                value = element.get_attribute(attribute)
                return value.strip() if value else ""
        except StaleElementReferenceException:
            logger.warning("元素已过期")
        except Exception as e:
            logger.warning(f"获取属性失败: {e}")
        return ""
    
    def extract_data_advanced(self, driver, url, message_id) -> Optional[TaxMessage]:
        """高级数据提取方法"""
        try:
            # 智能等待页面加载
            wait_times = [3, 5, 8, 12]
            page_loaded = False
            
            for wait_time in wait_times:
                time.sleep(wait_time)
                
                if self.check_page_status(driver):
                    page_loaded = True
                    break
                else:
                    logger.warning(f"页面状态异常，等待{wait_time}秒后重试...")
                    driver.refresh()
            
            if not page_loaded:
                logger.error(f"页面无法正常加载: {message_id}")
                return None
            
            # 尝试滚动页面，触发可能的懒加载
            driver.execute_script("window.scrollTo(0, 300);")
            time.sleep(0.5)
            driver.execute_script("window.scrollTo(0, 600);")
            time.sleep(0.5)
            
            # 提取数据
            tax_message = TaxMessage(
                message_id=message_id,
                source_url=url,
                scraped_at=datetime.now().isoformat()
            )
            
            # 提取标题
            try:
                title_selectors = [
                    ".articletitle h1",
                    ".at-title h1",
                    "h1",
                    "div.articletitle > div > h1"
                ]
                for selector in title_selectors:
                    element = self.safe_find_element(driver, By.CSS_SELECTOR, selector, 5)
                    if element:
                        tax_message.message_title = element.text.strip()
                        break
            except Exception as e:
                logger.warning(f"提取标题失败: {e}")
            
            # 提取留言时间
            try:
                time_elements = driver.find_elements(By.XPATH, "//b[@id='cjsj']")
                if time_elements:
                    tax_message.message_time = time_elements[0].text.strip()
                else:
                    # 尝试其他方式
                    time_elements = driver.find_elements(By.XPATH, "//span[contains(text(), '留言时间')]")
                    for elem in time_elements:
                        if '留言时间' in elem.text:
                            time_text = elem.text.replace('留言时间：', '').replace('留言时间:', '').strip()
                            tax_message.message_time = time_text
                            break
            except Exception as e:
                logger.warning(f"提取留言时间失败: {e}")
            
            # 提取表格数据
            self.extract_table_data(driver, tax_message)
            
            # 如果表格数据不完整，尝试备用方法
            if not tax_message.question_content or not tax_message.reply_content:
                self.extract_fallback_data(driver, tax_message)
            
            # 验证数据
            if self.validate_data(tax_message):
                return tax_message
            else:
                logger.warning(f"数据验证失败: {message_id}")
                return None
            
        except Exception as e:
            logger.error(f"提取数据异常: {message_id}, {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def extract_table_data(self, driver, tax_message: TaxMessage):
        """提取表格数据"""
        try:
            # 查找所有表格行
            rows = driver.find_elements(By.XPATH, "//table[@class='tabform']//tr")
            
            for row in rows:
                try:
                    # 获取表头文本
                    th_elements = row.find_elements(By.TAG_NAME, "th")
                    if not th_elements:
                        continue
                    
                    header_text = th_elements[0].text.strip()
                    
                    # 获取对应的数据单元格
                    td_elements = row.find_elements(By.TAG_NAME, "td")
                    if not td_elements:
                        continue
                    
                    data_cell = td_elements[0]
                    
                    # 根据表头提取对应数据
                    if '纳税人所属地' in header_text:
                        inputs = data_cell.find_elements(By.TAG_NAME, "input")
                        if inputs:
                            tax_message.taxpayer_location = self.safe_get_attribute(inputs[0], "value")
                        else:
                            tax_message.taxpayer_location = data_cell.text.strip()
                    
                    elif '问题内容' in header_text:
                        textareas = data_cell.find_elements(By.TAG_NAME, "textarea")
                        if textareas:
                            tax_message.question_content = self.safe_get_attribute(textareas[0], "value")
                        else:
                            tax_message.question_content = data_cell.text.strip()
                    
                    elif '答复机构' in header_text:
                        inputs = data_cell.find_elements(By.TAG_NAME, "input")
                        if inputs:
                            tax_message.reply_agency = self.safe_get_attribute(inputs[0], "value")
                        else:
                            tax_message.reply_agency = data_cell.text.strip()
                    
                    elif '答复时间' in header_text:
                        inputs = data_cell.find_elements(By.TAG_NAME, "input")
                        if inputs:
                            tax_message.reply_time = self.safe_get_attribute(inputs[0], "value")
                        else:
                            tax_message.reply_time = data_cell.text.strip()
                    
                    elif '答复内容' in header_text:
                        textareas = data_cell.find_elements(By.TAG_NAME, "textarea")
                        if textareas:
                            tax_message.reply_content = self.safe_get_attribute(textareas[0], "value")
                        else:
                            tax_message.reply_content = data_cell.text.strip()
                            
                except StaleElementReferenceException:
                    continue
                except Exception as e:
                    logger.warning(f"处理表格行失败: {e}")
                    continue
                    
        except Exception as e:
            logger.warning(f"提取表格数据失败: {e}")
    
    def extract_fallback_data(self, driver, tax_message: TaxMessage):
        """备用数据提取方法"""
        try:
            # 查找所有文本区域
            textareas = driver.find_elements(By.TAG_NAME, "textarea")
            inputs = driver.find_elements(By.TAG_NAME, "input")
            
            # 智能分配问题和答复
            if len(textareas) >= 2:
                # 第一个textarea通常是问题
                if not tax_message.question_content:
                    tax_message.question_content = self.safe_get_attribute(textareas[0], "value")
                
                # 最后一个textarea通常是答复
                if not tax_message.reply_content:
                    tax_message.reply_content = self.safe_get_attribute(textareas[-1], "value")
            
            # 查找答复机构
            if not tax_message.reply_agency:
                for inp in inputs:
                    value = self.safe_get_attribute(inp, "value")
                    if value and ('税务局' in value or '税务' in value):
                        tax_message.reply_agency = value
                        break
            
            # 查找答复时间
            if not tax_message.reply_time:
                for inp in inputs:
                    value = self.safe_get_attribute(inp, "value")
                    if value and re.match(r'\d{4}-\d{2}-\d{2}', value):
                        tax_message.reply_time = value
                        break
                        
        except Exception as e:
            logger.warning(f"备用提取方法失败: {e}")
    
    def validate_data(self, tax_message: TaxMessage) -> bool:
        """验证数据有效性"""
        # 基本验证
        if not tax_message.message_id:
            return False
        
        # 至少要有问题或答复内容
        if not tax_message.question_content and not tax_message.reply_content:
            logger.warning(f"问题和答复内容都为空: {tax_message.message_id}")
            return False
        
        # 内容长度验证
        if tax_message.question_content and len(tax_message.question_content.strip()) < 5:
            logger.warning(f"问题内容过短: {tax_message.message_id}")
        
        if tax_message.reply_content and len(tax_message.reply_content.strip()) < 10:
            logger.warning(f"答复内容过短: {tax_message.message_id}")
        
        return True
    
    def crawl_with_retry(self, message_id: str, max_retries: int = 5) -> Optional[TaxMessage]:
        """带重试机制的爬取"""
        url = f"{self.base_url}{message_id}"
        
        for attempt in range(max_retries):
            try:
                self.session_count += 1
                
                # 定期重启driver
                if self.session_count >= self.max_session_requests:
                    logger.info(f"达到最大请求数({self.max_session_requests})，重启driver...")
                    self.restart_driver()
                
                logger.info(f"尝试 {attempt+1}/{max_retries}: {message_id}")
                
                # 随机延迟
                delay = random.uniform(1.0, 3.0) * (attempt + 1)
                time.sleep(delay)
                
                # 访问页面
                self.driver.get(url)
                
                # 提取数据
                tax_message = self.extract_data_advanced(self.driver, url, message_id)
                
                if tax_message:
                    logger.info(f"成功提取: {message_id}")
                    return tax_message
                else:
                    logger.warning(f"提取失败，准备重试: {message_id}")
                    
                    # 如果是最后一次尝试，记录失败
                    if attempt == max_retries - 1:
                        logger.error(f"所有重试均失败: {message_id}")
                        return None
                    
                    # 等待一段时间后重试
                    wait_time = random.uniform(5, 15)
                    logger.info(f"等待{wait_time:.1f}秒后重试...")
                    time.sleep(wait_time)
                    
                    # 重启driver后重试
                    self.restart_driver()
                    
            except TimeoutException:
                logger.error(f"请求超时: {message_id}")
                if attempt < max_retries - 1:
                    self.restart_driver()
                    continue
                else:
                    return None
                    
            except Exception as e:
                logger.error(f"爬取异常: {message_id}, 错误: {e}")
                if attempt < max_retries - 1:
                    self.restart_driver()
                    time.sleep(10)
                    continue
                else:
                    return None
        
        return None
    
    def load_ids(self, filename: str) -> List[str]:
        """加载ID列表"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                ids = [line.strip() for line in f if line.strip()]
            logger.info(f"加载了 {len(ids)} 个ID")
            return ids
        except FileNotFoundError:
            logger.error(f"文件不存在: {filename}")
            return []
        except Exception as e:
            logger.error(f"加载ID失败: {e}")
            return []
    
    def load_progress(self, progress_file: str = 'progress.txt') -> Set[str]:
        """加载进度"""
        processed_ids = set()
        if os.path.exists(progress_file):
            try:
                with open(progress_file, 'r', encoding='utf-8') as f:
                    processed_ids = {line.strip() for line in f if line.strip()}
                logger.info(f"加载了 {len(processed_ids)} 个已处理ID")
            except Exception as e:
                logger.error(f"加载进度失败: {e}")
        return processed_ids
    
    def save_progress(self, processed_ids: Set[str], progress_file: str = 'progress.txt'):
        """保存进度"""
        try:
            with open(progress_file, 'w', encoding='utf-8') as f:
                for id_ in sorted(processed_ids):
                    f.write(f"{id_}\n")
            logger.info(f"进度已保存到 {progress_file}")
        except Exception as e:
            logger.error(f"保存进度失败: {e}")
    
    def save_failed_ids(self, failed_ids: List[str], failed_file: str = 'failed_ids.txt'):
        """保存失败的ID"""
        try:
            with open(failed_file, 'a', encoding='utf-8') as f:
                for id_ in failed_ids:
                    f.write(f"{id_}\n")
            logger.info(f"失败的ID已保存到 {failed_file}")
        except Exception as e:
            logger.error(f"保存失败ID失败: {e}")
    
    def run(self, id_file: str = 'hex_ids.txt', 
            output_file: str = 'tax_messages.jsonl',
            start_index: int = 0,
            batch_size: int = 1000):
        """运行爬虫"""
        
        # 初始化driver
        self.driver = self.create_driver()
        
        # 加载ID
        all_ids = self.load_ids(id_file)
        if not all_ids:
            logger.error("没有可处理的ID")
            return
        
        # 加载进度
        processed_ids = self.load_progress()
        
        # 计算起始位置
        if start_index > 0:
            all_ids = all_ids[start_index:]
            logger.info(f"从第 {start_index+1} 个ID开始处理")
        
        successful = 0
        failed = 0
        failed_id_list = []
        
        try:
            with open(output_file, 'a', encoding='utf-8') as outfile:
                total = len(all_ids)
                
                for i, message_id in enumerate(all_ids, 1):
                    # 跳过已处理的
                    if message_id in processed_ids:
                        logger.info(f"跳过已处理ID: {message_id} ({i}/{total})")
                        continue
                    
                    logger.info(f"处理第 {i}/{total} 个ID: {message_id}")
                    
                    # 爬取数据
                    tax_message = self.crawl_with_retry(message_id, max_retries=3)
                    
                    if tax_message:
                        # 保存数据
                        json.dump(tax_message.to_dict(), outfile, ensure_ascii=False)
                        outfile.write('\n')
                        
                        # 更新进度
                        processed_ids.add(message_id)
                        successful += 1
                        
                        # 显示成功信息
                        title_preview = tax_message.message_title[:50] + "..." if len(tax_message.message_title) > 50 else tax_message.message_title
                        logger.info(f"  成功: {title_preview}")
                    else:
                        failed += 1
                        failed_id_list.append(message_id)
                        logger.warning(f"  失败")
                    
                    # 定期保存进度
                    if i % batch_size == 0:
                        self.save_progress(processed_ids)
                        logger.info(f"批次完成: 成功={successful}, 失败={failed}")
                        
                        # 休息一下
                        if i < total:
                            rest_time = random.uniform(30, 60)
                            logger.info(f"休息 {rest_time:.1f} 秒...")
                            time.sleep(rest_time)
                    
                    # 小延迟
                    time.sleep(random.uniform(0.3, 1.0))
        
        except KeyboardInterrupt:
            logger.info("\n用户中断程序")
        except Exception as e:
            logger.error(f"运行异常: {e}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            # 保存最终进度
            self.save_progress(processed_ids)
            
            # 保存失败的ID
            if failed_id_list:
                self.save_failed_ids(failed_id_list)
            
            # 关闭driver
            if self.driver:
                try:
                    self.driver.quit()
                    logger.info("WebDriver已关闭")
                except:
                    pass
            
            # 输出统计
            logger.info("=" * 60)
            logger.info(f"爬取完成!")
            logger.info(f"总共: {len(all_ids)}")
            logger.info(f"成功: {successful}")
            logger.info(f"失败: {failed}")
            logger.info(f"成功率: {successful/max(1, successful+failed)*100:.2f}%")
            logger.info(f"数据文件: {output_file}")
            logger.info(f"进度文件: progress.txt")
            logger.info("=" * 60)

def main():
    """主函数"""
    print("=" * 60)
    print("高级税务网站爬虫")
    print("=" * 60)
    
    # 解析命令行参数
    import sys
    start_index = 0
    
    if len(sys.argv) > 1:
        try:
            start_index = int(sys.argv[1])
            print(f"将从第 {start_index+1} 个ID开始处理")
        except ValueError:
            print("参数错误，请输入起始索引（从0开始）")
            return
    
    # 创建爬虫
    crawler = AdvancedTaxCrawler(
        headless=True,  # 设为False可显示浏览器界面
        max_workers=1
    )
    
    # 运行爬虫
    crawler.run(
        id_file='hex_ids.txt',
        output_file='tax_messages.jsonl',
        start_index=start_index,
        batch_size=500
    )

if __name__ == "__main__":
    main()