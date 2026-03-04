#!/bin/bash
# Gitee 仓库标签批量添加脚本
#
# 使用方法：
# 1. 获取 Gitee Access Token:
#    - 访问：https://gitee.com/settings/token
#    - 点击"生成新令牌"
#    - 选择权限：projects, repositories
#    - 复制生成的 token
# 2. 运行脚本：
#    chmod +x scripts/add-gitee-labels.sh
#    ./scripts/add-gitee-labels.sh

set -e

echo "======================================"
echo "  Gitee 仓库标签批量添加工具"
echo "======================================"
echo ""

# 配置信息
REPO="cszfs/skill-tool"

# 检查是否设置了 Token
if [ -z "$GITEE_TOKEN" ]; then
    echo "❌ 错误: 请先设置 GITEE_TOKEN 环境变量"
    echo ""
    echo "获取步骤："
    echo "1. 访问：https://gitee.com/settings/token"
    echo "2. 点击'生成新令牌'"
    echo "3. 选择权限：projects, repositories"
    echo "4. 复制生成的 token"
    echo ""
    echo "然后运行："
    echo "  export GITEE_TOKEN='你的token'"
    echo "  ./scripts/add-gitee-labels.sh"
    exit 1
fi

echo "✅ Token 已设置"
echo "📦 仓库：$REPO"
echo ""

# 定义标签列表（带颜色）
declare -A labels=(
    # 编程语言
    ["Python"]="#3572A5"
    ["TypeScript"]="#2b7489"
    ["JavaScript"]="#f1e05a"
    ["HTML"]="#e34c26"
    ["CSS"]="#563d7c"

    # 框架和库
    ["FastAPI"]="#009688"
    ["React"]="#61dafb"
    ["Vite"]="#646cff"
    ["Pydantic"]="#ff1493"

    # AI/ML
    ["AI"]="#ff6b6b"
    ["LLM"]="#4ec9b0"
    ["Claude"]="#9b59b6"
    ["OpenAI"]="#10a37f"
    ["DeepSeek"]="#00d4aa"
    ["Machine Learning"]="#f39c12"

    # 应用场景
    ["Agent"]="#e74c3c"
    ["ChatBot"]="#3498db"
    ["Automation"]="#2ecc71"
    ["Enterprise"]="#34495e"
    ["API"]="#f39c12"

    # 工具和部署
    ["Docker"]="#2496ed"
    ["REST-API"]="#27ae60"
    ["WebSocket"]="#01a9d4"
    ["SQLite"]="#003b57"
)

echo "准备添加 ${#labels[@]} 个标签..."
echo ""

# 计数器
success_count=0
fail_count=0

# 遍历所有标签
for label in "${!labels[@]}"; do
    color="${labels[$label]}"

    echo -n "➕ 添加标签: $label ... "

    # 调用 Gitee API
    response=$(curl -s -X POST \
        "https://gitee.com/api/v5/repos/$REPO/labels" \
        -H "Authorization: token $GITEE_TOKEN" \
        -H "Content-Type: application/json" \
        -d "{\"name\": \"$label\", \"color\": \"$color\"}" 2>&1)

    # 检查是否成功
    if echo "$response" | grep -q "id"; then
        echo "✅ 成功"
        ((success_count++))
    elif echo "$response" | grep -q "already exists"; then
        echo "⚠️  已存在"
        ((success_count++))
    else
        echo "❌ 失败"
        echo "   响应: $response"
        ((fail_count++))
    fi

    # 避免请求过快
    sleep 0.2
done

echo ""
echo "======================================"
echo "  完成！"
echo "======================================"
echo "✅ 成功: $success_count 个"
if [ $fail_count -gt 0 ]; then
    echo "❌ 失败: $fail_count 个"
fi
echo ""
echo "👉 访问仓库查看标签："
echo "   https://gitee.com/cszfs/skill-tool"
echo ""
