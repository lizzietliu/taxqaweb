import json
import time
import random
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
import os
import logging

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

class TaxMessageCrawler:
    def __init__(self, headless=True):
        """初始化爬虫"""
        self.driver = self.setup_driver(headless)
        self.base_url = "https://12366.chinatax.gov.cn/nszx/onlinemessage/detail?id="
        
    def setup_driver(self, headless=True):
        """设置Selenium WebDriver"""
        options = webdriver.ChromeOptions()
        
        if headless:
            options.add_argument('--headless')
        
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # 添加更多选项提高稳定性
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-notifications')
        options.add_argument('--disable-popup-blocking')
        
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        try:
            driver = webdriver.Chrome(options=options)
            driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            # 设置页面加载超时
            driver.set_page_load_timeout(30)
            driver.set_script_timeout(30)
            
            return driver
        except Exception as e:
            logger.error(f"初始化WebDriver失败: {e}")
            raise
    
    def extract_data_with_retry(self, url, message_id, max_retries=3):
        """带重试机制的数据提取"""
        for attempt in range(max_retries):
            try:
                logger.info(f"尝试 {attempt+1}/{max_retries}: {message_id}")
                
                # 随机延迟，避免请求过于频繁
                time.sleep(random.uniform(1.5, 3.5))
                
                data = self.extract_single_page(url, message_id)
                if data:
                    return data
                    
            except TimeoutException:
                logger.warning(f"尝试 {attempt+1} 超时: {message_id}")
                if attempt < max_retries - 1:
                    time.sleep(5 * (attempt + 1))  # 递增延迟
                    continue
                else:
                    logger.error(f"所有重试均失败: {message_id}")
                    return None
            except Exception as e:
                logger.error(f"尝试 {attempt+1} 出错: {message_id}, 错误: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(3 * (attempt + 1))
                    continue
                else:
                    return None
        
        return None
    
    def extract_single_page(self, url, message_id):
        """从单个页面提取数据"""
        try:
            self.driver.get(url)
            
            # 使用更灵活的等待条件
            WebDriverWait(self.driver, 20).until(
                lambda driver: driver.execute_script('return document.readyState') == 'complete'
            )
            
            # 等待关键元素出现
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".articletitle, .tabform, table"))
            )
            
            # 如果页面有错误提示，跳过
            page_text = self.driver.page_source
            if "系统繁忙" in page_text or "错误" in page_text or "404" in page_text:
                logger.warning(f"页面异常: {message_id}")
                return None
            
            # 提取标题
            try:
                title_element = self.driver.find_element(By.CSS_SELECTOR, ".articletitle h1")
                message_title = title_element.text.strip()
            except NoSuchElementException:
                message_title = ""
            
            # 提取留言时间
            try:
                message_time_element = self.driver.find_element(By.ID, "cjsj")
                message_time = message_time_element.text.strip()
            except NoSuchElementException:
                message_time = ""
            
            # 提取纳税人所属地
            try:
                taxpayer_location_element = self.driver.find_element(By.ID, "nsrssd")
                taxpayer_location = taxpayer_location_element.get_attribute("value")
                if taxpayer_location:
                    taxpayer_location = taxpayer_location.strip()
                else:
                    taxpayer_location = ""
            except NoSuchElementException:
                taxpayer_location = ""
            
            # 提取问题内容
            question_content = ""
            try:
                # 尝试多种选择器
                question_selectors = [
                    "//th[contains(text(), '问题内容')]/following-sibling::td//textarea",
                    "//th[contains(., '问题内容')]/following-sibling::td//textarea",
                    "//td[preceding-sibling::th[contains(text(), '问题内容')]]//textarea"
                ]
                
                for selector in question_selectors:
                    try:
                        element = self.driver.find_element(By.XPATH, selector)
                        question_content = element.get_attribute("value").strip()
                        if question_content:
                            break
                    except:
                        continue
                        
                if not question_content:
                    # 尝试直接查找所有textarea
                    textareas = self.driver.find_elements(By.TAG_NAME, "textarea")
                    if len(textareas) >= 1:
                        question_content = textareas[0].get_attribute("value").strip()
                        
            except Exception as e:
                logger.warning(f"提取问题内容失败: {message_id}, {e}")
            
            # 提取答复机构
            reply_agency = ""
            try:
                reply_agency_selectors = [
                    "//th[contains(text(), '答复机构')]/following-sibling::td//input",
                    "//input[contains(@value, '税务局')]"
                ]
                
                for selector in reply_agency_selectors:
                    try:
                        element = self.driver.find_element(By.XPATH, selector)
                        reply_agency = element.get_attribute("value").strip()
                        if reply_agency:
                            break
                    except:
                        continue
            except:
                reply_agency = ""
            
            # 提取答复时间
            reply_time = ""
            try:
                reply_time_selectors = [
                    "//th[contains(text(), '答复时间')]/following-sibling::td//input",
                    "//input[@value and contains(@value, '-') and string-length(@value)=10]"
                ]
                
                for selector in reply_time_selectors:
                    try:
                        element = self.driver.find_element(By.XPATH, selector)
                        reply_time = element.get_attribute("value").strip()
                        if reply_time and len(reply_time) == 10:
                            break
                    except:
                        continue
            except:
                reply_time = ""
            
            # 提取答复内容
            reply_content = ""
            try:
                reply_content_selectors = [
                    "//th[contains(text(), '答复内容')]/following-sibling::td//textarea",
                    "//td[preceding-sibling::th[contains(text(), '答复内容')]]//textarea"
                ]
                
                for selector in reply_content_selectors:
                    try:
                        element = self.driver.find_element(By.XPATH, selector)
                        reply_content = element.get_attribute("value").strip()
                        if reply_content:
                            break
                    except:
                        continue
                        
                if not reply_content:
                    # 尝试查找最后一个textarea
                    textareas = self.driver.find_elements(By.TAG_NAME, "textarea")
                    if len(textareas) >= 2:
                        reply_content = textareas[-1].get_attribute("value").strip()
                        
            except Exception as e:
                logger.warning(f"提取答复内容失败: {message_id}, {e}")
            
            # 构建数据字典
            data = {
                "message_id": message_id,
                "message_title": message_title,
                "message_time": message_time,
                "taxpayer_location": taxpayer_location,
                "question_content": question_content,
                "reply_agency": reply_agency,
                "reply_time": reply_time,
                "reply_content": reply_content,
                "source_url": url,
                "scraped_at": datetime.now().isoformat(),
                "extraction_method": "selenium_js"
            }
            
            # 验证数据完整性
            if not question_content and not reply_content:
                logger.warning(f"数据可能不完整: {message_id}")
            
            return data
            
        except TimeoutException:
            logger.error(f"页面加载超时: {message_id}")
            raise
        except Exception as e:
            logger.error(f"提取数据异常: {message_id}, {e}")
            raise
    
    def read_ids_from_file(self, filename):
        """从文件读取ID列表"""
        with open(filename, 'r', encoding='utf-8') as f:
            ids = [line.strip() for line in f if line.strip()]
        return ids
    
    def save_progress(self, processed_ids, output_file='progress.txt'):
        """保存处理进度"""
        with open(output_file, 'w', encoding='utf-8') as f:
            for id_ in processed_ids:
                f.write(f"{id_}\n")
    
    def load_progress(self, progress_file='progress.txt'):
        """加载已处理的ID"""
        if os.path.exists(progress_file):
            with open(progress_file, 'r', encoding='utf-8') as f:
                return set(line.strip() for line in f if line.strip())
        return set()
    
    def run(self, id_file='hex_ids.txt', output_file='tax_messages.jsonl', 
            batch_size=100, start_from=0):
        """运行爬虫主程序"""
        
        # 读取ID
        try:
            all_ids = self.read_ids_from_file(id_file)
            logger.info(f"读取到 {len(all_ids)} 个ID")
        except FileNotFoundError:
            logger.error(f"未找到文件: {id_file}")
            return
        
        if not all_ids:
            logger.error("ID列表为空")
            return
        
        # 加载进度
        processed_ids = self.load_progress()
        logger.info(f"已处理 {len(processed_ids)} 个ID")
        
        # 打开输出文件
        successful_count = 0
        failed_count = 0
        batch_count = 0
        
        # 检查是否应该从指定位置开始
        if start_from > 0:
            all_ids = all_ids[start_from:]
            logger.info(f"从第 {start_from+1} 个ID开始处理")
        
        with open(output_file, 'a', encoding='utf-8') as outfile:
            for i, message_id in enumerate(all_ids, start_from+1):
                # 跳过已处理的ID
                if message_id in processed_ids:
                    logger.info(f"跳过已处理ID: {message_id} ({i}/{len(all_ids)+start_from})")
                    continue
                
                logger.info(f"处理第 {i}/{len(all_ids)+start_from} 个ID: {message_id}")
                
                # 构建URL
                url = f"{self.base_url}{message_id}"
                
                # 提取数据（带重试）
                data = self.extract_data_with_retry(url, message_id, max_retries=3)
                
                if data:
                    # 写入JSONL文件
                    json.dump(data, outfile, ensure_ascii=False)
                    outfile.write('\n')
                    successful_count += 1
                    
                    # 记录进度
                    processed_ids.add(message_id)
                    
                    logger.info(f"  成功: {data.get('message_title', '无标题')[:40]}")
                else:
                    failed_count += 1
                    logger.warning(f"  失败")
                
                # 定期保存进度
                if i % batch_size == 0:
                    self.save_progress(processed_ids)
                    logger.info(f"已保存进度，成功: {successful_count}, 失败: {failed_count}")
                    batch_count += 1
                    
                    # 每处理一批数据后，等待一段时间
                    if batch_count % 5 == 0:
                        wait_time = random.uniform(10, 20)
                        logger.info(f"休息 {wait_time:.1f} 秒...")
                        time.sleep(wait_time)
                
                # 随机延迟，避免请求过于频繁
                time.sleep(random.uniform(0.5, 1.5))
        
        # 最终保存进度
        self.save_progress(processed_ids)
        
        logger.info(f"\n处理完成!")
        logger.info(f"总计: {len(all_ids)}")
        logger.info(f"成功: {successful_count}")
        logger.info(f"失败: {failed_count}")
        logger.info(f"数据已保存到: {output_file}")
        
        # 保存失败ID
        if failed_count > 0:
            failed_ids = [id_ for id_ in all_ids if id_ not in processed_ids]
            with open('failed_ids.txt', 'w', encoding='utf-8') as f:
                for id_ in failed_ids:
                    f.write(f"{id_}\n")
            logger.info(f"失败ID已保存到: failed_ids.txt")
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            logger.info("浏览器已关闭")

def main():
    """主函数"""
    crawler = None
    try:
        # 创建爬虫实例（headless=False可以显示浏览器，便于调试）
        crawler = TaxMessageCrawler(headless=True)
        
        # 运行爬虫
        # 参数说明：
        # id_file: ID文件路径
        # output_file: 输出文件路径
        # batch_size: 每处理多少条保存一次进度
        # start_from: 从第几个ID开始（0-based）
        
        crawler.run(
            id_file='hex_ids.txt',
            output_file='tax_messages.jsonl',
            batch_size=100,
            start_from=84  # 从第85个开始（0-based索引）
        )
        
    except KeyboardInterrupt:
        logger.info("\n用户中断程序")
    except Exception as e:
        logger.error(f"程序运行出错: {e}")
    finally:
        if crawler:
            crawler.close()

if __name__ == "__main__":
    main()