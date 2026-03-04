#!/bin/bash

# 测试技能导入和 smoke test 功能的脚本

API_URL="${API_URL:-http://localhost:8000}"

if [ -z "$1" ]; then
    echo "用法: $0 <skill_url> [skill_name]"
    echo ""
    echo "示例:"
    echo "  $0 https://skillsmp.com/zh/xxx/your_skill.zip"
    echo "  $0 https://skillsmp.com/zh/xxx/your_skill.zip my_test_skill"
    echo ""
    echo "或者使用技能页面链接（会自动解析 ZIP 链接）:"
    echo "  $0 https://skillsmp.com/zh/xxx/your_skill"
    exit 1
fi

SKILL_URL="$1"
SKILL_NAME="${2:-}"

echo "=========================================="
echo "测试技能导入和 Smoke Test 功能"
echo "=========================================="
echo ""
echo "技能链接: $SKILL_URL"
if [ -n "$SKILL_NAME" ]; then
    echo "技能名称: $SKILL_NAME"
fi
echo "API 地址: $API_URL"
echo ""

# 构建请求体
if [ -n "$SKILL_NAME" ]; then
    REQUEST_BODY=$(cat <<EOF
{
  "source_path": "$SKILL_URL",
  "new_name": "$SKILL_NAME"
}
EOF
)
else
    REQUEST_BODY=$(cat <<EOF
{
  "source_path": "$SKILL_URL"
}
EOF
)
fi

echo "正在导入技能..."
echo ""

# 发送导入请求
RESPONSE=$(curl -s -X POST "$API_URL/api/skills/import" \
    -H "Content-Type: application/json" \
    -d "$REQUEST_BODY")

# 检查 curl 是否成功
if [ $? -ne 0 ]; then
    echo "❌ 请求失败：无法连接到 API 服务器"
    echo "   请确保后端服务正在运行: ./start.sh"
    exit 1
fi

# 使用 Python 格式化 JSON（如果可用）
if command -v python3 &> /dev/null; then
    FORMATTED_RESPONSE=$(echo "$RESPONSE" | python3 -m json.tool 2>/dev/null)
    if [ $? -eq 0 ]; then
        echo "$FORMATTED_RESPONSE"
    else
        echo "$RESPONSE"
    fi
else
    echo "$RESPONSE"
fi

echo ""
echo "=========================================="
echo "结果分析"
echo "=========================================="

# 检查响应中是否包含错误
if echo "$RESPONSE" | grep -q '"success":\s*false'; then
    echo "❌ 导入失败"
    ERROR_MSG=$(echo "$RESPONSE" | grep -o '"detail":"[^"]*"' | head -1 | sed 's/"detail":"\(.*\)"/\1/')
    if [ -n "$ERROR_MSG" ]; then
        echo "   错误信息: $ERROR_MSG"
    fi
    exit 1
fi

# 提取关键信息
SKILL_NAME_RESULT=$(echo "$RESPONSE" | grep -o '"skill_name":"[^"]*"' | head -1 | sed 's/"skill_name":"\(.*\)"/\1/')
SMOKE_SUCCESS=$(echo "$RESPONSE" | grep -o '"success":\s*\(true\|false\)' | head -1 | grep -o '\(true\|false\)')
SMOKE_TEST_SUCCESS=$(echo "$RESPONSE" | grep -A 2 '"smoke_test"' | grep -o '"success":\s*\(true\|false\)' | grep -o '\(true\|false\)')
SMOKE_ERROR=$(echo "$RESPONSE" | grep -A 3 '"smoke_test"' | grep -o '"error":"[^"]*"' | sed 's/"error":"\(.*\)"/\1/')
IS_USABLE=$(echo "$RESPONSE" | grep -o '"is_usable":\s*\(true\|false\)' | grep -o '\(true\|false\)')

echo ""
if [ -n "$SKILL_NAME_RESULT" ]; then
    echo "✅ 技能名称: $SKILL_NAME_RESULT"
fi

if [ "$SMOKE_SUCCESS" = "true" ]; then
    echo "✅ 导入成功"
else
    echo "❌ 导入失败"
fi

if [ -n "$SMOKE_TEST_SUCCESS" ]; then
    if [ "$SMOKE_TEST_SUCCESS" = "true" ]; then
        echo "✅ Smoke Test 通过"
    else
        echo "❌ Smoke Test 失败"
        if [ -n "$SMOKE_ERROR" ] && [ "$SMOKE_ERROR" != "null" ]; then
            echo "   错误信息: $SMOKE_ERROR"
        fi
    fi
fi

if [ -n "$IS_USABLE" ]; then
    if [ "$IS_USABLE" = "true" ]; then
        echo "✅ 技能可用"
    else
        echo "⚠️  技能不可用（可能因为 smoke test 失败）"
    fi
fi

echo ""
echo "=========================================="
echo "下一步"
echo "=========================================="
echo ""
if [ -n "$SKILL_NAME_RESULT" ]; then
    echo "查看技能详情:"
    echo "  curl $API_URL/api/skills/$SKILL_NAME_RESULT"
    echo ""
    echo "执行技能:"
    echo "  curl -X POST $API_URL/api/skills/$SKILL_NAME_RESULT/execute \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"parameters\": {...}}'"
fi
