# 项目目录结构

Enterprise Skill Runtime 项目的目录结构说明。

## 📁 目录结构

```
skill-tool/
├── README.md                    # 项目主页和快速开始
├── LICENSE                      # MIT开源许可证
├── .gitignore                   # Git忽略配置
├── .env.example                 # 环境变量示例
├── .dockerignore                # Docker忽略配置
├── __init__.py                  # 包入口点
│
├── requirements.txt             # 生产环境依赖
├── requirements-dev.txt         # 开发环境依赖
├── pytest.ini                   # 测试配置
├── Dockerfile                   # Docker镜像配置
├── docker-compose.yml           # Docker Compose配置
│
├── docs/                        # 📁 文档目录
│   ├── ARCHITECTURE.md           # 系统架构文档
│   ├── DATABASE_DESIGN.md        # 数据库设计文档
│   ├── DEPLOYMENT.md             # 部署指南（Docker + 传统）
│   ├── TESTING.md                # 测试指南
│   └── reports/                  # 📁 分析和报告
│       ├── 2024-03-04-comprehensive-analysis.md
│       ├── 2024-03-04-fix-verification.md
│       └── 2024-03-04-open-source-prep.md
│
├── src/                         # 📁 源代码（建议重命名）
│   ├── runtime/                 # 运行时核心
│   │   ├── registry.py          # 技能注册表
│   │   ├── executor.py          # 技能执行器
│   │   ├── validator.py         # Schema验证
│   │   ├── loader.py            # 技能加载器
│   │   ├── storage.py           # 数据库存储
│   │   ├── models.py            # 数据模型
│   │   ├── handler_generator.py # Handler生成器
│   │   └── verifier.py          # 技能验证器
│   │
│   ├── llm/                     # LLM适配器
│   │   ├── __init__.py
│   │   ├── anthropic_adapter.py # Anthropic Claude
│   │   ├── openai_adapter.py    # OpenAI GPT
│   │   ├── deepseek_adapter.py  # DeepSeek
│   │   └── glm_adapter.py       # 智谱GLM
│   │
│   ├── agent/                   # 代理层
│   │   ├── __init__.py
│   │   ├── orchestrator.py      # 多步骤编排
│   │   ├── router.py            # 工具路由
│   │   └── bash_tool.py         # Bash工具
│   │
│   ├── app/                     # 应用层
│   │   ├── __init__.py
│   │   ├── main.py              # CLI入口
│   │   ├── api.py               # API应用（旧）
│   │   ├── api_server.py        # API服务器
│   │   ├── models.py            # 数据模型
│   │   ├── security.py          # 安全配置
│   │   └── routes/              # API路由
│   │       ├── skills.py
│   │       ├── execution.py
│   │       └── tools.py
│   │
│   └── skills/                  # 技能目录
│       ├── weather/             # 天气技能
│       ├── docx/                # Word文档技能
│       ├── xlsx/                # Excel技能
│       ├── docs_writer/         # 文档编写技能
│       ├── flags/               # 功能开关技能
│       └── test/                # 测试技能
│
├── frontend/                    # 📁 前端（React + TypeScript）
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── lib/
│       │   ├── api.ts
│       │   ├── http.ts
│       │   ├── types.ts
│       │   └── utils.ts
│       └── pages/
│           ├── DashboardPage.tsx
│           ├── SkillsPage.tsx
│           ├── ChatPage.tsx
│           └── ...
│
├── tests/                       # 📁 测试
│   ├── conftest.py              # pytest配置和fixtures
│   ├── test_runtime/            # Runtime模块测试
│   ├── test_llm/                # LLM模块测试
│   ├── test_agent/              # Agent模块测试
│   ├── test_api/                # API模块测试
│   └── test_skills/             # 技能测试
│
├── scripts/                     # 📁 辅助脚本
│   ├── test.sh                  # 运行测试
│   ├── diagnose_skills.py       # 诊断技能
│   ├── sanity_tool_loop.py      # 工具循环测试
│   ├── test_database_storage.py # 数据库存储测试
│   └── test_skill_execution.py  # 技能执行测试
│
├── bin/                         # 📁 可执行脚本（建议整理）
│   ├── run.sh                   # 运行CLI
│   ├── setup.sh                 # 环境设置
│   ├── start.sh                 # 启动服务
│   ├── stop.sh                  # 停止服务
│   ├── status.sh                # 查看状态
│   └── skillctl                 # 技能控制工具
│
├── data/                        # 📁 运行时数据（Git忽略）
│   └── skills.db                # SQLite数据库
│
└── output/                      # 📁 输出文件（Git忽略）
    ├── art/                     # 艺术类输出
    ├── docx/                    # Word文档输出
    └── test_skill/             # 测试技能输出
```

## 📝 目录说明

### 核心目录

| 目录 | 说明 | Git |
|------|------|-----|
| `src/runtime/` | 技能运行时核心 | ✅ 跟踪 |
| `src/llm/` | LLM适配器 | ✅ 跟踪 |
| `src/agent/` | 代理和路由 | ✅ 跟踪 |
| `src/app/` | 应用和API | ✅ 跟踪 |
| `src/skills/` | 技能实现 | ✅ 跟踪 |
| `frontend/` | 前端应用 | ✅ 跟踪 |
| `tests/` | 测试代码 | ✅ 跟踪 |

### 配置目录

| 目录 | 说明 | Git |
|------|------|-----|
| `docs/` | 文档 | ✅ 跟踪 |
| `scripts/` | 辅助脚本 | ✅ 跟踪 |
| `bin/` | 可执行脚本 | ✅ 跟踪 |

### 运行时目录

| 目录 | 说明 | Git |
|------|------|-----|
| `data/` | 运行时数据 | ❌ 忽略 |
| `output/` | 输出文件 | ❌ 忽略 |

### 配置文件

| 文件 | 说明 |
|------|------|
| `requirements.txt` | 生产依赖 |
| `requirements-dev.txt` | 开发依赖 |
| `pytest.ini` | 测试配置 |
| `Dockerfile` | Docker镜像 |
| `docker-compose.yml` | Docker Compose |
| `.env.example` | 环境变量示例 |
| `.gitignore` | Git忽略配置 |
| `.dockerignore` | Docker忽略配置 |

## 🎯 建议的改进

### 1. 重命名根目录 `src/` 子目录

当前根目录下的 `runtime/`, `llm/`, `agent/`, `app/`, `skills/` 可以移到 `src/` 目录下：

```bash
src/
├── runtime/
├── llm/
├── agent/
├── app/
└── skills/
```

**优点**：
- 更清晰的项目结构
- 易于打包和分发
- 符合Python项目标准

**缺点**：
- 需要更新所有导入路径
- 可能破坏现有功能

### 2. 创建 `bin/` 目录

将可执行脚本移到 `bin/` 目录：

```bash
bin/
├── run.sh
├── setup.sh
├── start.sh
├── stop.sh
├── status.sh
└── skillctl
```

**优点**：
- 根目录更清爽
- 脚本集中管理

**缺点**：
- 需要更新用户习惯
- 路径变长

### 3. 使用 `src/` 布局

这是Python项目的最佳实践：

```
skill-tool/
├── src/
│   └── skill_tool/
│       ├── __init__.py
│       ├── runtime/
│       ├── llm/
│       ├── agent/
│       └── app/
├── tests/
├── pyproject.toml
└── setup.py
```

**优点**：
- 符合Python标准
- 避免导入冲突
- 易于安装为包

**缺点**：
- 大量重构
- 可能影响现有功能

## 💡 当前状态

当前项目采用**扁平化结构**，所有源代码在根目录：

```
runtime/
llm/
agent/
app/
skills/
```

这种结构的优点：
- ✅ 简单直观
- ✅ 导入路径短
- ✅ 易于开发

缺点：
- ⚠️ 根目录文件较多
- ⚠️ 不符合Python标准

## 📋 维护建议

1. **保持当前结构**（短期）
   - 已经可以正常工作
   - 不要为了"标准"而重构

2. **文档集中管理**（已完成 ✅）
   - 所有文档在 `docs/` 目录
   - 报告在 `docs/reports/` 目录

3. **脚本集中管理**（可选）
   - 考虑创建 `bin/` 目录
   - 或者保持现状

4. **清理无用文件**（已完成 ✅）
   - 删除测试文件
   - 删除重复依赖

## 🔗 相关文档

- [架构文档](docs/ARCHITECTURE.md)
- [部署指南](docs/DEPLOYMENT.md)
- [测试指南](docs/TESTING.md)
- [README](README.md)
