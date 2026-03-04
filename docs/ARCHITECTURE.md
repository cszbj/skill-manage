# Enterprise Skill Runtime - 架构文档

## 概述

企业级技能运行时是一个模块化系统，用于管理、验证和执行技能，同时与多个 LLM 提供商集成以支持工具调用代理。

## 核心架构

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
│     ├── example_skill/  (示例技能)                           │
│     │   ├── skill.yaml                                       │
│     │   └── handler.py                                       │
│     ├── calculator/      (计算器)                             │
│     ├── weather/         (天气查询)                           │
│     └── search_documents/ (知识库检索)                        │
└─────────────────────────────────────────────────────────────┘
```

## 模块边界

### Runtime Layer (runtime/)

**职责**: 技能生命周期管理和执行

| 模块 | 职责 | 依赖 |
|------|------|------|
| `registry.py` | 技能注册、发现、生命周期管理 | loader, validator |
| `executor.py` | 技能执行、超时控制、审计日志 | registry |
| `loader.py` | 动态加载技能处理程序 | validator |
| `validator.py` | schema 验证 | yaml, jsonschema |

**严格边界规则**:
- Runtime 不依赖任何 LLM 实现
- Runtime 不依赖 Agent 层
- Runtime 仅通过 `skill.yaml` 和 `handler.py` 与技能交互

### Agent Layer (agent/)

**职责**: 工具调用协调和路由

| 模块 | 职责 | 依赖 |
|------|------|------|
| `orchestrator.py` | 多步骤工具调用编排 | llm, router |
| `router.py` | LLM 工具调用到技能的映射 | executor |

**严格边界规则**:
- Agent 依赖 Runtime 的 executor
- Agent 通过统一接口调用所有 LLM 适配器
- Router 不执行业务逻辑，仅路由

### LLM Layer (llm/)

**职责**: 统一的 LLM 接口

| 模块 | 职责 |
|------|------|
| `anthropic_adapter.py` | Claude API 适配 |
| `openai_adapter.py` | OpenAI API 适配 |
| `deepseek_adapter.py` | DeepSeek API 适配 |

**严格边界规则**:
- 所有适配器实现相同的接口: `generate()`, `generate_stream()`
- 统一工具调用输出格式
- 适配器之间无依赖

## 技能规范

### 目录结构

```
skills/<skill_name>/
  ├── skill.yaml    # 技能定义和 schema
  └── handler.py    # 实现代码
```

### skill.yaml 规范

```yaml
name: skill_name              # 必需，小写字母开头
version: 1.0.0                # 必需，语义版本
description: 技能描述          # 必需，10-500字符
author: 作者名称               # 可选
timeout: 30                   # 可选，默认30秒

parameters:                   # 可选，技能参数
  - name: param_name
    type: string|number|boolean|array|object
    required: true|false
    default: 默认值
    description: 参数描述
    enum: [值1, 值2]          # 可选，枚举值

tools:                        # 可选，工具定义
  - name: tool_name
    description: 工具描述
    parameters:
      - name: arg_name
        type: string
        required: true

permissions:                   # 可选，权限声明
  - resource: "资源名"
    actions: ["action1", "action2"]

dependencies:                  # 可选，依赖声明
  - "other_skill"
```

### handler.py 规范

```python
class SkillNameHandler:
    """技能处理程序类名必须以 Handler 结尾"""

    def __init__(self, config: dict = None):
        """初始化处理程序"""
        self.config = config or {}

    async def execute(self, parameters: dict, context: dict = None) -> dict:
        """
        主要执行方法（必需）

        Args:
            parameters: 输入参数
            context: 执行上下文

        Returns:
            包含结果的字典
        """
        return {
            "success": True,
            "data": {...}
        }

    async def tool_method(self, arg: type) -> dict:
        """工具方法（可选）"""
        return {"result": ...}

    def get_tools(self) -> dict:
        """返回可用工具映射（可选）"""
        return {
            "tool_method": self.tool_method
        }
```

## LLM 工具调用统一格式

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

## 代理编排流程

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

## 错误处理策略

| 层级 | 错误类型 | 处理方式 |
|------|----------|----------|
| Validator | Schema 验证失败 | 返回详细错误列表 |
| Loader | 技能加载失败 | 抛出 SkillLoadError |
| Executor | 执行超时 | 抛出 ExecutionTimeoutError |
| Executor | 权限拒绝 | 抛出 PermissionDeniedError |
| Orchestrator | 工具执行失败 | 根据 stop_on_first_error 配置 |
| LLM Adapter | API 错误 | 抛出带原始错误信息的异常 |

## 审计日志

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
