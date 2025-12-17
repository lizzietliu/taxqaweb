import requests
import json
import time
import pandas as pd
import re
import os
import sqlite3
from typing import List, Dict, Optional, Any
import logging
from datetime import datetime
from urllib.parse import urlparse, urljoin, parse_qs
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, asdict
from enum import Enum

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'tax_policy_crawler_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class PolicyType(Enum):
    """政策类型枚举"""
    LAW = "法律"
    REGULATION = "行政法规"
    DEPARTMENT_RULE = "部门规章"
    OTHER = "其他"


@dataclass
class PolicyBasicInfo:
    """政策基本信息数据类"""
    policy_id: str = ""
    title: str = ""
    sub_title: str = ""
    publish_date: str = ""
    channel_id: str = ""
    channel_name: str = ""
    url: str = ""
    written_department: str = ""
    effect_level: str = ""
    tax_policy_type: str = ""
    aging: str = ""
    written_text: str = ""
    written_date: str = ""
    source: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self):
        return asdict(self)


@dataclass
class PolicyDetail:
    """政策详情数据类"""
    policy_id: str = ""
    content: str = ""
    content_html: str = ""
    content_length: int = 0
    description: str = ""
    accepted_name: str = ""
    accepted_department: str = ""
    labels: str = ""
    industry_types: str = ""
    related_documents: List[Dict] = field(default_factory=list)
    raw_data: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self):
        result = asdict(self)
        result['related_documents'] = json.dumps(self.related_documents, ensure_ascii=False)
        return result


class TaxPolicyCrawler:
    def __init__(self, db_path: str = "tax_policies_full.db"):
        """
        初始化爬虫
        """
        self.base_url = "https://www.chinatax.gov.cn"
        self.list_api = f"{self.base_url}/getFileListByCodeId"
        self.detail_api = f"{self.base_url}/queryManuscriptAssociation"
        
        # 所有可能的频道ID
        self.channel_configs = {
            # 法律频道
            'law': {
                'id': 'd34fa7ad03f84f4caed12f5c2beae099',
                'name': '法律',
                'code': 'c100009'
            },
            # 行政法规频道
            'regulation': {  
                'id': 'e1cd1569d1ea4a25a11041248925a081',
                'name': '行政法规',
                'code': 'c100010' 
            },
            # 国务院文件频道
            'council_docs': {  
                'id': 'fa1726b47078490fa0a4522194185e8d',
                'name': '国务院文件',
                'code': 'c102440'  
            },
            # 税务部门规章频道
            'rules': {  
                'id': '0ac34e96afbb4be28844f18eef412421',
                'name': '税务部门规章',
                'code': 'c100011'  
            },
            # 财税文件频道
            'fin_tax_docs': {  
                'id': '2cb303fdee614232b79552d52bb057d6',
                'name': '财税文件',
                'code': 'c102416'  
            },
            # 税务规范性文件频道
            'tax_reg_docs': {  
                'id': '470b437b304f434396500a1e2edc7f28',
                'name': '税务规范性文件',
                'code': 'c100012'  
            },
            # 其他文件频道
            'other': {  
                'id': '4c1a5be62f6d44d48f386f630dcebbc5',
                'name': '其他文件',
                'code': 'c100013'  
            }
            # 如果需要其他频道，可以在这里添加
        }
        
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Origin': 'https://fgk.chinatax.gov.cn',
            'Referer': 'https://fgk.chinatax.gov.cn/',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-site',
        }
        
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.session.timeout = 30
        
        # 数据库连接
        self.db_path = db_path
        self.conn_lock = threading.Lock()
        self.init_database()
        
        # 统计信息
        self.stats = {
            'total_fetched': 0,
            'success': 0,
            'failed': 0,
            'detail_success': 0,
            'detail_failed': 0,
            'start_time': None,
            'end_time': None,
            'channels': {}
        }
        
        # 请求延迟配置
        self.delay_config = {
            'between_requests': 1.5,  # 请求间延迟
            'between_pages': 2.5,     # 页间延迟
            'max_retries': 3,         # 最大重试次数
            'retry_delay': 5          # 重试延迟
        }
        
        # 线程池配置
        self.thread_pool = ThreadPoolExecutor(max_workers=3)
        
    def init_database(self):
        """初始化数据库表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 创建政策基本信息表
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS policies (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        policy_id TEXT UNIQUE NOT NULL,
                        title TEXT NOT NULL,
                        sub_title TEXT,
                        publish_date TEXT,
                        channel_id TEXT,
                        channel_name TEXT,
                        url TEXT,
                        written_department TEXT,
                        effect_level TEXT,
                        tax_policy_type TEXT,
                        aging TEXT,
                        written_text TEXT,
                        written_date TEXT,
                        source TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        has_detail INTEGER DEFAULT 0
                    )
                ''')
                
                # 创建索引
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_policy_id ON policies(policy_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_channel ON policies(channel_name)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_publish_date ON policies(publish_date)')
                
                # 创建政策详情表
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS policy_details (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        policy_id TEXT UNIQUE NOT NULL,
                        content TEXT,
                        content_html TEXT,
                        content_length INTEGER,
                        description TEXT,
                        accepted_name TEXT,
                        accepted_department TEXT,
                        labels TEXT,
                        industry_types TEXT,
                        related_documents TEXT,
                        raw_data TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (policy_id) REFERENCES policies (policy_id) ON DELETE CASCADE
                    )
                ''')
                
                # 创建爬取日志表
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS crawl_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        policy_id TEXT,
                        channel_id TEXT,
                        operation TEXT,
                        status TEXT,
                        message TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # 创建临时状态表
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS crawl_status (
                        id INTEGER PRIMARY KEY,
                        last_crawl_time TIMESTAMP,
                        total_policies INTEGER,
                        last_page INTEGER,
                        channel_id TEXT
                    )
                ''')
                
                conn.commit()
                
            logger.info(f"数据库初始化完成: {self.db_path}")
            
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            raise
    
    def log_crawl(self, policy_id: Optional[str], channel_id: Optional[str], 
                  operation: str, status: str, message: str):
        """记录爬取日志"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO crawl_logs (policy_id, channel_id, operation, status, message)
                    VALUES (?, ?, ?, ?, ?)
                ''', (policy_id, channel_id, operation, status, message))
                conn.commit()
        except Exception as e:
            logger.error(f"记录日志失败: {e}")
    
    def safe_request(self, url: str, method: str = 'POST', data: Optional[Dict] = None, 
                    max_retries: int = None) -> Optional[requests.Response]:
        """安全的HTTP请求方法，带重试机制"""
        if max_retries is None:
            max_retries = self.delay_config['max_retries']
        
        for attempt in range(max_retries):
            try:
                if method.upper() == 'POST':
                    response = self.session.post(url, data=data, timeout=30)
                else:
                    response = self.session.get(url, timeout=30)
                
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = self.delay_config['retry_delay'] * (attempt + 1)
                    logger.warning(f"请求失败 (尝试 {attempt + 1}/{max_retries}): {e}. 等待 {wait_time}秒后重试...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"请求最终失败: {e}")
                    return None
        
        return None
    
    def extract_policy_id(self, url: str) -> Optional[str]:
        """从URL中提取政策ID"""
        try:
            # 多种可能的URL格式
            patterns = [
                r'/c(\d+)/content\.html$',  # /c5245547/content.html
                r'id=(\d+)',                # ?id=5245547
                r'/(\d+)/content',          # /5245547/content
            ]
            
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
            
            # 如果没有匹配到，尝试从URL路径中提取数字
            numbers = re.findall(r'\d+', url)
            if numbers and len(numbers[-1]) >= 6:  # 假设ID长度至少6位
                return numbers[-1]
                
        except Exception as e:
            logger.error(f"提取政策ID失败: {e}")
        
        return None
    
    def fetch_policy_list_page(self, channel_id: str, page: int = 1, 
                              rows: int = 50) -> Optional[Dict]:
        """获取单页政策列表"""
        data = {
            'channelId': channel_id,
            'page': page,
            'rows': rows,
            'codeId': '',
            'timeliness': '',
            'keyword': '',
            'searchType': '2',
            'isPage': 'true',
            'logic': 'c100009'
        }
        
        response = self.safe_request(self.list_api, method='POST', data=data)
        if response:
            try:
                return response.json()
            except json.JSONDecodeError as e:
                logger.error(f"解析JSON失败: {e}")
                logger.debug(f"响应内容: {response.text[:500]}")
        
        return None
    
    def get_total_pages(self, channel_id: str, rows_per_page: int = 50) -> tuple[int, int]:
        """获取总页数和总记录数"""
        logger.info(f"获取频道 {channel_id} 的总记录数...")
        
        # 先获取第一页，了解总数
        first_page = self.fetch_policy_list_page(channel_id, page=1, rows=1)
        if not first_page:
            return 0, 0
        
        try:
            total = first_page.get('results', {}).get('data', {}).get('total', 0)
            if total == 0:
                return 0, 0
            
            # 重新获取第一页的完整数据（指定rows_per_page）
            first_page_full = self.fetch_policy_list_page(channel_id, page=1, rows=rows_per_page)
            if not first_page_full:
                return total, 0
            
            actual_rows = first_page_full.get('results', {}).get('data', {}).get('rows', rows_per_page)
            total_pages = (total + actual_rows - 1) // actual_rows
            
            logger.info(f"频道 {channel_id}: 总记录数={total}, 每页={actual_rows}, 总页数={total_pages}")
            
            return total, total_pages
            
        except Exception as e:
            logger.error(f"计算总页数失败: {e}")
            return 0, 0
    
    def parse_policy_item(self, item: Dict, channel_id: str, channel_name: str) -> Optional[PolicyBasicInfo]:
        """解析单个政策条目"""
        try:
            # 提取基本信息
            url = item.get('url', '')
            policy_id = self.extract_policy_id(url)
            
            if not policy_id:
                logger.warning(f"无法提取政策ID: {url}")
                return None
            
            basic_info = PolicyBasicInfo(
                policy_id=policy_id,
                title=item.get('title', ''),
                sub_title=item.get('subTitleHtml', ''),
                publish_date=item.get('publishedTimeStr', ''),
                channel_id=channel_id,
                channel_name=channel_name,
                url=url
            )
            
            # 提取元数据
            domain_meta_list = item.get('domainMetaList', [])
            for domain_meta in domain_meta_list:
                for meta_item in domain_meta.get('resultList', []):
                    key = meta_item.get('key', '')
                    value = meta_item.get('value', '')
                    
                    if not value:
                        continue
                    
                    # 字段映射
                    if key == 'writtendepartment':
                        basic_info.written_department = value
                    elif key == 'effectlevel':
                        basic_info.effect_level = value
                    elif key == 'taxpolicy':
                        basic_info.tax_policy_type = value
                    elif key == 'aging':
                        basic_info.aging = value
                    elif key == 'writtentext':
                        basic_info.written_text = value
                    elif key == 'writtendate':
                        basic_info.written_date = value
                    elif key == 'source':
                        basic_info.source = value
            
            return basic_info
            
        except Exception as e:
            logger.error(f"解析政策条目失败: {e}")
            return None
    
    def fetch_policy_detail(self, policy_id: str) -> Optional[Dict]:
        """获取政策详情"""
        data = {'id': policy_id}
        
        response = self.safe_request(self.detail_api, method='POST', data=data)
        if response:
            try:
                result = response.json()
                if result.get('code') == 200:
                    return result
                else:
                    logger.warning(f"API返回错误代码: {result.get('code')}")
            except json.JSONDecodeError as e:
                logger.error(f"解析详情JSON失败: {e}")
        
        return None
    
    def parse_policy_detail(self, detail_data: Dict, policy_id: str) -> Optional[PolicyDetail]:
        """解析政策详情"""
        try:
            results = detail_data.get('results', {}).get('data', {}).get('results', [])
            if not results:
                return None
            
            main_result = results[0]
            
            # 提取内容
            content = main_result.get('content', '')
            content_html = main_result.get('contentHtml', '')
            
            # 如果content_html存在但content为空，从html中提取纯文本
            if content_html and not content:
                content = self.extract_text_from_html(content_html)
            
            detail = PolicyDetail(
                policy_id=policy_id,
                content=content,
                content_html=content_html,
                content_length=len(content) if content else 0
            )
            
            # 提取额外信息
            domain_meta_list = main_result.get('domainMetaList', [])
            for domain_meta in domain_meta_list:
                for meta_item in domain_meta.get('resultList', []):
                    key = meta_item.get('key', '')
                    value = meta_item.get('value', '')
                    
                    if not value:
                        continue
                    
                    if key == 'description':
                        detail.description = value
                    elif key == 'acceptedname':
                        detail.accepted_name = value
                    elif key == 'accepteddepartments':
                        detail.accepted_department = value
                    elif key == 'labels':
                        detail.labels = value
                    elif key == 'industrytypename':
                        detail.industry_types = value
            
            # 提取相关文档
            if len(results) > 1:
                policy_docs = results[1].get('policyDocument', [])
                if policy_docs:
                    detail.related_documents = [
                        {
                            'title': doc.get('title', ''),
                            'effect_level': doc.get('effectlevel', ''),
                            'aging': doc.get('aging', ''),
                            'url': doc.get('url', '')
                        }
                        for doc in policy_docs
                    ]
            
            # 保存原始数据（前1000字符）
            detail.raw_data = json.dumps(detail_data, ensure_ascii=False)[:1000] + '...'
            
            return detail
            
        except Exception as e:
            logger.error(f"解析政策详情失败: {e}")
            return None
    
    def extract_text_from_html(self, html_content: str) -> str:
        """从HTML中提取纯文本"""
        if not html_content:
            return ""
        
        try:
            # 移除HTML标签
            text = re.sub(r'<[^>]+>', '', html_content)
            # 替换HTML实体
            text = text.replace('&nbsp;', ' ')
            text = text.replace('&lt;', '<')
            text = text.replace('&gt;', '>')
            text = text.replace('&amp;', '&')
            text = text.replace('&quot;', '"')
            text = text.replace('&#39;', "'")
            # 移除多余空白字符
            text = re.sub(r'\s+', ' ', text).strip()
            return text
        except Exception as e:
            logger.error(f"提取HTML文本失败: {e}")
            return ""
    
    def save_policy_basic_info(self, basic_info: PolicyBasicInfo) -> bool:
        """保存政策基本信息"""
        try:
            with self.conn_lock, sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 检查是否已存在
                cursor.execute(
                    "SELECT policy_id FROM policies WHERE policy_id = ?",
                    (basic_info.policy_id,)
                )
                exists = cursor.fetchone()
                
                if exists:
                    # 更新
                    cursor.execute('''
                        UPDATE policies SET
                        title = ?, sub_title = ?, publish_date = ?, channel_id = ?, 
                        channel_name = ?, url = ?, written_department = ?, effect_level = ?,
                        tax_policy_type = ?, aging = ?, written_text = ?, written_date = ?,
                        source = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE policy_id = ?
                    ''', (
                        basic_info.title,
                        basic_info.sub_title,
                        basic_info.publish_date,
                        basic_info.channel_id,
                        basic_info.channel_name,
                        basic_info.url,
                        basic_info.written_department,
                        basic_info.effect_level,
                        basic_info.tax_policy_type,
                        basic_info.aging,
                        basic_info.written_text,
                        basic_info.written_date,
                        basic_info.source,
                        basic_info.policy_id
                    ))
                else:
                    # 插入
                    cursor.execute('''
                        INSERT INTO policies 
                        (policy_id, title, sub_title, publish_date, channel_id, 
                         channel_name, url, written_department, effect_level, 
                         tax_policy_type, aging, written_text, written_date, source)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        basic_info.policy_id,
                        basic_info.title,
                        basic_info.sub_title,
                        basic_info.publish_date,
                        basic_info.channel_id,
                        basic_info.channel_name,
                        basic_info.url,
                        basic_info.written_department,
                        basic_info.effect_level,
                        basic_info.tax_policy_type,
                        basic_info.aging,
                        basic_info.written_text,
                        basic_info.written_date,
                        basic_info.source
                    ))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"保存政策基本信息失败 (ID: {basic_info.policy_id}): {e}")
            return False
    
    def save_policy_detail(self, detail: PolicyDetail) -> bool:
        """保存政策详情"""
        try:
            with self.conn_lock, sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 保存详情
                detail_dict = detail.to_dict()
                cursor.execute('''
                    INSERT OR REPLACE INTO policy_details
                    (policy_id, content, content_html, content_length, description,
                     accepted_name, accepted_department, labels, industry_types,
                     related_documents, raw_data)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    detail_dict['policy_id'],
                    detail_dict['content'],
                    detail_dict['content_html'],
                    detail_dict['content_length'],
                    detail_dict['description'],
                    detail_dict['accepted_name'],
                    detail_dict['accepted_department'],
                    detail_dict['labels'],
                    detail_dict['industry_types'],
                    detail_dict['related_documents'],
                    detail_dict['raw_data']
                ))
                
                # 更新主表标志
                cursor.execute('''
                    UPDATE policies SET has_detail = 1 WHERE policy_id = ?
                ''', (detail.policy_id,))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"保存政策详情失败 (ID: {detail.policy_id}): {e}")
            return False
    
    def process_policy_details_batch(self, policy_ids: List[str]):
        """批量处理政策详情获取"""
        futures = []
        
        for policy_id in policy_ids:
            future = self.thread_pool.submit(self.process_single_policy_detail, policy_id)
            futures.append(future)
        
        for future in as_completed(futures):
            try:
                success = future.result()
                if success:
                    self.stats['detail_success'] += 1
                else:
                    self.stats['detail_failed'] += 1
            except Exception as e:
                logger.error(f"处理政策详情异常: {e}")
                self.stats['detail_failed'] += 1
    
    def process_single_policy_detail(self, policy_id: str) -> bool:
        """处理单个政策详情"""
        try:
            # 获取详情
            detail_data = self.fetch_policy_detail(policy_id)
            if not detail_data:
                self.log_crawl(policy_id, None, 'fetch_detail', 'failed', '获取详情失败')
                return False
            
            # 解析详情
            detail = self.parse_policy_detail(detail_data, policy_id)
            if not detail:
                self.log_crawl(policy_id, None, 'parse_detail', 'failed', '解析详情失败')
                return False
            
            # 保存详情
            if self.save_policy_detail(detail):
                self.log_crawl(policy_id, None, 'save_detail', 'success', 
                              f'详情保存成功，内容长度: {detail.content_length}')
                return True
            else:
                self.log_crawl(policy_id, None, 'save_detail', 'failed', '保存详情失败')
                return False
                
        except Exception as e:
            logger.error(f"处理政策详情失败 (ID: {policy_id}): {e}")
            self.log_crawl(policy_id, None, 'process_detail', 'failed', str(e))
            return False
    
    def crawl_channel(self, channel_id: str, channel_name: str, max_pages: int = None):
        """爬取单个频道"""
        logger.info(f"开始爬取频道: {channel_name} (ID: {channel_id})")
        
        # 获取总页数
        total_records, total_pages = self.get_total_pages(channel_id, rows_per_page=50)
        
        if total_pages == 0:
            logger.warning(f"频道 {channel_name} 没有数据")
            return
        
        # 限制最大页数
        if max_pages and total_pages > max_pages:
            logger.info(f"限制最大页数为 {max_pages} (原总页数: {total_pages})")
            total_pages = max_pages
        
        all_policy_ids = []
        
        # 遍历所有页
        for page in range(1, total_pages + 1):
            logger.info(f"正在获取第 {page}/{total_pages} 页...")
            
            list_data = self.fetch_policy_list_page(channel_id, page=page, rows=50)
            if not list_data:
                logger.warning(f"第 {page} 页获取失败")
                continue
            
            try:
                results = list_data.get('results', {}).get('data', {}).get('results', [])
                if not results:
                    logger.info(f"第 {page} 页没有数据")
                    break
                
                logger.info(f"第 {page} 页获取到 {len(results)} 条数据")
                
                # 处理本页的所有政策
                page_policy_ids = []
                for item in results:
                    self.stats['total_fetched'] += 1
                    
                    # 解析基本信息
                    basic_info = self.parse_policy_item(item, channel_id, channel_name)
                    if not basic_info:
                        continue
                    
                    # 保存基本信息
                    if self.save_policy_basic_info(basic_info):
                        self.stats['success'] += 1
                        self.log_crawl(basic_info.policy_id, channel_id, 'save_basic', 
                                      'success', '基本信息保存成功')
                        page_policy_ids.append(basic_info.policy_id)
                    else:
                        self.stats['failed'] += 1
                        self.log_crawl(basic_info.policy_id, channel_id, 'save_basic', 
                                      'failed', '基本信息保存失败')
                
                all_policy_ids.extend(page_policy_ids)
                
                # 批量处理本页政策的详情
                if page_policy_ids:
                    logger.info(f"开始批量获取第 {page} 页政策的详情 ({len(page_policy_ids)} 条)...")
                    self.process_policy_details_batch(page_policy_ids)
                
                # 页间延迟
                if page < total_pages:
                    time.sleep(self.delay_config['between_pages'])
                    
            except Exception as e:
                logger.error(f"处理第 {page} 页数据失败: {e}")
                continue
        
        # 更新频道统计
        self.stats['channels'][channel_name] = {
            'total': len(all_policy_ids),
            'basic_success': sum(1 for pid in all_policy_ids if self.check_policy_exists(pid)),
            'detail_success': sum(1 for pid in all_policy_ids if self.check_detail_exists(pid))
        }
        
        logger.info(f"频道 {channel_name} 爬取完成，共处理 {len(all_policy_ids)} 条政策")
    
    def check_policy_exists(self, policy_id: str) -> bool:
        """检查政策是否存在"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT 1 FROM policies WHERE policy_id = ?",
                    (policy_id,)
                )
                return cursor.fetchone() is not None
        except:
            return False
    
    def check_detail_exists(self, policy_id: str) -> bool:
        """检查详情是否存在"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT 1 FROM policy_details WHERE policy_id = ?",
                    (policy_id,)
                )
                return cursor.fetchone() is not None
        except:
            return False
    
    def crawl_all_channels(self, max_pages_per_channel: int = None):
        """爬取所有频道"""
        self.stats['start_time'] = datetime.now()
        
        for channel_name, config in self.channel_configs.items():
            channel_id = config['id']
            display_name = config['name']
            
            logger.info(f"开始爬取频道: {display_name}")
            self.crawl_channel(channel_id, display_name, max_pages_per_channel)
            
            # 频道间延迟
            time.sleep(self.delay_config['between_pages'] * 2)
        
        self.stats['end_time'] = datetime.now()
        self.print_statistics()
        
        # 关闭线程池
        self.thread_pool.shutdown(wait=True)
    
    def print_statistics(self):
        """打印统计信息"""
        if not self.stats['start_time'] or not self.stats['end_time']:
            return
        
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        print("\n" + "="*70)
        print("爬取统计信息")
        print("="*70)
        print(f"开始时间: {self.stats['start_time']}")
        print(f"结束时间: {self.stats['end_time']}")
        print(f"总耗时: {duration:.2f}秒 ({duration/60:.2f}分钟)")
        print(f"处理政策总数: {self.stats['total_fetched']}")
        print(f"基本信息成功: {self.stats['success']}")
        print(f"基本信息失败: {self.stats['failed']}")
        print(f"详情信息成功: {self.stats.get('detail_success', 0)}")
        print(f"详情信息失败: {self.stats.get('detail_failed', 0)}")
        
        if self.stats['total_fetched'] > 0:
            basic_rate = self.stats['success'] / self.stats['total_fetched'] * 100
            print(f"基本信息成功率: {basic_rate:.1f}%")
        
        print("\n频道统计:")
        for channel, stats in self.stats.get('channels', {}).items():
            print(f"  {channel}: {stats.get('total', 0)} 条政策")
            print(f"    基本信息: {stats.get('basic_success', 0)} 条")
            print(f"    详情信息: {stats.get('detail_success', 0)} 条")
        
        # 数据库统计
        db_stats = self.get_database_stats()
        if db_stats:
            print(f"\n数据库统计:")
            print(f"  政策总数: {db_stats.get('total_policies', 0)}")
            print(f"  有详情的政策: {db_stats.get('policies_with_detail', 0)}")
            print(f"  总内容长度: {db_stats.get('total_content_length', 0):,} 字符")
            
            # 按年份统计
            yearly = db_stats.get('yearly_stats', {})
            if yearly:
                print(f"\n  按年份分布:")
                for year, count in sorted(yearly.items(), reverse=True):
                    print(f"    {year}: {count} 条")
        
        print("="*70)
    
    def get_database_stats(self) -> Dict:
        """获取数据库统计信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                stats = {}
                
                # 政策总数
                cursor.execute("SELECT COUNT(*) FROM policies")
                stats['total_policies'] = cursor.fetchone()[0]
                
                # 有详情的政策数
                cursor.execute("SELECT COUNT(*) FROM policies WHERE has_detail = 1")
                stats['policies_with_detail'] = cursor.fetchone()[0]
                
                # 总内容长度
                cursor.execute("SELECT SUM(content_length) FROM policy_details")
                result = cursor.fetchone()[0]
                stats['total_content_length'] = result if result else 0
                
                # 按年份统计
                cursor.execute("""
                    SELECT 
                        strftime('%Y', publish_date) as year,
                        COUNT(*) as count
                    FROM policies
                    WHERE publish_date IS NOT NULL
                    GROUP BY strftime('%Y', publish_date)
                    ORDER BY year DESC
                """)
                stats['yearly_stats'] = dict(cursor.fetchall())
                
                return stats
                
        except Exception as e:
            logger.error(f"获取数据库统计失败: {e}")
            return {}
    
    def export_to_excel(self, output_file: str = "tax_policies_full.xlsx"):
        """导出数据到Excel文件"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 读取所有数据
                query = """
                    SELECT 
                        p.policy_id,
                        p.title,
                        p.sub_title,
                        p.publish_date,
                        p.channel_name,
                        p.written_department,
                        p.effect_level,
                        p.tax_policy_type,
                        p.aging,
                        p.written_text,
                        p.written_date,
                        p.source,
                        pd.content,
                        pd.content_length,
                        pd.description,
                        pd.accepted_name,
                        pd.accepted_department,
                        pd.labels,
                        pd.industry_types,
                        p.created_at,
                        p.updated_at
                    FROM policies p
                    LEFT JOIN policy_details pd ON p.policy_id = pd.policy_id
                    ORDER BY p.publish_date DESC
                """
                
                df = pd.read_sql_query(query, conn)
                
                if df.empty:
                    logger.warning("没有数据可以导出")
                    return False
                
                # 创建Excel写入器
                with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                    # 导出完整数据
                    df.to_excel(writer, sheet_name='完整数据', index=False)
                    
                    # 导出基本信息
                    basic_columns = [
                        'policy_id', 'title', 'publish_date', 'channel_name',
                        'written_department', 'effect_level', 'tax_policy_type',
                        'aging', 'written_text', 'written_date'
                    ]
                    basic_df = df[basic_columns].copy()
                    basic_df.to_excel(writer, sheet_name='基本信息', index=False)
                    
                    # 导出内容摘要（截断长文本）
                    content_df = df.copy()
                    if 'content' in content_df.columns:
                        content_df['content_preview'] = content_df['content'].str.slice(0, 1000)
                    
                    content_columns = [
                        'policy_id', 'title', 'publish_date', 'content_preview',
                        'content_length', 'description', 'accepted_name',
                        'accepted_department'
                    ]
                    content_df = content_df[[c for c in content_columns if c in content_df.columns]]
                    content_df.to_excel(writer, sheet_name='内容摘要', index=False)
                    
                    # 导出统计信息
                    stats_data = []
                    
                    # 按年份统计
                    if 'publish_date' in df.columns:
                        df['year'] = pd.to_datetime(df['publish_date']).dt.year
                        yearly_stats = df.groupby('year').size().reset_index(name='count')
                        for _, row in yearly_stats.iterrows():
                            stats_data.append({
                                '统计类型': '按年份',
                                '分类': str(row['year']),
                                '数量': row['count']
                            })
                    
                    # 按效力等级统计
                    if 'effect_level' in df.columns:
                        level_stats = df.groupby('effect_level').size().reset_index(name='count')
                        for _, row in level_stats.iterrows():
                            stats_data.append({
                                '统计类型': '按效力等级',
                                '分类': row['effect_level'],
                                '数量': row['count']
                            })
                    
                    if stats_data:
                        stats_df = pd.DataFrame(stats_data)
                        stats_df.to_excel(writer, sheet_name='统计信息', index=False)
                
                logger.info(f"数据已成功导出到: {output_file}")
                print(f"\n导出文件: {output_file}")
                print(f"总记录数: {len(df)}")
                print(f"有内容的记录: {df['content_length'].notna().sum()}")
                
                return True
                
        except Exception as e:
            logger.error(f"导出数据失败: {e}")
            return False


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='国家税务总局政策爬虫（完整版）')
    parser.add_argument('--mode', choices=['full', 'test', 'export', 'stats', 'resume'], 
                       default='full', help='运行模式')
    parser.add_argument('--pages', type=int, default=None, help='每个频道最大页数')
    parser.add_argument('--delay', type=float, default=1.5, help='请求延迟(秒)')
    parser.add_argument('--db', type=str, default='tax_policies_full.db', help='数据库路径')
    parser.add_argument('--export', type=str, default='tax_policies_full.xlsx', help='导出文件路径')
    parser.add_argument('--channel', type=str, default='law', help='频道名称 (law, regulation等)')
    
    args = parser.parse_args()
    
    # 创建爬虫实例
    crawler = TaxPolicyCrawler(db_path=args.db)
    
    # 配置延迟
    crawler.delay_config['between_requests'] = args.delay
    crawler.delay_config['between_pages'] = args.delay + 1
    
    if args.mode == 'full':
        logger.info("开始完整爬取模式")
        crawler.crawl_all_channels(max_pages_per_channel=args.pages)
        
    elif args.mode == 'test':
        logger.info("开始测试模式")
        
        # 测试获取列表
        channel_config = crawler.channel_configs.get(args.channel)
        if not channel_config:
            logger.error(f"找不到频道配置: {args.channel}")
            return
        
        test_data = crawler.fetch_policy_list_page(channel_config['id'], page=1, rows=5)
        if test_data:
            results = test_data.get('results', {}).get('data', {}).get('results', [])
            print(f"\n测试获取列表成功，获取到 {len(results)} 条数据")
            
            # 测试获取第一条政策的详情
            if results:
                first_item = results[0]
                basic_info = crawler.parse_policy_item(first_item, channel_config['id'], channel_config['name'])
                if basic_info:
                    print(f"\n测试获取政策详情 (ID: {basic_info.policy_id})")
                    print(f"标题: {basic_info.title}")
                    
                    # 测试保存基本信息
                    if crawler.save_policy_basic_info(basic_info):
                        print("基本信息保存成功")
                    else:
                        print("基本信息保存失败")
                    
                    # 测试获取详情
                    detail_data = crawler.fetch_policy_detail(basic_info.policy_id)
                    if detail_data:
                        detail = crawler.parse_policy_detail(detail_data, basic_info.policy_id)
                        if detail:
                            print(f"详情获取成功，内容长度: {detail.content_length}")
                            
                            if crawler.save_policy_detail(detail):
                                print("详情保存成功")
                            else:
                                print("详情保存失败")
                        else:
                            print("详情解析失败")
                    else:
                        print("详情获取失败")
        else:
            print("列表获取失败")
            
    elif args.mode == 'export':
        logger.info("开始导出模式")
        success = crawler.export_to_excel(args.export)
        if success:
            print(f"\n数据已成功导出到: {args.export}")
            
            # 显示数据库统计
            stats = crawler.get_database_stats()
            if stats:
                print(f"\n数据库统计:")
                print(f"  政策总数: {stats.get('total_policies', 0)}")
                print(f"  有详情的政策: {stats.get('policies_with_detail', 0)}")
                print(f"  总内容长度: {stats.get('total_content_length', 0):,} 字符")
        
    elif args.mode == 'stats':
        logger.info("开始统计模式")
        stats = crawler.get_database_stats()
        
        if stats:
            print("\n数据库统计信息:")
            print(f"总政策数: {stats.get('total_policies', 0)}")
            print(f"有详情的政策数: {stats.get('policies_with_detail', 0)}")
            print(f"总内容长度: {stats.get('total_content_length', 0):,} 字符")
            
            yearly = stats.get('yearly_stats', {})
            if yearly:
                print("\n按年份统计:")
                for year, count in sorted(yearly.items(), reverse=True):
                    print(f"  {year}: {count} 条")
        else:
            print("数据库中没有数据")
    
    elif args.mode == 'resume':
        logger.info("开始断点续爬模式")
        # 这里可以实现断点续爬逻辑
        print("断点续爬功能暂未实现")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断程序")
    except Exception as e:
        logger.error(f"程序运行异常: {e}")
        import traceback
        traceback.print_exc()