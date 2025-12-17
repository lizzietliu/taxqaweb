# python-services/app.py
import sys
import os

# 添加当前目录到Python路径，确保能导入本地模块
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

# 现在可以导入本地模块了
from tax_rag_engine import TaxRAGEngine
from knowledge_base import TaxKnowledgeBase