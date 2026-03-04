# Enterprise Skill Runtime

> 企业级技能运行时系统 - 用于构建工具调用代理的 LLM 集成框架

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Version](https://img.shields.io/badge/version-1.0.0-green.svg)](https://gitee.com/cszfs/skill-tool)

[![Gitee stars](https://gitee.com/cszfs/skill-tool/badge/star.svg?theme=dark)](https://gitee.com/cszfs/skill-tool/stargazers)
[![Gitee forks](https://gitee.com/cszfs/skill-tool/badge/fork.svg?theme=dark)](https://gitee.com/cszfs/skill-tool/members)
[![Gitee issues](https://gitee.com/cszfs/skill-tool/badge/issues.svg?theme=dark)](https://gitee.com/cszfs/skill-tool/issues)

## 项目状态

| 状态 | 说明 |
|------|------|
| 🚀 **版本** | v1.0.0 (Release) |
| 📅 **最后更新** | 2026-03-04 |
| 🔄 **维护模式** | ✅ 积极维护 |
| 🛡️ **安全** | ✅ 通过安全审计 |
| 📜 **许可** | MIT License |

### 维护声明

本项目正在积极维护中。我们欢迎：
- 🐛 Bug 报告
- 💡 功能建议
- 📝 文档改进
- 🔧 代码贡献

详见[贡献指南](CONTRIBUTING.md)和[安全政策](SECURITY.md)。

---

## Features

- **Skill Registry**: Auto-discovery and validation of skills from `/skills` directory
- **Skill Schema Validation**: JSON Schema-based validation with `skill.yaml`
- **Skill Execution Runtime**: Timeout support, error handling, and audit logging
- **Multi-step Tool Calling**: Agent orchestrator for complex workflows
- **LLM Adapters**: Unified interface for Anthropic, OpenAI, and DeepSeek
- **Tool Router**: Maps LLM tool calls to skill executions

## Project Structure

```
skills/
  <skill_name>/
    skill.yaml      # Skill definition and schema
    handler.py      # Implementation

runtime/
  registry.py      # Skill registry and lifecycle management
  executor.py      # Skill execution with timeout/error handling
  validator.py     # Schema validation
  loader.py        # Dynamic skill loading

llm/
  anthropic_adapter.py
  openai_adapter.py
  deepseek_adapter.py

agent/
  orchestrator.py  # Multi-step tool-calling agent
  router.py        # Tool routing from LLM to skills

app/
  main.py          # CLI application
```

## Installation

```bash
pip install -r requirements.txt
```

Set your API key in `.env` or environment:
```bash
export ANTHROPIC_API_KEY=your_key
# or
export OPENAI_API_KEY=your_key
# or
export DEEPSEEK_API_KEY=your_key
```

## Usage

### Interactive Mode

```bash
python -m app.main --provider anthropic --interactive
```

### Single Prompt

```bash
python -m app.main --provider anthropic --prompt "What's the weather in Tokyo?"
```

### List Available Skills

```bash
python -m app.main --list-skills
```

## Web UI (API + Frontend)

### Start API server

```bash
pip install -r requirements.txt
uvicorn app.api_server:app --reload --port 8000
```

Environment (optional):

```bash
export SKLL_LLM_PROVIDER=anthropic   # or openai / deepseek / glm (if available)
export SKLL_LLM_MODEL=your_model
export SKLL_CORS_ORIGINS=http://localhost:5173

# Optional (default off): when importing Claude Code skills, let the LLM suggest skill.yaml `parameters`
# while keeping deterministic fallbacks and strict validation.
export SKLL_SKILLGEN_USE_LLM=1
export SKLL_SKILLGEN_LLM_TIMEOUT=15
export SKLL_SKILLGEN_LLM_MAX_TOKENS=512
export SKLL_SKILLGEN_LLM_TEMPERATURE=0.2
```

### Start frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend reads `VITE_API_BASE_URL` (see `frontend/env.example`). If not set, it defaults to `http://localhost:8000`.

### docs_writer skill & docs writing flow

This project ships with a built-in `docs_writer` skill that can create and edit Markdown documents under the project-level `docs/` directory. It is fully wired through the SkillRuntime (registry → executor → API → frontend).

Once the backend is running, you can do a system-level check for this skill:

1. **Check overall health**

   - Call `GET /api/health`
   - You will see:
     - `total_skills`, `loaded_skills`, `enabled_skills`, `execution_records`
     - plus:
       - `usable_skills`: number of skills that passed a lightweight smoke test
       - `unusable_skills`: number of skills that failed smoke test
       - `categories`: aggregated A/B/C counts

2. **Verify docs_writer is registered**

   - Call `GET /api/skills` and locate `docs_writer`
   - It should contain at least these parameters:
     - `action` (enum: `info` / `write` / `append`, required)
     - `path` (optional, target document path relative to `docs/`, e.g. `guide/intro.md`)
     - `content` (optional, Markdown content to write or append)
   - Its `category` should be `A` and `is_usable` should be `true` (startup runs a smoke test for all enabled skills, including `docs_writer`).

3. **Invoke docs_writer via the generic execute API**

   - Call `POST /api/skills/execute` with a body like:

   ```json
   {
     "skill_name": "docs_writer",
     "parameters": {
       "action": "write",
       "path": "getting-started.md",
       "content": "# Getting Started\\n\\nThis file was written via docs_writer."
     }
   }
   ```

   - Expected:
     - Response contains `success: true`, an `execution_id`, and `duration_ms`
     - A file `docs/getting-started.md` is created under the project root

4. **Use the frontend to call docs_writer via a unified form**

   With the frontend running:

   - Open the **Skills** page, search for `docs_writer`
   - Click the skill name to open **Skill Detail**
   - In the *Parameters* card:
     - choose `action` = `write` or `append`
     - set `path` (for example `guide/intro.md`)
     - set `content` to any Markdown text
   - Click **Execute skill**
   - The result appears in the *Execution response* card, and the corresponding file under `docs/` will be created or updated.

## Documentation

- 📚 [完整文档](docs/PROJECT_STRUCTURE.md) - 项目结构和目录说明
- 🏗️ [系统架构](docs/ARCHITECTURE.md) - 详细架构文档
- 🚀 [部署指南](docs/DEPLOYMENT.md) - Docker和传统部署
- 🧪 [测试指南](docs/TESTING.md) - 单元测试和集成测试
- 📊 [分析报告](docs/reports/) - 项目分析报告

## Quick Start

### 1. 环境设置

```bash
# 运行环境设置脚本
./setup.sh

# 或手动安装
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 添加API密钥
```

### 2. 运行服务

```bash
# 启动所有服务（Web UI）
./start.sh

# 或使用命令行模式
./run.sh --provider anthropic --interactive
```

### 3. Docker部署（推荐）

```bash
# 一键启动
docker-compose up -d

# 访问服务
# 前端: http://localhost:5173
# 后端: http://localhost:8000
# API文档: http://localhost:8000/docs
```

## Creating a New Skill

See [测试指南](docs/TESTING.md) for detailed testing instructions.

Create a new directory under `skills/`:

```bash
skills/my_skill/
├── skill.yaml      # Skill definition
└── handler.py      # Implementation
```

## License

MIT License

详见 [LICENSE](LICENSE) 文件。

---

## 社区和支持

### 🤝 贡献

我们欢迎各种形式的贡献！请阅读：

- 📖 [贡献指南](CONTRIBUTING.md) - 如何参与开发
- 📜 [行为准则](CODE_OF_CONDUCT.md) - 社区行为规范
- 🔒 [安全政策](SECURITY.md) - 安全漏洞报告流程

### 📞 获取帮助

如果您有任何问题或建议：

- 📧 **Email**: 948827486@qq.com
- 🌐 **Gitee**: https://gitee.com/cszfs/skill-tool
- 📋 **Issues**: [提交问题或建议](https://gitee.com/cszfs/skill-tool/issues)

### 📚 文档

- 📖 [完整文档](PROJECT_STRUCTURE.md) - 项目结构和目录说明
- 🏗️ [系统架构](docs/ARCHITECTURE.md) - 详细架构文档
- 🚀 [部署指南](docs/DEPLOYMENT.md) - Docker和传统部署
- 🧪 [测试指南](docs/TESTING.md) - 单元测试和集成测试
- 📊 [分析报告](docs/reports/) - 项目分析报告

### 🌟 致谢

感谢所有为本项目做出贡献的开发者！

---

## 版权声明

© 2026 Enterprise Skill Runtime. All rights reserved.

本软件按"原样"提供，不提供任何形式的明示或暗示保证。
详见 [LICENSE](LICENSE) 文件。
