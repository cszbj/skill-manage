#!/bin/bash
# Gitee 标签一键添加脚本 - 简化版
#
# 使用步骤：
# 1. 访问 https://gitee.com/settings/token 生成令牌
# 2. 复制令牌
# 3. 运行：export GITEE_TOKEN='你的令牌'
# 4. 运行：./scripts/add-labels-quick.sh

set -e

echo "================================"
echo "  Gitee 项目标签一键添加工具"
echo "================================"
echo ""

# 仓库信息
REPO="cszfs/skill-tool"
API_BASE="https://gitee.com/api/v5"

# 检查 Token
if [ -z "$GITEE_TOKEN" ]; then
    echo "❌ 未设置 GITEE_TOKEN"
    echo ""
    echo "获取步骤："
    echo "1. 访问：https://gitee.com/settings/token"
    echo "2. 点击'生成新令牌'"
    echo "3. 勾选权限：projects, repositories"
    echo "4. 复制生成的令牌"
    echo ""
    echo "然后运行："
    echo "  export GITEE_TOKEN='你的令牌'"
    echo "  ./scripts/add-labels-quick.sh"
    exit 1
fi

echo "✅ Token 已设置"
echo "📦 仓库：$REPO"
echo ""

# 定义标签（只添加最重要的）
declare -A labels=(
    # 编程语言
    ["Python"]="#3572A5"
    ["TypeScript"]="#2b7489"

    # 框架
    ["FastAPI"]="#009688"
    ["React"]="#61dafb"

    # AI/ML
    ["AI"]="#ff6b6b"
    ["LLM"]="#4ec9b0"
    ["Claude"]="#9b59b6"
    ["OpenAI"]="#10a37f"

    # 应用场景
    ["Agent"]="#e74c3c"
    ["Automation"]="#2ecc71"

    # 工具
    ["Docker"]="#2496ed"
)

echo "准备添加 ${#labels[@]} 个核心标签..."
echo ""

success=0
failed=0

for label in "${!labels[@]}"; do
    color="${labels[$label]}"

    echo -n "➕ $label ... "

    response=$(curl -s -X POST "$API_BASE/repos/$REPO/labels" \
        -H "Authorization: token $GITEE_TOKEN" \
        -H "Content-Type: application/json" \
        -d "{\"name\": \"$label\", \"color\": \"$color\"}" 2>&1)

    if echo "$response" | grep -q "id\|already exists"; then
        echo "✅"
        ((success++))
    else
        echo "❌"
        ((failed++))
    fi

    sleep 0.15
done

echo ""
echo "================================"
echo "  完成！"
echo "================================"
echo "✅ 成功: $success 个"
if [ $failed -gt 0 ]; then
    echo "❌ 失败: $failed 个"
fi
echo ""
echo "👉 查看标签："
echo "   https://gitee.com/cszfs/skill-tool"
echo ""
