#!/bin/bash
# Enterprise Skill Runtime 启动脚本

# 从环境变量或 .env 文件读取配置
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | grep -v '^$' | xargs)
fi

# 查找Python命令
PYTHON_CMD=""
if command -v python &> /dev/null; then
    PYTHON_CMD="python"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    echo "❌ 错误: 未找到 Python。请安装 Python 3.9+"
    exit 1
fi

# 运行应用
$PYTHON_CMD -m app.main "$@"
