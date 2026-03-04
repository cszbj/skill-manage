#!/bin/bash

# Enterprise Skill Runtime 停止脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}正在停止 Enterprise Skill Runtime...${NC}"
echo ""

# 从 PID 文件读取
if [ -f /tmp/skill-backend.pid ]; then
    BACKEND_PID=$(cat /tmp/skill-backend.pid)
    if kill -0 $BACKEND_PID 2>/dev/null; then
        kill $BACKEND_PID
        echo -e "${GREEN}✓${NC} 后端已停止 (PID: $BACKEND_PID)"
    fi
    rm /tmp/skill-backend.pid
fi

if [ -f /tmp/skill-frontend.pid ]; then
    FRONTEND_PID=$(cat /tmp/skill-frontend.pid)
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        kill $FRONTEND_PID
        echo -e "${GREEN}✓${NC} 前端已停止 (PID: $FRONTEND_PID)"
    fi
    rm /tmp/skill-frontend.pid
fi

# 额外清理：按端口查找并停止
BACKEND_PID=$(lsof -ti:8000 2>/dev/null || true)
if [ -n "$BACKEND_PID" ]; then
    kill -9 $BACKEND_PID 2>/dev/null || true
    echo -e "${GREEN}✓${NC} 已清理端口 8000 (PID: $BACKEND_PID)"
fi

FRONTEND_PID=$(lsof -ti:5173 2>/dev/null || true)
if [ -n "$FRONTEND_PID" ]; then
    kill -9 $FRONTEND_PID 2>/dev/null || true
    echo -e "${GREEN}✓${NC} 已清理端口 5173 (PID: $FRONTEND_PID)"
fi

# 清理日志文件（可选）
# rm -f /tmp/skill-backend.log /tmp/skill-frontend.log

echo ""
echo -e "${GREEN}✓ 所有服务已停止${NC}"
