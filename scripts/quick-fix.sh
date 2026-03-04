#!/bin/bash
# 项目问题快速修复脚本

set -e

echo "======================================"
echo "  项目问题快速修复工具"
echo "======================================"
echo ""

# 1. 删除 .env 文件
echo "1️⃣  删除 .env 文件..."
if [ -f .env ]; then
    rm .env
    echo "✅ .env 文件已删除"
else
    echo "ℹ️  .env 文件不存在"
fi

# 2. 删除 .DS_Store 文件
echo ""
echo "2️⃣  删除 .DS_Store 文件..."
find . -name ".DS_Store" -delete 2>/dev/null && echo "✅ .DS_Store 文件已删除" || echo "ℹ️  没有找到 .DS_Store"

# 3. 更新 .gitignore
echo ""
echo "3️⃣  更新 .gitignore..."
if ! grep -q "^\.DS_Store$" .gitignore; then
    cat >> .gitignore << 'EOF'

# macOS
.DS_Store
.AppleDouble
.LSOverride

# Runtime artifacts
*.db
*.log
__pycache__/
*.pyc
EOF
    echo "✅ .gitignore 已更新"
else
    echo "ℹ️  .gitignore 已经包含相关规则"
fi

# 4. 创建新的 .env 文件
echo ""
echo "4️⃣  创建新的 .env 文件..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ .env 文件已创建（基于 .env.example）"
    echo "⚠️  请编辑 .env 文件添加您的 API 密钥"
else
    echo "ℹ️  .env 文件已存在"
fi

echo ""
echo "======================================"
echo "  修复完成！"
echo "======================================"
echo ""
echo "下一步："
echo "1. 编辑 .env 文件添加 API 密钥"
echo "2. 运行：git add -A"
echo "3. 运行：git commit -m 'chore: 清理敏感文件和系统文件'"
echo "4. 运行：git push origin dev-1.0"
echo ""
