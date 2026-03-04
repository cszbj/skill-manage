#!/bin/bash
# Enterprise Skill Runtime 启动脚本

# 设置 API 密钥
export GLM_API_KEY="7063c1a7263d4506888a70e1739eb5a1.mpaXFVfmiJgN4BHY"

# 运行应用
/Users/lucifer/miniconda3/bin/python -m app.main --provider glm "$@"
