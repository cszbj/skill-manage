#!/bin/bash

# Enterprise Skill Runtime 启动脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目根目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}  Enterprise Skill Runtime${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""

# 检查依赖
echo -e "${YELLOW}[1/4]${NC} 检查依赖..."

# 查找 Python 命令
PYTHON_CMD=""
if [ -f "venv/bin/python" ]; then
    # 优先使用虚拟环境
    PYTHON_CMD="venv/bin/python"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    echo -e "${RED}✗ 错误: 未找到 Python。请安装 Python 3.9+${NC}"
    exit 1
fi

# 检查 Python 版本
PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    echo -e "${RED}✗ 错误: Python 版本过低 ($PYTHON_VERSION)。需要 Python 3.9+${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} Python: $PYTHON_VERSION (路径: $PYTHON_CMD)"

# 检查 Node.js
if ! command -v node &> /dev/null; then
    echo -e "${RED}✗ Node.js 未安装${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Node.js: $(node --version)"

# 检查 uvicorn
if ! $PYTHON_CMD -c "import uvicorn" 2>/dev/null; then
    echo -e "${YELLOW}⚠ uvicorn 未安装，正在安装...${NC}"
    $PYTHON_CMD -m pip install -r requirements.txt
fi

# 检查前端依赖
if [ ! -d "frontend/node_modules" ]; then
    echo -e "${YELLOW}⚠ 前端依赖未安装，正在安装...${NC}"
    cd frontend
    npm install
    cd ..
fi

echo -e "${GREEN}✓${NC} 所有依赖检查完成"
echo ""

# 清理可能占用端口的进程
echo -e "${YELLOW}[2/4]${NC} 清理端口..."
if lsof -ti:8000 &> /dev/null; then
    echo -e "${YELLOW}  端口 8000 已被占用，正在释放...${NC}"
    lsof -ti:8000 | xargs kill -9 2>/dev/null || true
    sleep 1
fi
if lsof -ti:5173 &> /dev/null; then
    echo -e "${YELLOW}  端口 5173 已被占用，正在释放...${NC}"
    lsof -ti:5173 | xargs kill -9 2>/dev/null || true
    sleep 1
fi
echo -e "${GREEN}✓${NC} 端口清理完成"
echo ""

# 启动后端
echo -e "${YELLOW}[3/4]${NC} 启动后端服务..."
cd "$PROJECT_DIR"
# 加载 .env 文件并启动（关闭 --reload 以避免某些环境下文件监听的权限问题）
if [ -f ".env" ]; then
    export $(grep -v '^#' .env | xargs)
fi
$PYTHON_CMD -m uvicorn app.api:api_app --host 0.0.0.0 --port 8000 > /tmp/skill-backend.log 2>&1 &
BACKEND_PID=$!
echo -e "${GREEN}✓${NC} 后端已启动 (PID: $BACKEND_PID)"

# 等待后端启动
sleep 3
# 健康检查使用 API 前缀 /api/health（与 FastAPI 路由保持一致）
if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} 后端健康检查通过"
else
    echo -e "${RED}✗ 后端启动失败，查看日志: tail -f /tmp/skill-backend.log${NC}"
    exit 1
fi
echo ""

# 启动前端
echo -e "${YELLOW}[4/4]${NC} 启动前端服务..."
cd "$PROJECT_DIR/frontend"
npm run dev > /tmp/skill-frontend.log 2>&1 &
FRONTEND_PID=$!
echo -e "${GREEN}✓${NC} 前端已启动 (PID: $FRONTEND_PID)"

# 等待前端启动
sleep 3
echo ""

# 显示服务信息
echo -e "${BLUE}======================================${NC}"
echo -e "${GREEN}✓ 所有服务启动成功！${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""
echo -e "  前端地址: ${GREEN}http://localhost:5173${NC}"
echo -e "  后端地址: ${GREEN}http://localhost:8000${NC}"
echo -e "  API 文档: ${GREEN}http://localhost:8000/docs${NC}"
echo ""
echo -e "  后端 PID: $BACKEND_PID"
echo -e "  前端 PID: $FRONTEND_PID"
echo ""
echo -e "  后端日志: ${YELLOW}tail -f /tmp/skill-backend.log${NC}"
echo -e "  前端日志: ${YELLOW}tail -f /tmp/skill-frontend.log${NC}"
echo ""
echo -e "${BLUE}======================================${NC}"
echo -e "按 ${RED}Ctrl+C${NC} 停止所有服务"
echo -e "${BLUE}======================================${NC}"
echo ""

# 保存 PID 到文件
echo "$BACKEND_PID" > /tmp/skill-backend.pid
echo "$FRONTEND_PID" > /tmp/skill-frontend.pid

# 信号处理：Ctrl+C 时停止所有服务
trap cleanup INT TERM

cleanup() {
    echo ""
    echo -e "${YELLOW}正在停止所有服务...${NC}"

    if [ -f /tmp/skill-backend.pid ]; then
        BACKEND_PID=$(cat /tmp/skill-backend.pid)
        kill $BACKEND_PID 2>/dev/null || true
        rm /tmp/skill-backend.pid
        echo -e "${GREEN}✓${NC} 后端已停止"
    fi

    if [ -f /tmp/skill-frontend.pid ]; then
        FRONTEND_PID=$(cat /tmp/skill-frontend.pid)
        kill $FRONTEND_PID 2>/dev/null || true
        rm /tmp/skill-frontend.pid
        echo -e "${GREEN}✓${NC} 前端已停止"
    fi

    echo -e "${GREEN}再见！${NC}"
    exit 0
}

# 持续监控服务状态
while true; do
    # 检查后端
    if ! kill -0 $BACKEND_PID 2>/dev/null; then
        echo -e "${RED}✗ 后端进程已退出${NC}"
        cleanup
    fi

    # 检查前端
    if ! kill -0 $FRONTEND_PID 2>/dev/null; then
        echo -e "${RED}✗ 前端进程已退出${NC}"
        cleanup
    fi

    sleep 5
done
