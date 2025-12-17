#!/bin/bash
# fix_huggingface_network.sh

echo "🔧 修复HuggingFace网络连接问题..."
echo "======================================"

cd /tmp/cc-agent/60680109/project/python-services

# 1. 设置镜像源
echo "🔄 设置HuggingFace镜像源..."
cat > ~/.bashrc.hf << 'EOF'
# HuggingFace镜像配置
export HF_ENDPOINT=https://hf-mirror.com
# 或者使用清华镜像
# export HF_ENDPOINT=https://mirrors.tuna.tsinghua.edu.cn/huggingface
EOF

source ~/.bashrc.hf

# 2. 手动下载模型（如果可能）
echo "📥 尝试手动下载模型..."
mkdir -p models

# 方法1: 使用huggingface-cli（如果已安装）
if command -v huggingface-cli &> /dev/null; then
    echo "使用huggingface-cli下载模型..."
    huggingface-cli download --resume-download BAAI/bge-small-zh-v1.5 --local-dir models/bge-small-zh-v1.5
else
    echo "huggingface-cli未安装，尝试其他方法..."
fi

# 3. 创建离线模式配置
echo "⚙️  创建离线模式配置..."
cat > config_offline.py << 'EOF'
# 离线模式配置
import os
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_DATASETS_OFFLINE'] = '1'
os.environ['HF_EVALUATE_OFFLINE'] = '1'
print("✅ 已启用离线模式")
EOF

# 4. 安装必要的工具
echo "📦 安装下载工具..."
pip install huggingface-hub -i https://pypi.tuna.tsinghua.edu.cn/simple

# 5. 测试连接
echo "🌐 测试网络连接..."
python -c "
import requests
try:
    response = requests.get('https://hf-mirror.com', timeout=5)
    print(f'✅ 镜像站连接正常: {response.status_code}')
except Exception as e:
    print(f'❌ 镜像站连接失败: {e}')
    print('请检查网络连接或使用离线模式')
"

echo ""
echo "🎯 解决方案选择："
echo "1. 如果网络正常，修改 knowledge_base.py 设置 HF_ENDPOINT"
echo "2. 如果网络较差，使用我提供的 knowledge_base_fixed.py"
echo "3. 如果完全无法联网，使用离线模式并提前下载模型"
echo ""
echo "运行测试: python -c \"from knowledge_base_fixed import test_network_fix; test_network_fix()\""