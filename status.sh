#!/bin/bash

# Enterprise Skill Runtime 状态检查脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}  Enterprise Skill Runtime 状态${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""

# 检查后端
echo -e "后端服务 (端口 8000):"
BACKEND_PID=$(lsof -ti:8000 2>/dev/null || true)
if [ -n "$BACKEND_PID" ]; then
    echo -e "  状态: ${GREEN}● 运行中${NC}"
    echo -e "  PID:   $BACKEND_PID"
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "  健康检查: ${GREEN}✓ 通过${NC}"
    else
        echo -e "  健康检查: ${YELLOW}⚠ 无响应${NC}"
    fi
else
    echo -e "  状态: ${RED}○ 未运行${NC}"
fi
echo ""

# 检查前端
echo -e "前端服务 (端口 5173):"
FRONTEND_PID=$(lsof -ti:5173 2>/dev/null || true)
if [ -n "$FRONTEND_PID" ]; then
    echo -e "  状态: ${GREEN}● 运行中${NC}"
    echo -e "  PID:   $FRONTEND_PID"
else
    echo -e "  状态: ${RED}○ 未运行${NC}"
fi
echo ""

# 快速访问链接
echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}  快速访问${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""
if [ -n "$FRONTEND_PID" ] && [ -n "$BACKEND_PID" ]; then
    echo -e "  前端: ${GREEN}http://localhost:5173${NC}"
    echo -e "  后端: ${GREEN}http://localhost:8000${NC}"
    echo -e "  API:  ${GREEN}http://localhost:8000/docs${NC}"
else
    echo -e "  ${YELLOW}服务未完全启动，请先运行 ./start.sh${NC}"
fi
echo ""

# 日志提示
if [ -f /tmp/skll-backend.log ]; then
    echo -e "查看后端日志: ${YELLOW}tail -f /tmp/skll-backend.log${NC}"
fi
if [ -f /tmp/skll-frontend.log ]; then
    echo -e "查看前端日志: ${YELLOW}tail -f /tmp/skll-frontend.log${NC}"
fi
