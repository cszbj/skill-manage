# Claude Code Skill 运行时化方案分析

## 📊 当前实现状态

### 已成功运行的技能
- ✅ **docx**: 有 `handler.py` + `skill.yaml` + `SKILL.md`
- ✅ **weather**: 有 `handler.py` + `skill.yaml` + `SKILL.md`

### 系统识别机制

根据代码分析，系统的格式识别优先级是：

```python
# runtime/validator.py:validate_skill()
if skill_yaml.exists() and handler_py.exists():
    # → 识别为 legacy 格式（可执行）
elif skill_md.exists():
    # → 识别为 Claude Code 格式（文档）
```

**关键发现**：当同时存在 `handler.py` + `skill.yaml` 时，系统会**优先识别为 legacy 格式**，从而跳过 Claude Code 的占位符处理，直接使用真正的 handler 执行。

---

## ✅ 方案可行性分析

### 1. **理论上可行**

**核心原理**：
- 系统通过文件存在性判断格式
- `handler.py` + `skill.yaml` 的存在会触发 legacy 格式处理
- legacy 格式的 handler 会被真正执行，而不是返回文档

**验证**：
- ✅ docx 和 weather 都已成功运行
- ✅ 系统正确识别为 legacy 格式
- ✅ handler 的 `execute()` 方法被正常调用

### 2. **通用性评估**

#### ✅ **可以直接应用的场景**

**类型 A：简单 API 调用类技能**
- **特点**：主要逻辑是调用外部 API 或执行命令
- **示例**：weather（curl API）、http_request、git_operations
- **handler 模式**：
  ```python
  async def execute(self, params, context):
      # 1. 解析参数
      # 2. 调用外部 API/命令
      # 3. 格式化返回结果
  ```
- **难度**：⭐⭐（简单）

**类型 B：文件操作类技能**
- **特点**：创建、读取、转换文件
- **示例**：docx、xlsx、pptx、pdf、image_processing
- **handler 模式**：
  ```python
  async def execute(self, params, context):
      # 1. 解析参数
      # 2. 使用库创建/处理文件（python-docx, openpyxl等）
      # 3. 保存到 output 目录
  ```
- **难度**：⭐⭐⭐（中等，需要了解库 API）

#### ⚠️ **需要额外处理的场景**

**类型 C：复杂工作流类技能**
- **特点**：需要多步骤、条件判断、状态管理
- **示例**：redlining（文档修订）、multi-step_analysis
- **挑战**：
  - SKILL.md 中的工作流描述需要转换为代码逻辑
  - 可能需要多个工具方法，而不仅仅是 `execute()`
  - 需要处理中间状态和错误恢复
- **难度**：⭐⭐⭐⭐（复杂）

**类型 D：需要 LLM 参与决策的技能**
- **特点**：SKILL.md 中明确要求 LLM 阅读文档后做决策
- **示例**：某些需要"理解上下文"才能执行的技能
- **挑战**：
  - 无法完全自动化，仍需要 LLM 参与
  - handler 可能只能提供"辅助工具"，而不是完整执行
- **难度**：⭐⭐⭐⭐⭐（非常复杂，可能不适合完全自动化）

---

## 🎯 通用 Handler 模板

基于 docx 和 weather 的实现，可以抽象出一个通用模板：

### 模板结构

```python
"""
Handler for {skill_name} skill - wraps Claude Code format into executable code.
"""

import asyncio
import subprocess
import json
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class {SkillName}Handler:
    """{Skill description}"""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)
        self._skill_md_content = self.config.get("_skill_md_content", "")

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行{skill_name}技能。

        Args:
            parameters: 执行参数（从 skill.yaml 定义）
            context: 执行上下文

        Returns:
            执行结果字典
        """
        action = parameters.get('action', 'default')

        try:
            # 根据 action 分发到不同方法
            if action == 'action1':
                return await self._action1(parameters)
            elif action == 'action2':
                return await self._action2(parameters)
            else:
                return {
                    "success": False,
                    "error": f"未知的操作类型: {action}",
                    "available_actions": ['action1', 'action2']
                }
        except Exception as e:
            logger.error(f"执行{skill_name}技能失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def _action1(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """实现具体操作1"""
        # TODO: 实现逻辑
        pass

    async def _action2(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """实现具体操作2"""
        # TODO: 实现逻辑
        pass

    async def _run_python_script(self, script: str) -> str:
        """运行Python脚本的辅助方法"""
        process = await asyncio.create_subprocess_exec(
            'python3', '-c', script,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(self.skill_dir)
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            error_msg = stderr.decode()
            logger.error(f"Python脚本执行失败: {error_msg}")
            raise Exception(f"Script execution failed: {error_msg}")

        return stdout.decode()

    async def _run_command(self, command: str, cwd: Optional[str] = None) -> Dict[str, Any]:
        """运行shell命令的辅助方法"""
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd or str(self.skill_dir)
        )
        stdout, stderr = await process.communicate()

        return {
            "returncode": process.returncode,
            "stdout": stdout.decode(),
            "stderr": stderr.decode()
        }
```

### skill.yaml 模板

```yaml
name: {skill_name}
version: 1.0.0
author: "Enterprise Skill Runtime"
license: "Proprietary"
timeout: 30
description: "{从 SKILL.md front matter 提取}"

parameters:
  - name: action
    type: string
    required: true
    description: "操作类型"
    enum: ["action1", "action2"]

  - name: param1
    type: string
    required: false
    description: "参数1说明"

  - name: param2
    type: string
    required: false
    description: "参数2说明"

permissions:
  - resource: filesystem
    actions: ["read", "write"]
  - resource: network
    actions: ["read"]

dependencies:
  - {required_package1}
  - {required_package2}
```

---

## ⚠️ 注意事项和限制

### 1. **SKILL.md 必须保留**

- ✅ 系统仍然会读取 `SKILL.md` 的 front matter 来获取元数据
- ✅ 保留原始文档有助于理解和维护
- ⚠️ 不要删除 `SKILL.md`，否则可能影响格式识别

### 2. **参数定义需要手动提取**

- ⚠️ `skill.yaml` 中的 `parameters` 需要从 `SKILL.md` 中**手动提取和定义**
- ⚠️ 不同技能的参数结构差异很大，无法完全自动化
- 💡 **建议**：创建一个参数提取辅助工具，从 SKILL.md 的 front matter 自动生成基础模板

### 3. **Handler 逻辑需要根据技能定制**

- ⚠️ 每个技能的 `execute()` 实现逻辑不同
- ⚠️ 需要理解 SKILL.md 中的工作流，转换为代码
- 💡 **建议**：
  - 对于简单技能（API调用、文件操作），可以快速实现
  - 对于复杂技能，可能需要分阶段实现，先支持核心功能

### 4. **依赖管理**

- ⚠️ `skill.yaml` 中的 `dependencies` 需要手动列出
- ⚠️ 系统不会自动安装依赖，需要确保环境中有这些包
- 💡 **建议**：在 handler 中添加依赖检查逻辑

### 5. **错误处理**

- ⚠️ handler 需要处理各种异常情况
- ⚠️ 建议返回结构化的错误信息，便于调试
- ✅ docx 和 weather 的实现已经包含了基本的错误处理

---

## 🚀 实施建议

### 阶段 1：快速验证（已完成）
- ✅ docx 和 weather 已成功运行
- ✅ 验证了方案的可行性

### 阶段 2：创建工具和模板（推荐）

**2.1 创建 Handler 生成器**

```python
# runtime/handler_generator.py

class HandlerGenerator:
    """为 Claude Code skill 生成 handler.py 和 skill.yaml"""
    
    def generate_from_skill_md(self, skill_name: str, skill_md_path: Path):
        """从 SKILL.md 生成基础 handler 和 yaml"""
        # 1. 解析 SKILL.md front matter
        # 2. 生成 handler.py 模板
        # 3. 生成 skill.yaml 模板
        # 4. 返回生成的文件内容
        pass
```

**2.2 创建技能模板库**

- 为常见技能类型创建模板：
  - `api_call_handler_template.py` - API 调用类
  - `file_operation_handler_template.py` - 文件操作类
  - `command_execution_handler_template.py` - 命令执行类

### 阶段 3：批量处理（可选）

对于已有的 Claude Code skills：
1. 识别技能类型（API/文件/命令/复杂）
2. 选择合适的模板
3. 生成 handler.py 和 skill.yaml
4. 手动调整参数定义和执行逻辑
5. 测试验证

---

## 📋 检查清单

在为一个 Claude Code skill 添加 handler 和 yaml 时，检查以下项：

### Handler 检查项
- [ ] Handler 类名符合规范（`{SkillName}Handler`）
- [ ] 实现了 `__init__(config)` 方法
- [ ] 实现了 `async execute(parameters, context)` 方法
- [ ] 工作目录设置为 `self.skill_dir`
- [ ] 输出目录设置为 `self.output_dir`（项目根目录/output）
- [ ] 包含错误处理和日志记录
- [ ] 方法命名清晰（如 `_create_document`, `_fetch_weather`）

### skill.yaml 检查项
- [ ] `name` 与技能目录名一致
- [ ] `description` 从 SKILL.md front matter 提取
- [ ] `parameters` 完整定义了所有需要的参数
- [ ] 每个参数有 `type`, `required`, `description`
- [ ] `permissions` 正确配置（filesystem/network）
- [ ] `dependencies` 列出了所有需要的包/工具

### 功能检查项
- [ ] 技能可以正常加载（`/api/skills` 能看到）
- [ ] 工具可以正常注册（`/api/tools` 能看到）
- [ ] 执行接口可以调用（`/api/skills/execute`）
- [ ] 输出文件生成到正确位置
- [ ] 错误情况有合理的错误信息

---

## 🎯 结论

### ✅ **是的，所有 Claude Code skill 都可以通过添加 handler.py 和 skill.yaml 来运行**

**前提条件**：
1. 技能的核心逻辑可以转换为代码（不是纯文档说明）
2. 有足够的信息来定义参数和执行逻辑
3. 愿意手动实现或调整 handler 代码

### 📊 **适用性评估**

| 技能类型 | 适用性 | 难度 | 建议 |
|---------|--------|------|------|
| API 调用类 | ⭐⭐⭐⭐⭐ | ⭐⭐ | 直接应用模板 |
| 文件操作类 | ⭐⭐⭐⭐ | ⭐⭐⭐ | 需要了解库 API |
| 命令执行类 | ⭐⭐⭐⭐ | ⭐⭐ | 直接应用模板 |
| 简单工作流 | ⭐⭐⭐ | ⭐⭐⭐⭐ | 需要设计状态管理 |
| 复杂工作流 | ⭐⭐ | ⭐⭐⭐⭐⭐ | 可能需要重构 |
| LLM 决策类 | ⭐ | ⭐⭐⭐⭐⭐ | 不适合完全自动化 |

### 💡 **最佳实践**

1. **保留 SKILL.md**：作为文档和参考
2. **使用模板**：从 docx/weather 的实现中提取通用模式
3. **渐进式实现**：先实现核心功能，再逐步完善
4. **测试验证**：每个技能都要测试加载、注册、执行三个环节
5. **文档化**：在 handler 中添加清晰的注释说明

---

## 🔄 下一步行动

1. **创建通用模板**：基于 docx 和 weather 的实现
2. **创建生成工具**：自动生成 handler.py 和 skill.yaml 的基础结构
3. **建立技能库**：为常见技能类型建立模板库
4. **完善文档**：记录每个技能的 handler 实现要点
