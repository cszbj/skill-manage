# 如何创建 A 类技能（可直接使用的技能）

## 技能分类说明

系统将技能分为三类：

- **A 类**：可直接由模型调用、开箱即用
  - 有工具定义（parameters 或 tools）
  - handler 已真正实现（不是占位符）
  - `is_usable=True`
  - 无外部网络依赖、无复杂外部依赖

- **B 类**：需要一定外部依赖/配置，但已有可执行骨架
  - 有工具定义（parameters 或 tools）
  - handler 未实现（占位符）或需要外部服务/依赖
  - 有网络权限、外部依赖等

- **C 类**：仅文档/占位技能，需要进一步加工
  - 纯文档型（Claude Code 格式）
  - `is_usable=False`
  - 没有工具定义且没有参数

## 为什么当前技能是 B 类？

当前 `flags`、`skill_lookup`、`agents_sdk` 被分类为 B 类，原因是：

1. ✅ **有 parameters**：在 `skill.yaml` 中定义了参数，router 可以自动生成工具
2. ✅ **is_usable=True**：legacy 格式默认 `is_usable=True`
3. ❌ **handler 未实现**：`handler.py` 中的 `execute()` 方法只是占位符，返回：
   ```python
   return {
       "success": False,
       "error": "Handler not yet implemented. Please refer to SKILL.md for workflow details."
   }
   ```

系统会自动检测这种占位符实现，并将其降级为 B 类。

## 如何创建 A 类技能？

### 步骤 1：创建技能目录结构

```
skills/
  your_skill/
    skill.yaml      # 技能配置（必须）
    handler.py      # 处理器实现（必须）
    README.md       # 可选：技能说明
```

### 步骤 2：编写 skill.yaml

必须包含 `parameters` 字段，让 router 可以生成工具：

```yaml
name: your_skill
version: 1.0.0
description: 你的技能描述
author: Your Name
timeout: 30
parameters:
  - name: action
    type: string
    required: true
    enum:
      - info
      - execute
    description: 操作类型
permissions: []
dependencies: []
```

### 步骤 3：实现 handler.py

**关键**：handler 必须真正实现功能，不能是占位符！

```python
"""Handler for your_skill."""

from __future__ import annotations
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class YourSkillHandler:
    """Handler for your_skill."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute your_skill."""
        action = parameters.get("action", "info")
        
        if action == "info":
            return {
                "success": True,
                "message": "技能信息",
                "available_actions": ["info", "execute"],
            }
        
        if action == "execute":
            # 实现真正的业务逻辑
            result = self._do_something(parameters)
            return {
                "success": True,
                "result": result,
            }
        
        return {
            "success": False,
            "error": f"Unknown action: {action}",
        }
    
    def _do_something(self, params: Dict[str, Any]) -> Any:
        """实现具体的业务逻辑"""
        # 这里实现真正的功能
        return {"status": "done"}
```

### 步骤 4：避免被降级为 B 类

确保 handler 实现满足以下条件：

1. ✅ **不要返回占位符错误**：
   ```python
   # ❌ 错误：会被识别为占位符
   return {
       "success": False,
       "error": "Handler not yet implemented..."
   }
   
   # ✅ 正确：实现真正的逻辑
   return {
       "success": True,
       "result": actual_result
   }
   ```

2. ✅ **避免外部网络依赖**：
   - 如果技能需要网络访问，会被降级为 B 类
   - 如果必须使用网络，在 `permissions` 中声明，接受 B 类分类

3. ✅ **避免复杂外部依赖**：
   - 如果 `dependencies` 列表不为空，会被降级为 B 类
   - 如果必须使用外部依赖，接受 B 类分类

### 步骤 5：验证分类

创建技能后，运行：

```bash
# 重新初始化注册表
python3 -c "
import asyncio
from pathlib import Path
from runtime.registry import SkillRegistry

async def main():
    registry = SkillRegistry(Path('skills'))
    await registry.initialize()
    skill = registry.get_skill('your_skill')
    print(f'Category: {skill.category}')
    print(f'Is usable: {skill.is_usable}')
    print(f'Has parameters: {bool(skill.parameters)}')
    print(f'Has tools: {bool(skill.tools)}')

asyncio.run(main())
"
```

## 示例：将 B 类技能升级为 A 类

以 `flags` 技能为例，要将其升级为 A 类：

1. **修改 handler.py**，实现真正的功能：
   ```python
   async def execute(self, parameters, context=None):
       action = parameters.get("action", "info")
       
       if action == "info":
           return {
               "success": True,
               "message": "Feature flags management",
               "available_actions": ["info", "check", "compare"],
           }
       
       if action == "check":
           flag_name = parameters.get("flag_name")
           # 实现真正的 flag 检查逻辑
           return {
               "success": True,
               "flag": flag_name,
               "enabled": True,  # 实际检查结果
           }
       
       # ... 其他 action 实现
   ```

2. **确保 skill.yaml 有 parameters**（已有）

3. **确保没有外部依赖**（如果需要网络访问，保持 B 类）

4. **重新初始化注册表**，系统会自动重新分类

## 总结

创建 A 类技能的关键：

1. ✅ 有 `parameters` 或 `tools` 定义
2. ✅ `handler.py` 真正实现功能（不是占位符）
3. ✅ `is_usable=True`（legacy 格式默认就是 True）
4. ✅ 无网络权限、无外部依赖（否则会被降级为 B）

如果技能需要外部服务或依赖，B 类分类是合理的，表示"可用但需要配置"。
