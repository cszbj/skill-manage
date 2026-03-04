#!/bin/bash
# Enterprise Skill Runtime 环境设置脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}  Enterprise Skill Runtime${NC}"
echo -e "${BLUE}  环境设置${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""

# 项目根目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# 1. 检查 Python
echo -e "${YELLOW}[1/6]${NC} 检查 Python..."

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ 错误: 未找到 Python3${NC}"
    echo -e "${YELLOW}  请安装 Python 3.9 或更高版本${NC}"
    echo -e "${YELLOW}  下载地址: https://www.python.org/downloads/${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    echo -e "${RED}✗ 错误: Python 版本过低 ($PYTHON_VERSION)${NC}"
    echo -e "${YELLOW}  需要 Python 3.9 或更高版本${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} Python $PYTHON_VERSION"

# 2. 创建虚拟环境（可选）
echo ""
echo -e "${YELLOW}[2/6]${NC} 设置虚拟环境..."

if [ -d "venv" ]; then
    echo -e "${GREEN}✓${NC} 虚拟环境已存在"
    read -p "是否重新创建虚拟环境? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "删除旧的虚拟环境..."
        rm -rf venv
        python3 -m venv venv
        echo -e "${GREEN}✓${NC} 虚拟环境已重新创建"
    fi
else
    echo "创建虚拟环境..."
    python3 -m venv venv
    echo -e "${GREEN}✓${NC} 虚拟环境已创建"
fi

# 激活虚拟环境
source venv/bin/activate
echo -e "${GREEN}✓${NC} 虚拟环境已激活"

# 3. 安装 Python 依赖
echo ""
echo -e "${YELLOW}[3/6]${NC} 安装 Python 依赖..."

if [ -f "requirements.txt" ]; then
    echo "正在安装依赖..."
    pip install --upgrade pip
    pip install -r requirements.txt
    echo -e "${GREEN}✓${NC} Python 依赖已安装"
else
    echo -e "${YELLOW}⚠${NC} 未找到 requirements.txt"
fi

# 4. 检查 Node.js
echo ""
echo -e "${YELLOW}[4/6]${NC} 检查 Node.js..."

if ! command -v node &> /dev/null; then
    echo -e "${YELLOW}⚠${NC} 未找到 Node.js (前端需要)"
    echo -e "${YELLOW}  下载地址: https://nodejs.org/${NC}"
    echo -e "${YELLOW}  如不需要前端，可以跳过此步骤${NC}"
else
    NODE_VERSION=$(node --version)
    echo -e "${GREEN}✓${NC} Node.js $NODE_VERSION"

    # 5. 安装前端依赖
    echo ""
    echo -e "${YELLOW}[5/6]${NC} 安装前端依赖..."

    if [ -d "frontend" ]; then
        cd frontend
        if [ ! -d "node_modules" ]; then
            echo "正在安装前端依赖..."
            npm install
            echo -e "${GREEN}✓${NC} 前端依赖已安装"
        else
            echo -e "${GREEN}✓${NC} 前端依赖已存在"
        fi
        cd ..
    else
        echo -e "${YELLOW}⚠${NC} 未找到 frontend 目录"
    fi
fi

# 6. 创建配置文件
echo ""
echo -e "${YELLOW}[6/6]${NC} 创建配置文件..."

if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "${GREEN}✓${NC} 配置文件已创建 (.env)"
        echo ""
        echo -e "${YELLOW}======================================${NC}"
        echo -e "${YELLOW}  ⚠️  重要提示${NC}"
        echo -e "${YELLOW}======================================${NC}"
        echo ""
        echo -e "请编辑 ${RED}.env${NC} 文件，添加你的 API 密钥："
        echo ""
        echo -e "  ${BLUE}ANTHROPIC_API_KEY=your_key_here${NC}"
        echo -e "  ${BLUE}OPENAI_API_KEY=your_key_here${NC}"
        echo -e "  ${BLUE}DEEPSEEK_API_KEY=your_key_here${NC}"
        echo -e "  ${BLUE}GLM_API_KEY=your_key_here${NC}"
        echo ""
        echo -e "编辑命令: ${GREEN}nano .env${NC} 或 ${GREEN}vim .env${NC}"
        echo ""
    else
        echo -e "${YELLOW}⚠${NC} 未找到 .env.example"
    fi
else
    echo -e "${GREEN}✓${NC} 配置文件已存在"
fi

# 完成
echo ""
echo -e "${BLUE}======================================${NC}"
echo -e "${GREEN}✓ 环境设置完成！${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""
echo -e "下一步："
echo ""
echo -e "  1. ${RED}必须${NC}: 编辑 ${YELLOW}.env${NC} 文件，添加 API 密钥"
echo -e "     ${GREEN}nano .env${NC}"
echo ""
echo -e "  2. 启动服务:"
echo -e "     ${GREEN}./start.sh${NC}"
echo ""
echo -e "  或使用命令行模式:"
echo -e "     ${GREEN}./run.sh --provider anthropic --interactive${NC}"
echo ""
echo -e "  查看帮助:"
echo -e "     ${GREEN}./run.sh --help${NC}"
echo ""
