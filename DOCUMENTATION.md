# Enterprise Skill Runtime - 完整文档

## 📋 目录

- [项目概述](#项目概述)
- [快速开始](#快速开始)
- [系统架构](#系统架构)
- [安装配置](#安装配置)
- [使用指南](#使用指南)
- [开发指南](#开发指南)
- [API 参考](#api-参考)
- [数据库存储](#数据库存储)
- [故障排除](#故障排除)

---

## 项目概述

Enterprise Skill Runtime 是一个企业级技能运行时系统，支持 LLM 集成和工具调用代理。

### 核心特性

- **技能注册表**：自动发现和验证 `/skills` 目录中的技能
- **Schema 验证**：基于 JSON Schema 的 `skill.yaml` 验证
- **执行运行时**：超时支持、错误处理和审计日志
- **多步骤工具调用**：复杂工作流的代理编排器
- **LLM 适配器**：统一接口支持 Anthropic、OpenAI、DeepSeek
- **工具路由器**：将 LLM 工具调用映射到技能执行

### 项目结构

```
skill-tool/
├── skills/              # 技能目录
│   ├── <skill_name>/
│   │   ├── skill.yaml  # 技能定义和 schema
│   │   ├── handler.py  # 实现代码
│   │   └── SKILL.md    # Claude Code 格式文档（可选）
├── runtime/            # 运行时核心
│   ├── registry.py     # 技能注册表和生命周期管理
│   ├── executor.py     # 技能执行器
│   ├── validator.py    # Schema 验证器
│   ├── loader.py       # 动态技能加载器
│   ├── storage.py      # 数据库存储层
│   └── models.py       # 数据模型
├── llm/               # LLM 适配器
│   ├── anthropic_adapter.py
│   ├── openai_adapter.py
│   └── deepseek_adapter.py
├── agent/             # 代理层
│   ├── orchestrator.py # 多步骤工具调用编排
│   └── router.py       # 工具路由器
├── app/               # 应用层
│   ├── main.py        # CLI 入口
│   ├── api_server.py  # API 服务器
│   └── api.py         # API 路由
├── frontend/          # Web 前端
└── scripts/           # 辅助脚本
```

---

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境变量

创建 `.env` 文件：

```bash
# LLM API 密钥（选择一个）
export ANTHROPIC_API_KEY=your_key
# 或
export OPENAI_API_KEY=your_key
# 或
export DEEPSEEK_API_KEY=your_key

# 数据库配置（可选）
export SKILL_DATABASE_PATH="data/skills.db"
export SKILL_USE_DATABASE="true"
export SKILL_CACHE_ENABLED="true"

# API 服务器配置（可选）
export SKILL_LLM_PROVIDER="anthropic"
export SKILL_CORS_ORIGINS="http://localhost:5173"
```

### 启动方式

#### 1. 命令行模式

```bash
# 交互模式
python -m app.main --provider anthropic --interactive

# 单次执行
python -m app.main --provider anthropic --prompt "What's the weather in Tokyo?"

# 列出可用技能
python -m app.main --list-skills
```

#### 2. API 服务器模式

```bash
# 启动后端
uvicorn app.api_server:app --reload --port 8000

# 启动前端
cd frontend
npm install
npm run dev
```

#### 3. 使用启动脚本

```bash
# 启动服务
./start.sh

# 查看状态
./status.sh

# 停止服务
./stop.sh
```

---

## 系统架构

### 分层架构

```
┌─────────────────────────────────────────────────────────────┐
│                        Application Layer                     │
│                    (app/main.py - CLI 入口)                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Agent Orchestration                     │
│  ┌─────────────────┐         ┌─────────────────────────┐   │
│  │  Orchestrator   │────────▶│     ToolRouter          │   │
│  │  (多步骤工作流)  │         │   (工具调用路由)         │   │
│  └─────────────────┘         └─────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                         Runtime Layer                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ Registry │  │ Executor │  │ Loader   │  │Validator │   │
│  │ (注册表)  │  │ (执行器)  │  │ (加载器)  │  │ (验证器)  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                          LLM Layer                           │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐    │
│  │  Anthropic   │ │    OpenAI    │ │    DeepSeek      │    │
│  │   Adapter    │ │   Adapter    │ │    Adapter       │    │
│  └──────────────┘ └──────────────┘ └──────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                         Skills Layer                         │
│   skills/                                                   │
│     ├── docx/          (Word 文档处理)                       │
│     ├── weather/       (天气查询)                            │
│     └── <your_skill>/  (自定义技能)                          │
└─────────────────────────────────────────────────────────────┘
```

### 模块边界

#### Runtime Layer (runtime/)

**职责**: 技能生命周期管理和执行

| 模块 | 职责 | 依赖 |
|------|------|------|
| `registry.py` | 技能注册、发现、生命周期管理 | loader, validator, storage |
| `executor.py` | 技能执行、超时控制、审计日志 | registry |
| `loader.py` | 动态加载技能处理程序 | validator |
| `validator.py` | schema 验证 | yaml, jsonschema |
| `storage.py` | 数据库持久化存储 | sqlite3 |

**严格边界规则**:
- Runtime 不依赖任何 LLM 实现
- Runtime 不依赖 Agent 层
- Runtime 仅通过 `skill.yaml` 和 `handler.py` 与技能交互

#### Agent Layer (agent/)

**职责**: 工具调用协调和路由

| 模块 | 职责 | 依赖 |
|------|------|------|
| `orchestrator.py` | 多步骤工具调用编排 | llm, router |
| `router.py` | LLM 工具调用到技能的映射 | executor |

**严格边界规则**:
- Agent 依赖 Runtime 的 executor
- Agent 通过统一接口调用所有 LLM 适配器
- Router 不执行业务逻辑，仅路由

#### LLM Layer (llm/)

**职责**: 统一的 LLM 接口

| 模块 | 职责 |
|------|------|
| `anthropic_adapter.py` | Claude API 适配 |
| `openai_adapter.py` | OpenAI API 适配 |
| `deepseek_adapter.py` | DeepSeek API 适配 |
| `glm_adapter.py` | GLM API 适配 |

**严格边界规则**:
- 所有适配器实现相同的接口: `generate()`, `generate_stream()`
- 统一工具调用输出格式
- 适配器之间无依赖

---

## 安装配置

### 依赖要求

- Python 3.9+
- Node.js 16+ (用于前端)
- SQLite 3 (内置)

### Python 依赖

```bash
pip install -r requirements.txt
```

主要依赖：
- `fastapi` - Web 框架
- `uvicorn` - ASGI 服务器
- `pydantic` - 数据验证
- `pyyaml` - YAML 解析
- `jsonschema` - Schema 验证
- `anthropic` - Anthropic API
- `openai` - OpenAI API
- `python-docx` - Word 文档处理
- `aiohttp` - 异步 HTTP 客户端

### 前端依赖

```bash
cd frontend
npm install
```

---

## 使用指南

### 创建新技能

#### 目录结构

```
skills/my_skill/
  ├── skill.yaml    # 技能配置（必须）
  ├── handler.py    # 处理器实现（必须）
  └── README.md     # 可选：技能说明
```

#### skill.yaml 规范

```yaml
name: my_skill              # 必需，小写字母开头
version: 1.0.0              # 必需，语义版本
description: 技能描述        # 必需，10-500字符
author: 作者名称             # 可选
timeout: 30                 # 可选，默认30秒

parameters:                 # 可选，技能参数
  - name: action
    type: string
    required: true
    enum: ["info", "execute"]
    description: 操作类型

  - name: input
    type: string
    required: false
    description: 输入参数

tools:                      # 可选，工具定义
  - name: do_something
    description: 做某事
    parameters:
      - name: arg1
        type: string
        required: true

permissions:                # 可选，权限声明
  - resource: "filesystem"
    actions: ["read", "write"]
  - resource: "network"
    actions: ["read"]

dependencies:               # 可选，依赖声明
  - "requests"
  - "aiohttp"
```

#### handler.py 规范

```python
"""Handler for my_skill."""

from __future__ import annotations
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class MySkillHandler:
    """Handler for my_skill."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化处理程序"""
        self.config = config or {}
        from pathlib import Path
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir / "output"
        self.output_dir.mkdir(exist_ok=True)

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        主要执行方法（必需）

        Args:
            parameters: 输入参数
            context: 执行上下文

        Returns:
            包含结果的字典
        """
        action = parameters.get("action", "info")

        if action == "info":
            return {
                "success": True,
                "message": "技能信息",
                "available_actions": ["info", "execute"],
            }

        if action == "execute":
            # 实现真正的业务逻辑
            result = await self._do_something(parameters)
            return {
                "success": True,
                "result": result,
            }

        return {
            "success": False,
            "error": f"Unknown action: {action}",
        }

    async def _do_something(self, params: Dict[str, Any]) -> Any:
        """实现具体的业务逻辑"""
        # 这里实现真正的功能
        return {"status": "done"}

    async def do_tool_method(self, arg: str) -> Dict[str, Any]:
        """工具方法（可选）"""
        return {"result": arg}

    def get_tools(self) -> Dict[str, Any]:
        """返回可用工具映射（可选）"""
        return {
            "do_tool_method": self.do_tool_method
        }
```

### 技能分类

系统将技能分为三类：

#### A 类（可直接使用）

- 有工具定义（parameters 或 tools）
- handler 已真正实现（不是占位符）
- `is_usable=True`
- 无外部网络依赖、无复杂外部依赖

#### B 类（需要配置）

- 有工具定义（parameters 或 tools）
- handler 未实现（占位符）或需要外部服务/依赖
- 有网络权限、外部依赖等

#### C 类（仅文档）

- 纯文档型（Claude Code 格式）
- `is_usable=False`
- 没有工具定义且没有参数

### 导入 Claude Code 格式技能

系统支持导入 Claude Code 格式的技能（包含 `SKILL.md`）：

```bash
curl -X POST http://localhost:8000/api/skills/import \
  -H "Content-Type: application/json" \
  -d '{
    "source_path": "https://skillsmp.com/zh/xxx/your_skill.zip",
    "new_name": "my_skill"
  }'
```

系统会自动：
1. 检测 `SKILL.md` 文件
2. 解析 frontmatter 元数据
3. 生成 `skill.yaml`（如果不存在）
4. 生成 `handler.py`（如果不存在）
5. 注册并加载技能

---

## 开发指南

### LLM 工具调用统一格式

所有 LLM 适配器必须返回统一的工具调用格式：

```python
{
    "content": [                    # 内容块列表
        {
            "type": "text",
            "text": "响应文本"
        }
    ],
    "tool_calls": [                 # 工具调用列表
        {
            "id": "call_xxx",        # 工具调用 ID
            "name": "skill.tool",    # 完整工具名
            "arguments": {           # 参数对象
                "param": "value"
            }
        }
    ],
    "usage": {                      # Token 使用
        "input_tokens": 100,
        "output_tokens": 50,
        "total_tokens": 150
    },
    "model": "model-id",
    "id": "response-id"
}
```

### 代理编排流程

```
用户提示
    │
    ▼
┌──────────────────┐
│  1. 发送到 LLM   │
│  (携带工具列表)  │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  2. LLM 响应     │
│  (可能包含工具   │
│   调用请求)      │
└────────┬─────────┘
         │
         ▼
    有工具调用？
         │
    ┌────┴────┐
    │ Yes     │ No
    ▼         ▼
┌─────────┐  返回最终
│ 3. 路由  │  响应
│   工具   │
└────┬────┘
     │
     ▼
┌──────────────────┐
│  4. 执行技能     │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  5. 发送结果     │
│  回到 LLM        │
└────────┬─────────┘
         │
         ▼
      返回步骤 1
   (直到最大迭代次数)
```

### 错误处理策略

| 层级 | 错误类型 | 处理方式 |
|------|----------|----------|
| Validator | Schema 验证失败 | 返回详细错误列表 |
| Loader | 技能加载失败 | 抛出 SkillLoadError |
| Executor | 执行超时 | 抛出 ExecutionTimeoutError |
| Executor | 权限拒绝 | 抛出 PermissionDeniedError |
| Orchestrator | 工具执行失败 | 根据 stop_on_first_error 配置 |
| LLM Adapter | API 错误 | 抛出带原始错误信息的异常 |

### 审计日志

所有技能执行都被记录，包含：

- `execution_id`: 唯一标识符
- `skill_name`: 执行的技能
- `user_id`: 用户标识（可选）
- `session_id`: 会话标识（可选）
- `started_at` / `completed_at`: 时间戳
- `duration_ms`: 执行时长
- `success`: 是否成功
- `parameters`: 输入参数（敏感数据已编辑）
- `result`: 执行结果

---

## API 参考

### 健康检查

```
GET /api/health
```

响应：
```json
{
  "status": "healthy",
  "total_skills": 5,
  "loaded_skills": 4,
  "enabled_skills": 4,
  "execution_records": 10,
  "usable_skills": 3,
  "unusable_skills": 1,
  "categories": {
    "A": 2,
    "B": 1,
    "C": 1
  }
}
```

### 技能列表

```
GET /api/skills
```

响应：
```json
{
  "skills": [
    {
      "name": "weather",
      "version": "1.0.0",
      "description": "天气查询",
      "enabled": true,
      "loaded": true,
      "category": "A",
      "is_usable": true
    }
  ]
}
```

### 技能详情

```
GET /api/skills/{skill_name}
```

### 执行技能

```
POST /api/skills/execute
Content-Type: application/json

{
  "skill_name": "weather",
  "parameters": {
    "action": "get_current",
    "location": "Beijing"
  }
}
```

### 导入技能

```
POST /api/skills/import
Content-Type: application/json

{
  "source_path": "/path/to/skill",
  "new_name": "my_skill"
}
```

### 执行历史

```
GET /api/executions?limit=50&offset=0
```

---

## 数据库存储

### 概述

系统使用 SQLite 数据库持久化技能元数据和执行历史。

### 数据库结构

#### skills 表

```sql
CREATE TABLE skills (
    name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    description TEXT NOT NULL,
    author TEXT,
    timeout INTEGER DEFAULT 30,
    parameters TEXT,      -- JSON 字符串
    tools TEXT,           -- JSON 字符串
    permissions TEXT,     -- JSON 字符串
    dependencies TEXT,    -- JSON 字符串
    registered_at TEXT NOT NULL,
    loaded BOOLEAN DEFAULT 0,
    enabled BOOLEAN DEFAULT 1,
    format TEXT DEFAULT 'legacy',
    skill_md_content TEXT,
    updated_at TEXT NOT NULL
);
```

#### executions 表

```sql
CREATE TABLE executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT NOT NULL,
    execution_id TEXT NOT NULL UNIQUE,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    duration_ms REAL,
    success BOOLEAN DEFAULT 0,
    error TEXT,
    traceback TEXT,
    parameters TEXT,  -- JSON 字符串
    result TEXT,      -- JSON 字符串
    FOREIGN KEY (skill_name) REFERENCES skills(name) ON DELETE CASCADE
);
```

### 配置选项

```bash
# 数据库路径（默认：skills 目录的父目录/data/skills.db）
export SKILL_DATABASE_PATH="data/skills.db"

# 是否使用数据库存储（默认：true）
export SKILL_USE_DATABASE="true"

# 是否启用内存缓存（默认：true，提高性能）
export SKILL_CACHE_ENABLED="true"
```

### 查询示例

```bash
# 打开数据库
sqlite3 data/skills.db

# 查看所有技能
SELECT name, version, enabled, loaded FROM skills;

# 查看执行历史（最近 10 条）
SELECT skill_name, execution_id, started_at, success
FROM executions
ORDER BY started_at DESC
LIMIT 10;

# 统计每个技能的执行次数
SELECT skill_name, COUNT(*) as count
FROM executions
GROUP BY skill_name
ORDER BY count DESC;

# 统计成功率
SELECT
    skill_name,
    COUNT(*) as total,
    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful,
    ROUND(100.0 * SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) as success_rate
FROM executions
GROUP BY skill_name;
```

---

## 故障排除

### 常见问题

#### 1. 技能未加载

**检查项**:
- `skill.yaml` 是否正确
- `handler.py` 是否存在且正确
- 是否有依赖问题

**解决方法**:
```bash
# 查看日志
tail -f /tmp/skll-backend.log

# 运行诊断
python scripts/diagnose_skills.py
```

#### 2. 工具未注册

**检查项**:
- 技能是否有 `tools` 定义
- handler 是否有 `get_tools()` 方法
- 技能是否有 `parameters`

**解决方法**:
- 如果技能有 `parameters`，系统会自动创建默认工具
- 检查 `skill.yaml` 中的 `tools` 定义

#### 3. 模型不调用工具

**可能原因**:
1. 系统提示词不够明确
2. 工具描述不够清晰
3. 模型参数设置问题

**解决方法**:
- 尝试降低 `temperature`
- 改进工具描述
- 检查工具格式是否符合 JSON Schema

#### 4. 数据库文件权限错误

**错误**: `sqlite3.OperationalError: unable to open database file`

**解决**:
```bash
# 确保目录存在且有写权限
mkdir -p data
chmod 755 data
```

#### 5. 技能执行超时

**错误**: `ExecutionTimeoutError`

**解决**:
- 在 `skill.yaml` 中增加 `timeout` 值
- 优化 handler 执行效率

### 日志调试

启用详细日志：

```bash
export LOG_LEVEL=DEBUG
./start.sh
```

### 诊断工具

```bash
# 运行完整诊断
python scripts/diagnose_skills.py

# 测试技能执行
python scripts/test_skill_execution.py

# 测试数据库存储
python scripts/test_database_storage.py
```

---

## 扩展指南

### 添加新技能

1. 在 `skills/` 下创建目录
2. 添加 `skill.yaml` 和 `handler.py`
3. 重启应用以自动加载

### 添加新 LLM 适配器

1. 在 `llm/` 下创建新适配器文件
2. 实现统一接口: `generate()`, `generate_stream()`
3. 在 `llm/__init__.py` 中注册

### 扩展 Orchestrator

1. 继承 `AgentOrchestrator`
2. 重写 `run()` 方法
3. 在应用中使用自定义编排器

---

## 许可证

MIT
