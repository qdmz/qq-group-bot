#!/bin/bash
# QQ Group Bot 启动脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 python3，请先安装 Python 3.10+"
    exit 1
fi

# 检查配置文件
if [ ! -f "config.yaml" ]; then
    echo "⚠️ 配置文件不存在，从示例创建..."
    cp config.example.yaml config.yaml
    echo "📝 请编辑 config.yaml 填入你的真实配置"
    exit 1
fi

# 安装依赖
echo "📦 安装依赖..."
pip3 install -r requirements.txt

# 启动服务
echo "🚀 启动 QQ Group Bot..."
python3 bot.py
