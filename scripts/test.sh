#!/bin/bash
# 运行测试脚本

set -e

echo "========================================"
echo "  Enterprise Skill Runtime - 测试"
echo "========================================"
echo ""

# 检查pytest是否安装
if ! python3 -m pytest --version &> /dev/null; then
    echo "❌ pytest 未安装"
    echo "正在安装测试依赖..."
    pip install -q pytest pytest-asyncio pytest-cov
fi

echo "运行测试..."
echo ""

# 运行测试
python3 -m pytest tests/ -v "$@"

echo ""
echo "========================================"
echo "✓ 测试完成"
echo "========================================"
echo ""
echo "查看覆盖率报告："
echo "  HTML: firefox htmlcov/index.html"
echo "  终端: 已显示在上方"
