# Enterprise Skill Runtime - 架构分析与改进方案

## 📊 当前系统架构分析

### 现有流程

```
┌─────────┐      ┌─────────┐      ┌──────────────┐      ┌──────────┐
│ 用户提问 │ ───> │ LLM分析 │ ───> │ 调用docx技能 │ ───> │ 返回文档 │
└─────────┘      └─────────┘      └──────────────┘      └──────────┘
                                                            │
                                                            v
┌─────────┐      ┌─────────┐      ┌──────────────┐      ┌──────────┐
│ 最终答案 │ <─── │ LLM总结 │ <─── │ bash执行命令 │ <─── │ LLM阅读  │
└─────────┘      └─────────┘      └──────────────┘      └──────────┘
```

### 问题总结

| 问题 | 描述 | 影响 |
|------|------|------|
| **文档驱动而非代码执行** | Claude Code技能只返回SKILL.md文档，需要LLM手动执行bash命令 | 没有真正"运行"技能 |
| **缺少handler自动生成** | 导入Claude Code技能时，没有创建可执行的handler.py | 技能无法直接执行 |
| **工作目录错误** | bash命令在根目录执行，文件生成位置错误 | 文件管理混乱 |
| **两步执行模式** | 需要LLM理解文档→手动执行命令→解析结果 | 效率低、易出错 |

---

## 🎯 用户需求

根据您的反馈：
- "应该是倒入通过的skill后增加一些如hander的东西，能够运行起来这个skill"
- "程序不要修改原版的skill"
- "如果需要可以增加内容"

**核心需求**：导入Claude Code技能后，自动生成可执行的handler代码，使技能能够真正运行并返回结果。

---

## 🛠️ 改进方案

### 方案A：自动生成Wrapper Handler（推荐）

**原理**：为Claude Code格式技能自动生成Python handler，将文档转换为可执行代码。

#### 架构流程

```
┌─────────┐      ┌─────────┐      ┌──────────────┐      ┌──────────┐
│ 用户提问 │ ───> │ LLM分析 │ ───> │ 调用docx技能 │ ───> │ 直接执行 │
└─────────┘      └─────────┘      └──────────────┘      └──────────┘
                                                            │
                                                            v
┌─────────┐      ┌─────────┐      ┌──────────────┐      ┌──────────┐
│ 最终答案 │ <─── │ LLM总结 │ <─── │ handler执行  │ <─── │ 返回结果 │
└─────────┘      └─────────┘      └──────────────┘      └──────────┘
```

#### 实现步骤

**1. 创建Handler生成器**

```python
# runtime/handler_generator.py

class HandlerGenerator:
    """自动为Claude Code技能生成可执行的handler.py"""

    def generate_handler(self, skill_name: str, skill_md_content: str, config: dict) -> str:
        """
        根据SKILL.md内容生成handler.py代码

        生成的handler会：
        1. 解析SKILL.md中的命令示例
        2. 将命令包装为Python函数
        3. 提供execute()方法供运行时调用
        """
        # 分析SKILL.md中的bash代码块
        bash_examples = self._extract_bash_examples(skill_md_content)

        # 生成handler代码
        handler_code = f'''"""
Auto-generated handler for {skill_name} skill.
This file wraps the Claude Code format skill (SKILL.md) into executable code.
"""

import asyncio
import subprocess
import json
from pathlib import Path
from typing import Dict, Any

class {self._to_pascal_case(skill_name)}Handler:
    """Auto-generated handler for {skill_name} skill."""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {{}}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir / "output"
        self.output_dir.mkdir(exist_ok=True)

    async def execute(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute the skill with given parameters.

        This is a wrapper that follows the workflow from SKILL.md.
        The actual implementation depends on the specific skill.
        """
        # TODO: 根据skill类型实现具体逻辑
        # 这里只是一个模板，实际需要根据SKILL.md内容生成

        return {{
            "success": True,
            "message": "Skill executed successfully",
            "parameters": parameters
        }}
'''

        return handler_code

    def _extract_bash_examples(self, content: str) -> list:
        """从SKILL.md提取bash代码块示例"""
        import re
        pattern = r'```bash\n(.*?)```'
        return re.findall(pattern, content, re.DOTALL)

    def _to_pascal_case(self, name: str) -> str:
        """转换为PascalCase"""
        return ''.join(word.capitalize() for word in name.split('_'))
```

**2. 修改加载器以支持handler生成**

```python
# 在runtime/loader.py中修改

class SkillLoader:
    def load_handler(self, skill_name: str) -> Any:
        # ... 现有代码 ...

        skill_path = self.skills_dir / skill_name
        handler_file = skill_path / "handler.py"
        skill_md = skill_path / "SKILL.md"

        # 优先级：已有handler.py > 自动生成 > SKILL.md
        if handler_file.exists():
            # 加载现有handler
            pass
        elif skill_md.exists() and config.get("_format") == "claude-code":
            # 检查是否有自动生成的handler
            auto_handler = skill_path / "handler_auto.py"
            if auto_handler.exists():
                # 加载自动生成的handler
                handler_file = auto_handler
            else:
                # 自动生成handler
                from .handler_generator import HandlerGenerator
                generator = HandlerGenerator()
                handler_code = generator.generate_handler(
                    skill_name,
                    config.get("_skill_md_content"),
                    config
                )
                # 保存生成的handler
                auto_handler.write_text(handler_code)
                handler_file = auto_handler
                # 使用生成的handler
        # ... 继续加载handler ...
```

**3. 为具体技能实现执行逻辑**

需要为不同类型的技能实现不同的执行模式：

- **docx技能**：生成Python脚本调用docx库创建Word文档
- **weather技能**：执行curl获取天气数据并解析
- **pptx/xlsx技能**：类似处理

**4. 修复工作目录问题**

```python
# 在agent/bash_tool.py中修改

class BashTool:
    async def execute(self, command: str, timeout: Optional[int] = None,
                     working_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        执行bash命令，支持指定工作目录

        Args:
            command: 要执行的命令
            timeout: 超时时间（秒）
            working_dir: 工作目录（如果为None，使用当前skill目录）
        """
        # 如果没有指定工作目录，尝试使用当前skill目录
        if working_dir is None:
            context = kwargs.get('context', {})
            skill_name = context.get('skill_name')
            if skill_name:
                from pathlib import Path
                working_dir = str(Path(self.skills_dir) / skill_name)

        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=working_dir  # 设置工作目录
        )
        # ... 其余代码 ...
```

---

### 方案B：增强LLM编排（轻量级）

**原理**：不修改handler，而是增强system prompt，让LLM更智能地执行。

#### 修改system prompt

```python
# 在agent/orchestrator.py中修改

system_prompt = """你是一个智能助手，可以使用提供的工具来帮助用户。

**Claude Code 格式技能的特殊处理：**
当你调用一个 Claude Code 格式技能（如 weather、docx 等）时，它会返回 SKILL.md 文档内容。
这是该技能的使用说明，而不是执行结果。你需要：

1. 仔细阅读 SKILL.md 中的说明
2. **重要**：使用 skill 目录作为工作目录
3. 按照说明中的步骤执行操作（使用 bash 工具）
4. 确保输出文件生成到正确的位置（skill/output/ 目录）

**工作目录规则**：
- 执行命令时，使用 `cd skills/<skill_name>/` 进入技能目录
- 输出文件应保存到 `skills/<skill_name>/output/` 目录
- 在回复中明确显示生成的文件路径

例如：
```bash
cd skills/docx
python -c "
from docx import Document
doc = Document()
doc.add_paragraph('Hello')
doc.save('output/test.docx')
"
```
"""
```

**优点**：简单快速
**缺点**：仍然依赖LLM理解和执行，不是真正的代码执行

---

### 方案C：混合模式（最佳）

结合方案A和方案B：
1. 为常用技能（docx, weather等）手动编写优化的handler
2. 为其他技能自动生成基础handler
3. 保留LLM编排作为备选方案

#### 目录结构

```
skills/
├── docx/
│   ├── SKILL.md           # 原始Claude Code技能
│   ├── skill.yaml         # 技能配置（新增）
│   ├── handler.py         # 优化的执行handler（新增）
│   └── output/            # 输出目录（新增）
├── weather/
│   ├── SKILL.md
│   ├── skill.yaml
│   ├── handler.py
│   └── output/
└── template/
    ├── SKILL.md
    ├── skill.yaml
    └── handler.py
```

---

## 📝 推荐实现步骤

### 第一阶段：修复工作目录问题（快速）

1. 修改 `bash_tool.py` 支持设置工作目录
2. 修改 `orchestrator.py` 的system prompt，明确使用skill目录
3. 测试weather和docx技能

### 第二阶段：实现Handler自动生成（中期）

1. 创建 `runtime/handler_generator.py`
2. 修改 `runtime/loader.py` 支持自动生成
3. 为docx技能实现具体的执行逻辑
4. 测试自动生成功能

### 第三阶段：优化常用技能（长期）

1. 为docx、weather、pptx等常用技能手动编写优化的handler
2. 添加单元测试
3. 性能优化和错误处理

---

## 🔧 具体修改建议

### 1. 立即可做的修改

**修改system prompt以使用正确的工作目录：**

```python
# agent/orchestrator.py 第114行附近

system_prompt = """你是一个智能助手，可以使用提供的工具来帮助用户。

**重要规则：工作目录和文件路径**
- 执行技能相关命令时，必须先 cd 到对应的技能目录
- 所有输出文件必须保存到 skills/<skill_name>/output/ 目录
- 在回复中明确显示生成的文件完整路径

**Claude Code 格式技能的特殊处理：**
当你调用一个 Claude Code 格式技能（如 weather、docx 等）时，它会返回 SKILL.md 文档内容。
这是该技能的使用说明，而不是执行结果。你需要：

1. 仔细阅读 SKILL.md 中的说明
2. 进入技能目录：`cd skills/<skill_name>/`
3. 按照说明执行命令，并确保输出到 output/ 目录
4. 向用户汇报结果和文件路径

例如，如果需要创建Word文档：
```bash
cd skills/docx
mkdir -p output
python -c "from docx import Document; doc = Document(); doc.add_paragraph('Hello'); doc.save('output/test.docx')"
```
然后在回复中明确说明：✅ 文档已创建：skills/docx/output/test.docx
"""
```

### 2. 为docx技能创建handler

创建 `skills/docx/handler.py`：

```python
"""Handler for docx skill - wraps Claude Code format into executable code."""

import asyncio
import subprocess
from pathlib import Path
from typing import Dict, Any

class DocxHandler:
    """Handler for DOCX document creation and manipulation."""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir / "output"
        self.output_dir.mkdir(exist_ok=True)

    async def execute(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute docx skill.

        Parameters can include:
        - action: 'create', 'read', 'convert', etc.
        - content: document content (for creation)
        - filename: output filename
        """
        action = parameters.get('action', 'create')
        filename = parameters.get('filename', 'document.docx')

        if action == 'create':
            return await self._create_document(parameters)
        elif action == 'read':
            return await self._read_document(parameters)
        else:
            return {
                "success": False,
                "error": f"Unknown action: {action}"
            }

    async def _create_document(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new Word document."""
        content = params.get('content', 'Default content')
        filename = params.get('filename', 'output.docx')
        output_path = self.output_dir / filename

        # 使用python-docx库创建文档
        script = f'''
from docx import Document
doc = Document()
doc.add_paragraph("{content}")
doc.save("{output_path}")
print("Document created: {output_path}")
'''

        result = await self._run_python_script(script)

        return {
            "success": True,
            "output_file": str(output_path),
            "result": result
        }

    async def _run_python_script(self, script: str) -> str:
        """Run a Python script and return output."""
        process = await asyncio.create_subprocess_exec(
            'python3', '-c', script,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(self.skill_dir)
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            raise Exception(f"Script failed: {stderr.decode()}")

        return stdout.decode()

    async def _read_document(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Read a Word document using pandoc."""
        filepath = params.get('filepath')

        # 使用pandoc转换为markdown
        process = await asyncio.create_subprocess_exec(
            'pandoc', '--track-changes=all', filepath,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        return {
            "success": True,
            "content": stdout.decode()
        }
```

---

## 📊 方案对比

| 方案 | 复杂度 | 执行效率 | 可靠性 | 推荐度 |
|------|--------|----------|--------|--------|
| 方案A：自动生成Handler | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| 方案B：增强LLM编排 | ⭐ | ⭐⭐ | ⭐⭐ | ⭐⭐ |
| 方案C：混合模式 | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

---

## ✅ 总结

根据您的需求"应该是倒入通过的skill后增加一些如hander的东西，能够运行起来这个skill"，我推荐：

1. **短期**：修改system prompt，使用正确的工作目录
2. **中期**：实现handler自动生成功能
3. **长期**：为常用技能手动编写优化的handler

这样可以：
- ✅ 不修改原始SKILL.md文件
- ✅ 自动生成必要的handler和skill.yaml
- ✅ 技能能够真正执行并返回结果
- ✅ 文件生成到正确的目录
- ✅ 实现真正的skill运行时
