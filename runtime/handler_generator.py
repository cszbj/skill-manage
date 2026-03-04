"""
Handler自动生成器 - 为Claude Code格式技能生成真正可执行的handler.py和skill.yaml
"""

import os
import json
import re
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class HandlerGenerator:
    """
    自动为Claude Code技能生成真正可用的handler.py和skill.yaml
    """

    SKILL_TYPES = {
        "docx": "document",
        "pptx": "presentation",
        "xlsx": "spreadsheet",
        "pdf": "pdf",
        "weather": "api",
    }

    def __init__(self):
        self.templates_dir = Path(__file__).parent.parent / "templates"

    def _llm_enabled(self) -> bool:
        """
        Whether to use LLM enhancements for skill generation.

        This is intentionally opt-in to keep generation deterministic by default.
        """
        return str(os.getenv("SKLL_SKILLGEN_USE_LLM", "0")).strip().lower() in ("1", "true", "yes", "on")

    def _skillgen_llm_timeout(self) -> int:
        v = os.getenv("SKLL_SKILLGEN_LLM_TIMEOUT", "15")
        try:
            return max(1, int(v))
        except Exception:
            return 15

    def _skillgen_llm_max_tokens(self) -> int:
        v = os.getenv("SKLL_SKILLGEN_LLM_MAX_TOKENS", "512")
        try:
            return max(64, int(v))
        except Exception:
            return 512

    def _skillgen_llm_temperature(self) -> float:
        v = os.getenv("SKLL_SKILLGEN_LLM_TEMPERATURE", "0.2")
        try:
            t = float(v)
            return min(1.0, max(0.0, t))
        except Exception:
            return 0.2

    async def generate_for_skill(self, skill_dir: Path, llm: Optional[object] = None) -> Tuple[bool, str]:
        """
        为技能目录生成handler和skill.yaml。

        核心逻辑：
        1. 读取 SKILL.md
        2. 尝试用 LLM 解析 SKILL.md，提取 actions + parameters + 每个 action 的实现代码
        3. 如果 LLM成功 解析，生成完整可执行的 handler + 带参数的 skill.yaml
        4. 如果 LLM 不可用或解析失败，回退到基础生成（只生成 info action）

        Returns:
            (success, message)
        """
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            return False, "SKILL.md not found"

        skill_name = skill_dir.name

        # 检查是否是已知类型（有硬编码模板的技能）
        if skill_name in self.SKILL_TYPES:
            # 使用已有的硬编码模板
            return self._generate_known_type_handler(skill_dir, skill_name)

        # ========== 新逻辑：尝试用 LLM 生成完整 handler ==========
        try:
            parsed = await self._parse_skill_with_llm(
                skill_name=skill_name,
                skill_md_path=skill_md,
                llm=llm,
            )

            if parsed and parsed.get("actions"):
                # LLM 解析成功，生成完整 handler
                self._generate_skill_yaml_with_params(
                    skill_dir, skill_name,
                    parsed.get("parameters", []),
                    parsed.get("description", ""),
                )
                self._generate_llm_handler(skill_dir, skill_name, parsed)
                return True, f"Generated full handler with {len(parsed['actions'])} actions for {skill_name}"
        except Exception as e:
            logger.warning(f"LLM handler generation failed for '{skill_name}': {e}")

        # ========== 回退：基础生成（只生成 info） ==========
        metadata = self._parse_skill_md(skill_md)

        # 即使没有 LLM，也要生成基础 parameters
        skill_type = self._detect_skill_type(skill_name, metadata)
        baseline_actions = self._baseline_actions_for_type(skill_name, skill_type)

        # 生成包含基础 action 的 parameters
        parameters = [
            {
                "name": "action",
                "type": "string",
                "required": True,
                "description": "操作类型",
                "enum": baseline_actions
            }
        ]

        self._generate_skill_yaml_with_params(skill_dir, skill_name, parameters, metadata.get("description", ""))

        # 生成基础 handler
        handler_path = skill_dir / "handler.py"
        self._generate_handler(handler_path, metadata, skill_name, skill_type)

        return True, f"Generated basic handler for {skill_name} (LLM not available or parsing failed)"

    async def _parse_skill_with_llm(
        self,
        skill_name: str,
        skill_md_path: Path,
        llm: Optional[object] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        用 LLM 分析 SKILL.md，提取：
        - actions: 可执行的动作列表
        - parameters: 全局参数 + 每个 action 的参数
        - implementations: 每个 action 的 Python 实现代码
        - description: 技能描述

        Returns:
            {
                "description": "...",
                "actions": [{"name": "...", "description": "...", "parameters": [...]}],
                "parameters": [...],
                "implementations": {"action_name": "async def _action_xxx(...): ..."}
            }
        """
        if llm is None or not hasattr(llm, "generate"):
            return None

        try:
            content = skill_md_path.read_text(encoding="utf-8")
        except Exception:
            return None

        # 限制输入长度
        excerpt = content[:8000]

        system = (
            "You are an expert Python code generator. "
            "Given a SKILL.md file, extract all executable actions and generate proper Python handler code. "
            "Return ONLY valid JSON, no markdown fences, no comments."
        )

        prompt = f"""
You are analyzing a Claude Code skill: '{skill_name}'.

SKILL.md content:
---
{excerpt}
---

Your task is to extract all actionable items from SKILL.md and produce executable Python code.

Output a JSON object with EXACTLY this structure:

{{
  "description": "A brief description of what this skill does (1-2 sentences)",
  "actions": [
    {{
      "name": "action_name_in_snake_case",
      "description": "What this action does",
      "parameters": [
        {{"name": "param_name", "type": "string", "required": true, "description": "..."}}
      ]
    }}
  ],
  "parameters": [
    {{"name": "action", "type": "string", "required": true, "description": "操作类型", "enum": ["action1", "action2", ...]}}
  ],
  "implementations": {{
    "action_name_in_snake_case": "async def _action_xxx(self, params, context):\\n        # 实现代码\\n        return {{'success': True, ...}}"
  }}
}}

IMPORTANT:
- Each action MUST have real executable Python code in "implementations"
- Use 'async def' for the handler methods
- The implementation should be complete, handle errors, and return proper dict
- Include 'action' as the first parameter with enum of all available actions
- If SKILL.md mentions tools like 'bash', 'read', 'write', 'grep', etc., generate code that calls them via subprocess or direct Python equivalents
- If SKILL.md mentions MCP tools or external APIs, generate code that makes HTTP requests or uses appropriate libraries

Return ONLY valid JSON, no markdown.
"""

        try:
            resp = await llm.generate(
                messages=[{"role": "user", "content": prompt}],
                system=system,
                tools=None,
                max_tokens=self._skillgen_llm_max_tokens() * 4,  # 需要更多 token 来生成代码
                temperature=self._skillgen_llm_temperature(),
                timeout=self._skillgen_llm_timeout() * 2,
            )
        except Exception as e:
            logger.warning(f"LLM call failed for parsing '{skill_name}': {e}")
            return None

        text = self._extract_text_from_llm_response(resp)
        if not text:
            return None

        parsed = self._parse_json_object(text)
        if not parsed:
            return None

        # 验证必要的字段
        if not parsed.get("actions") or not parsed.get("implementations"):
            logger.warning(f"LLM parse result missing required fields for '{skill_name}'")
            return None

        return parsed

    def _generate_skill_yaml_with_params(
        self,
        skill_dir: Path,
        skill_name: str,
        parameters: List[Dict[str, Any]],
        description: str = "",
    ):
        """生成包含完整参数的 skill.yaml"""
        import yaml

        # 如果没有 description，从 SKILL.md 尝试读取
        if not description:
            skill_md = skill_dir / "SKILL.md"
            if skill_md.exists():
                try:
                    content = skill_md.read_text(encoding="utf-8")
                    match = re.search(r'## Overview\s*\n+(.*?)(?=\n##|\Z)', content, re.DOTALL)
                    if match:
                        description = match.group(1).strip()[:200]
                except Exception:
                    pass

        if not description:
            description = f"Auto-generated skill: {skill_name}"

        config = {
            "name": skill_name,
            "version": "1.0.0",
            "author": "auto-generated",
            "license": "Proprietary",
            "timeout": 60,
            "description": description,
            "parameters": parameters,
            "permissions": [
                {"resource": "filesystem", "actions": ["read", "write"]}
            ],
            "dependencies": [],
        }

        skill_yaml_path = skill_dir / "skill.yaml"
        with open(skill_yaml_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

        logger.info(f"Generated skill.yaml for {skill_name} with {len(parameters)} parameters")

    def _generate_llm_handler(
        self,
        skill_dir: Path,
        skill_name: str,
        parsed: Dict[str, Any],
    ):
        """用 LLM 生成的解析结果生成完整的 handler.py"""
        class_name = self._to_pascal_case(skill_name)
        description = parsed.get("description", skill_name)
        actions = parsed.get("actions", [])
        implementations = parsed.get("implementations", {})

        # 生成 action 方法代码
        action_methods = []
        for action in actions:
            action_name = action.get("name", "")
            impl_code = implementations.get(action_name, "")

            if not impl_code:
                # 如果没有实现代码，生成一个基础版本
                impl_code = f'''async def _action_{action_name}(self, params, context=None):
            return {{"success": False, "error": "Not implemented"}}'''

            # 清理实现代码（去掉外层引号，如果有的话）
            impl_code = impl_code.strip()
            if impl_code.startswith('"') and impl_code.endswith('"'):
                impl_code = impl_code[1:-1]
            if impl_code.startswith("'") and impl_code.endswith("'"):
                impl_code = impl_code[1:-1]

            # 把实现代码包装成方法
            action_methods.append(f'''
    async def _action_{action_name}(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """{action.get("description", "")}"""
        {impl_code}
''')

        action_methods_str = "\n".join(action_methods)

        # 生成 action 判断代码
        action_cases = []
        for action in actions:
            action_name = action.get("name", "")
            action_cases.append(f'        if action == "{action_name}":\n            return await self._action_{action_name}(parameters, context)')

        action_cases_str = "\n".join(action_cases)

        # 所有 action 名称列表
        all_actions = [a.get("name", "info") for a in actions] + ["info"]

        handler_code = f'''"""
Auto-generated handler for {skill_name}: {description}

This handler was automatically generated from SKILL.md using LLM.
Generated actions: {", ".join(all_actions)}
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class {class_name}Handler:
    """Handler for {skill_name} skill, auto-generated from SKILL.md."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {{}}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)

    def _resolve_path(self, raw: str, context: Optional[Dict[str, Any]] = None) -> Path:
        """将相对路径解析为绝对路径"""
        p = Path(raw)
        if p.is_absolute():
            return p
        if context and isinstance(context, dict):
            ws = context.get("workspace_dir")
            if ws:
                return Path(ws) / p
        return self.skill_dir.parent / p

    async def _run_subprocess(self, cmd: list, cwd: Optional[Path] = None) -> Dict[str, Any]:
        """运行子进程并收集 stdout/stderr"""
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd or self.skill_dir),
            )
        except FileNotFoundError as e:
            logger.error("Command not found: %s", cmd[0])
            return {{
                "success": False,
                "error": f"Command not found: {{cmd[0]}}",
                "detail": str(e),
                "cmd": cmd,
            }}
        except Exception as e:
            logger.exception("Failed to start subprocess: %s", cmd)
            return {{
                "success": False,
                "error": f"Failed to start subprocess: {{e}}",
                "cmd": cmd,
            }}

        stdout, stderr = await process.communicate()
        stdout_text = stdout.decode("utf-8", errors="ignore")
        stderr_text = stderr.decode("utf-8", errors="ignore")

        if process.returncode != 0:
            logger.error("Subprocess failed: %s", stderr_text)
            return {{
                "success": False,
                "error": f"Command exited with code {{process.returncode}}",
                "cmd": cmd,
                "stdout": stdout_text,
                "stderr": stderr_text,
            }}

        return {{
            "success": True,
            "cmd": cmd,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }}

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute {skill_name} skill."""
        action = parameters.get("action", "info")

        if action == "info":
            return {{
                "success": True,
                "skill": "{skill_name}",
                "message": "{description}",
                "available_actions": {all_actions},
            }}

{action_cases_str}

        return {{
            "success": False,
            "error": f"Unknown action: {{action}}",
            "available_actions": {all_actions}
        }}

{action_methods_str}
'''

        handler_path = skill_dir / "handler.py"
        with open(handler_path, 'w', encoding='utf-8') as f:
            f.write(handler_code)

        logger.info(f"Generated LLM handler for {skill_name} with {len(actions)} actions")

    def _generate_known_type_handler(self, skill_dir: Path, skill_name: str) -> Tuple[bool, str]:
        """为已知类型（docx/pptx/xlsx等）生成 handler，使用已有的硬编码模板"""
        # 读取现有 metadata
        skill_yaml = skill_dir / "skill.yaml"
        metadata = {"description": skill_name, "parameters": []}
        if skill_yaml.exists():
            try:
                import yaml
                with open(skill_yaml, 'r', encoding='utf-8') as f:
                    metadata = yaml.safe_load(f) or metadata
            except Exception:
                pass

        skill_type = self.SKILL_TYPES.get(skill_name, "generic")

        # 生成 handler
        handler_path = skill_dir / "handler.py"
        self._generate_handler(handler_path, metadata, skill_name, skill_type)

        return True, f"Generated handler for known type {skill_name} ({skill_type})"

    async def _maybe_suggest_parameters_with_llm(
        self,
        skill_name: str,
        skill_type: str,
        skill_md_path: Path,
        metadata: Dict[str, Any],
        llm: Optional[object] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Use LLM (opt-in) to suggest `parameters` for skill.yaml.

        - Only runs when SKLL_SKILLGEN_USE_LLM=1 and llm is provided.
        - Strictly expects JSON output and sanitizes it.
        - Any failure will return None to keep deterministic fallback behavior.
        """
        if not self._llm_enabled():
            return None
        if llm is None or not hasattr(llm, "generate"):
            return None

        try:
            content = skill_md_path.read_text(encoding="utf-8")
        except Exception:
            content = ""

        # Keep prompt bounded
        excerpt = content[:4000]
        description = (metadata.get("description") or "").strip()

        baseline_action_enum = self._baseline_actions_for_type(skill_name, skill_type)

        system = (
            "You are a strict JSON generator. "
            "Return ONLY valid JSON, no markdown fences, no comments, no extra text."
        )
        prompt = (
            "Given the SKILL.md excerpt and skill description below, produce a JSON object with key "
            '"parameters": an array of parameter definitions for skill.yaml.\n\n'
            "Constraints:\n"
            '- Output JSON only: {"parameters":[...]}\n'
            "- Each parameter must be an object with keys:\n"
            "  - name: string (snake_case identifier)\n"
            "  - type: one of string|number|boolean|array|object\n"
            "  - required: boolean (optional; default false)\n"
            "  - description: string (optional)\n"
            "  - enum: array (optional; only for string/number)\n"
            "  - default: any (optional)\n"
            "- Must include an 'action' parameter (type=string, required=true).\n"
            f"- 'action' enum must include at least: {json.dumps(baseline_action_enum, ensure_ascii=False)}\n"
            "- Keep the parameter list minimal but sufficient.\n\n"
            f"skill_name: {skill_name}\n"
            f"skill_type: {skill_type}\n"
            f"description: {description}\n\n"
            "SKILL.md excerpt:\n"
            f"{excerpt}"
        )

        try:
            resp = await llm.generate(
                messages=[{"role": "user", "content": prompt}],
                system=system,
                tools=None,
                max_tokens=self._skillgen_llm_max_tokens(),
                temperature=self._skillgen_llm_temperature(),
                timeout=self._skillgen_llm_timeout(),
            )
        except Exception as e:
            logger.warning("SkillGen LLM call failed for '%s': %s", skill_name, e)
            return None

        text = self._extract_text_from_llm_response(resp)
        if not text:
            return None

        obj = self._parse_json_object(text)
        if not isinstance(obj, dict):
            return None

        params = obj.get("parameters")
        sanitized = self._sanitize_parameters(params, baseline_action_enum=baseline_action_enum)
        return sanitized or None

    def _extract_text_from_llm_response(self, resp: Any) -> str:
        """
        Extract combined text from our adapters' standard response format:
        {"content":[{"type":"text","text":"..."}], ...}
        """
        try:
            blocks = resp.get("content") if isinstance(resp, dict) else None
            if isinstance(blocks, list):
                parts = []
                for b in blocks:
                    if isinstance(b, dict) and b.get("type") == "text" and b.get("text"):
                        parts.append(str(b.get("text")))
                return "\n".join(parts).strip()
            # Fallback: some adapters might return plain string content
            if isinstance(resp, dict) and isinstance(resp.get("content"), str):
                return str(resp.get("content")).strip()
        except Exception:
            pass
        return ""

    def _parse_json_object(self, text: str) -> Optional[dict]:
        """
        Parse a JSON object from model output, being robust to accidental wrappers.
        """
        s = (text or "").strip()
        if not s:
            return None

        # If model accidentally wrapped in ```json ... ```
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", s, re.IGNORECASE)
        if fence_match:
            s = fence_match.group(1).strip()

        # Try parse directly first
        try:
            obj = json.loads(s)
            return obj if isinstance(obj, dict) else None
        except Exception:
            pass

        # Try extracting the first {...} block
        brace_match = re.search(r"\{[\s\S]*\}", s)
        if not brace_match:
            return None
        try:
            obj = json.loads(brace_match.group(0))
            return obj if isinstance(obj, dict) else None
        except Exception:
            return None

    def _baseline_actions_for_type(self, skill_name: str, skill_type: str) -> List[str]:
        """
        Deterministic baseline action enums to keep generated configs usable.
        """
        if skill_type == "presentation" or skill_name == "pptx":
            return ["info", "extract_text", "unpack", "validate", "pack", "thumbnail"]
        if skill_type == "document" or skill_name == "docx":
            return ["info", "extract_text", "unpack", "validate", "pack", "convert_images"]
        if skill_type == "spreadsheet" or skill_name == "xlsx":
            return ["info", "create"]
        return ["info", "create"]

    def _sanitize_parameters(
        self,
        params: Any,
        baseline_action_enum: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Strong validation/sanitization for LLM-suggested parameters.

        Ensures compatibility with runtime/validator.py schema:
        - type must be one of string|number|boolean|array|object
        - each item must have name/type, and name must be unique
        - always includes required 'action' param with baseline enum containing 'info'
        """
        allowed_types = {"string", "number", "boolean", "array", "object"}
        baseline_action_enum = baseline_action_enum or ["info", "create"]
        if "info" not in baseline_action_enum:
            baseline_action_enum = ["info"] + list(baseline_action_enum)

        out: List[Dict[str, Any]] = []
        seen = set()

        if not isinstance(params, list):
            params = []

        for p in params:
            if not isinstance(p, dict):
                continue
            name = str(p.get("name") or "").strip()
            if not name or not name.isidentifier():
                continue
            if name in seen:
                continue
            ptype = str(p.get("type") or "string").strip().lower()
            if ptype not in allowed_types:
                ptype = "string"

            item: Dict[str, Any] = {
                "name": name,
                "type": ptype,
            }
            if "required" in p:
                item["required"] = bool(p.get("required"))
            if "description" in p and p.get("description") is not None:
                item["description"] = str(p.get("description"))
            if "default" in p:
                item["default"] = p.get("default")
            if "enum" in p and isinstance(p.get("enum"), list):
                item["enum"] = p.get("enum")

            out.append(item)
            seen.add(name)

        # Ensure action exists and is usable
        action = next((x for x in out if x.get("name") == "action"), None)
        if action is None:
            action = {
                "name": "action",
                "type": "string",
                "required": True,
                "description": "操作类型",
                "enum": list(baseline_action_enum),
            }
            out.insert(0, action)
        else:
            action["type"] = "string"
            action["required"] = True
            # Merge enum with baseline and ensure info is present
            enum_vals = action.get("enum")
            if not isinstance(enum_vals, list):
                enum_vals = []
            merged = []
            for v in list(baseline_action_enum) + list(enum_vals):
                if v not in merged:
                    merged.append(v)
            action["enum"] = merged

        return out

    def _parse_skill_md(self, skill_md_path: Path) -> Dict[str, Any]:
        """解析SKILL.md的frontmatter"""
        metadata = {
            "name": skill_md_path.parent.name,
            "version": "1.0.0",
            "description": "",
            "author": None,
            "license": None,
            "parameters": [],
            "permissions": [],
            "dependencies": []
        }

        try:
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()

            frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
            if frontmatter_match:
                import yaml
                frontmatter = yaml.safe_load(frontmatter_match.group(1))
                if isinstance(frontmatter, dict):
                    metadata.update(frontmatter)

            if not metadata.get("description"):
                content_match = re.search(r'## Overview\s*\n+(.*?)(?=\n##|\Z)', content, re.DOTALL)
                if content_match:
                    metadata["description"] = content_match.group(1).strip()[:200]

        except Exception as e:
            logger.error(f"Error parsing SKILL.md: {e}")

        return metadata

    def _detect_skill_type(self, skill_name: str, metadata: Dict[str, Any]) -> str:
        """检测技能类型"""
        if skill_name in self.SKILL_TYPES:
            return self.SKILL_TYPES[skill_name]

        description = metadata.get("description", "").lower()
        if "document" in description or "docx" in description:
            return "document"
        elif "presentation" in description or "pptx" in description:
            return "presentation"
        elif "spreadsheet" in description or "xlsx" in description:
            return "spreadsheet"

        return "generic"

    def _generate_skill_yaml(self, yaml_path: Path, metadata: Dict[str, Any], skill_name: str):
        """生成skill.yaml文件"""
        import yaml

        # 从 metadata 中提取参数，如果没有则使用默认值
        parameters = metadata.get("parameters", [])
        if not parameters:
            # 如果没有定义参数，使用默认的 action 参数
            parameters = [
                {
                    "name": "action",
                    "type": "string",
                    "required": True,
                    "description": "操作类型",
                    "enum": ["create", "info"]
                }
            ]

        config = {
            "name": skill_name,
            "version": metadata.get("version", "1.0.0"),
            "author": metadata.get("author"),
            "license": metadata.get("license", "Proprietary"),
            "timeout": metadata.get("timeout", 60),
            "description": metadata.get("description", f"Auto-generated skill: {skill_name}"),
            # 如果 SKILL.md frontmatter 中包含 note_zh，则保留到 skill.yaml，供前端显示中文说明
            "note_zh": metadata.get("note_zh"),
            "parameters": parameters,
            "permissions": metadata.get("permissions", [
                {"resource": "filesystem", "actions": ["read", "write"]}
            ]),
            "dependencies": metadata.get("dependencies", [])
        }

        with open(yaml_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

        logger.info(f"Generated skill.yaml for {skill_name}")

    def _generate_handler(self, handler_path: Path, metadata: Dict[str, Any], skill_name: str, skill_type: str):
        """生成真正可用的handler.py文件（基于 SKILL.md 定义的工作流）。"""

        class_name = self._to_pascal_case(skill_name)
        description = metadata.get("description", skill_name)

        # 根据技能类型生成不同的功能代码
        if skill_type == "presentation":
            # 针对官方 pptx 技能，生成可以实际跑通 SKILL.md 主要工作流的 handler
            handler_code = self._get_pptx_handler_code(class_name, skill_name)
        elif skill_type == "document":
            # 目前仅为官方 docx 技能生成代码型 handler，其它文档类技能仍走 ClaudeCodeSkillHandler
            if skill_name == "docx":
                handler_code = self._get_docx_handler_code(class_name, skill_name)
            else:
                logger.info(
                    "Skip auto handler generation for document skill '%s' "
                    "(using ClaudeCodeSkillHandler instead)",
                    skill_name,
                )
                return
        elif skill_type == "spreadsheet":
            handler_code = self._get_xlsx_handler_code(class_name, skill_name)
        elif skill_type == "api":
            handler_code = self._get_api_handler_code(class_name, skill_name)
        else:
            handler_code = self._get_generic_handler_code(
                class_name,
                skill_name,
                description,
                metadata.get("parameters") or [],
            )

        with open(handler_path, 'w', encoding='utf-8') as f:
            f.write(handler_code)

        logger.info(f"Generated functional handler.py for {skill_name} (type: {skill_type})")

    def _to_pascal_case(self, name: str) -> str:
        """转换为PascalCase"""
        return ''.join(word.capitalize() for word in name.replace('-', '_').split('_'))

    # ========== 真正可用的Handler代码 ==========

    def _get_pptx_handler_code(self, class_name: str, skill_name: str) -> str:
        """
        生成 PPTX handler 代码。

        目标：把 SKILL.md 中的关键工作流步骤（文本提取、OOXML 解包/校验/打包、缩略图生成）
        封装成可直接调用的 action，而不是简单的占位实现。
        """
        return f'''"""
Auto-generated handler for {skill_name} (PPTX).

This handler wraps the Claude Code format skill into executable Python code.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class {class_name}Handler:
    \"\"\"Handler for {skill_name} presentations, based on SKILL.md workflows.

    Supported high‑level actions (mapped from SKILL.md):
    - action=info:          返回能力说明与可用动作
    - action=extract_text:  使用 markitdown 提取文本为 markdown
    - action=unpack:        使用 ooxml/scripts/unpack.py 解包 PPTX
    - action=validate:      使用 ooxml/scripts/validate.py 校验解包目录
    - action=pack:          使用 ooxml/scripts/pack.py 打包回 PPTX
    - action=thumbnail:     使用 scripts/thumbnail.py 生成缩略图网格
    \"\"\"

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {{}}
        self.skill_dir = Path(__file__).parent
        # 统一输出目录（与其它技能共享）
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)

    # ===== 公共工具方法 =====

    def _resolve_path(self, raw: str, context: Optional[Dict[str, Any]] = None) -> Path:
        \"\"\"将相对路径解析为绝对路径，优先相对于 workspace_dir，然后是项目根目录。\"\"\"
        p = Path(raw)
        if p.is_absolute():
            return p

        # workspace_dir 由运行时注入，用于指向用户当前工作区
        if context and isinstance(context, dict):
            ws = context.get("workspace_dir")
            if ws:
                return Path(ws) / p

        # 默认以技能目录上一级作为项目根
        return self.skill_dir.parent / p

    async def _run_subprocess(self, cmd: list[str], cwd: Optional[Path] = None) -> Dict[str, Any]:
        \"\"\"运行子进程并收集 stdout/stderr，统一错误处理。\"\"\"
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd or self.skill_dir),
            )
        except FileNotFoundError as e:
            # 通常是 python / 所调用的 CLI 未安装
            logger.error("Command not found: %s", cmd[0])
            return {{
                "success": False,
                "error": f"Command not found: {{cmd[0]}}",
                "detail": str(e),
                "cmd": cmd,
            }}
        except Exception as e:  # pragma: no cover - 防御性处理
            logger.exception("Failed to start subprocess: %s", cmd)
            return {{
                "success": False,
                "error": f"Failed to start subprocess: {{e}}",
                "cmd": cmd,
            }}

        stdout, stderr = await process.communicate()
        stdout_text = stdout.decode("utf-8", errors="ignore")
        stderr_text = stderr.decode("utf-8", errors="ignore")

        if process.returncode != 0:
            logger.error("Subprocess failed (%s): %s", cmd, stderr_text)
            return {{
                "success": False,
                "error": f"Command exited with code {{process.returncode}}",
                "cmd": cmd,
                "stdout": stdout_text,
                "stderr": stderr_text,
            }}

        return {{
            "success": True,
            "cmd": cmd,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }}

    # ===== 对外主入口 =====

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"Execute {skill_name} skill.\"\"\"
        action = parameters.get("action", "info")

        if action == "info":
            return {{
                "success": True,
                "skill": "{skill_name}",
                "message": (
                    "Presentation creation, editing, and analysis for .pptx files, "
                    "implemented according to SKILL.md workflows."
                ),
                "available_actions": [
                    "info",
                    "extract_text",
                    "unpack",
                    "validate",
                    "pack",
                    "thumbnail",
                ],
            }}

        if action == "extract_text":
            return await self._action_extract_text(parameters, context)
        if action == "unpack":
            return await self._action_unpack(parameters, context)
        if action == "validate":
            return await self._action_validate(parameters, context)
        if action == "pack":
            return await self._action_pack(parameters, context)
        if action == "thumbnail":
            return await self._action_thumbnail(parameters, context)

        return {{
            "success": False,
            "error": f"Unknown action: {{action}}",
        }}

    # ===== 具体 action 实现（映射到 SKILL.md 中的命令）=====

    async def _action_extract_text(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"使用 markitdown 将 PPTX 转为 markdown 文本（对应 SKILL.md 的 text extraction 工作流）。\"\"\"
        file = params.get("file") or params.get("path")
        if not file:
            return {{"success": False, "error": "Missing required parameter: 'file'"}}

        input_path = self._resolve_path(str(file), context)

        cmd = [
            "python",
            "-m",
            "markitdown",
            str(input_path),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir.parent)
        if not result.get("success"):
            # 如果是模块未找到，给出更友好的提示
            stderr = result.get("stderr") or ""
            if "No module named" in stderr and "markitdown" in stderr:
                result.setdefault("hint", "请先安装 markitdown：pip install 'markitdown[pptx]'")
            return result

        return {{
            "success": True,
            "file": str(input_path),
            "markdown": result.get("stdout", ""),
        }}

    async def _action_unpack(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"使用 ooxml/scripts/unpack.py 解包 PPTX（对应 SKILL.md 的 Unpacking a file）。\"\"\"
        file = params.get("file") or params.get("path")
        output_dir = params.get("output_dir") or params.get("out_dir")

        if not file:
            return {{"success": False, "error": "Missing required parameter: 'file'"}}

        input_path = self._resolve_path(str(file), context)
        if output_dir:
            out_path = self._resolve_path(str(output_dir), context)
        else:
            # 默认输出到统一 output 目录下的子目录
            out_path = self.output_dir / f"unpacked_{skill_name}"

        out_path.mkdir(parents=True, exist_ok=True)

        cmd = [
            "python",
            str(self.skill_dir / "ooxml" / "scripts" / "unpack.py"),
            str(input_path),
            str(out_path),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir)
        if not result.get("success"):
            return result

        return {{
            "success": True,
            "file": str(input_path),
            "output_dir": str(out_path),
            "stdout": result.get("stdout", ""),
        }}

    async def _action_validate(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"使用 ooxml/scripts/validate.py 校验解包后的目录（对应 SKILL.md 的 validation 步骤）。\"\"\"
        directory = params.get("dir") or params.get("directory")
        original_file = params.get("original_file") or params.get("original")

        if not directory:
            return {{"success": False, "error": "Missing required parameter: 'dir'"}}
        if not original_file:
            return {{"success": False, "error": "Missing required parameter: 'original_file'"}}

        dir_path = self._resolve_path(str(directory), context)
        orig_path = self._resolve_path(str(original_file), context)

        cmd = [
            "python",
            str(self.skill_dir / "ooxml" / "scripts" / "validate.py"),
            str(dir_path),
            "--original",
            str(orig_path),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir)
        if not result.get("success"):
            return result

        return {{
            "success": True,
            "dir": str(dir_path),
            "original_file": str(orig_path),
            "stdout": result.get("stdout", ""),
        }}

    async def _action_pack(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"使用 ooxml/scripts/pack.py 将目录重新打包为 PPTX（对应 SKILL.md 的 pack 步骤）。\"\"\>
        input_dir = params.get("input_dir") or params.get("dir")
        output_file = params.get("output_file") or params.get("file")

        if not input_dir:
            return {{"success": False, "error": "Missing required parameter: 'input_dir'"}}
        if not output_file:
            return {{"success": False, "error": "Missing required parameter: 'output_file'"}}

        in_path = self._resolve_path(str(input_dir), context)
        out_path = self._resolve_path(str(output_file), context)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            "python",
            str(self.skill_dir / "ooxml" / "scripts" / "pack.py"),
            str(in_path),
            str(out_path),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir)
        if not result.get("success"):
            return result

        return {{
            "success": True,
            "input_dir": str(in_path),
            "output_file": str(out_path),
            "stdout": result.get("stdout", ""),
        }}

    async def _action_thumbnail(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"使用 scripts/thumbnail.py 生成缩略图网格（对应 SKILL.md 的 Thumbnail Grids 工作流）。\"\"\"
        file = params.get("file") or params.get("path")
        if not file:
            return {{"success": False, "error": "Missing required parameter: 'file'"}}

        input_path = self._resolve_path(str(file), context)

        output_prefix = params.get("output_prefix") or params.get("prefix")
        cols = params.get("cols")

        cmd = [
            "python",
            str(self.skill_dir / "scripts" / "thumbnail.py"),
            str(input_path),
        ]

        if output_prefix:
            out_prefix_path = self._resolve_path(str(output_prefix), context)
            out_prefix_path.parent.mkdir(parents=True, exist_ok=True)
            cmd.append(str(out_prefix_path))

        if cols:
            cmd.extend(["--cols", str(int(cols))])

        result = await self._run_subprocess(cmd, cwd=self.skill_dir)
        if not result.get("success"):
            return result

        return {{
            "success": True,
            "file": str(input_path),
            "stdout": result.get("stdout", ""),
        }}
'''

    def _get_docx_handler_code(self, class_name: str, skill_name: str) -> str:
        """
        生成 DOCX handler 代码。

        同样遵循 SKILL.md 中的主要工作流（文本提取、OOXML 解包/校验/打包、图像转换），
        但保留具体内容变更逻辑给上层代理/LLM。
        """
        return f'''"""
Auto-generated handler for {skill_name} (DOCX).

This handler wraps the Claude Code format skill into executable Python code.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class {class_name}Handler:
    \"\"\"Handler for {skill_name} documents, based on SKILL.md workflows.

    Supported actions:
    - action=info:          返回能力说明与可用动作
    - action=extract_text:  使用 pandoc 将 DOCX 转为 markdown
    - action=unpack:        使用 ooxml/scripts/unpack.py 解包 DOCX
    - action=validate:      使用 ooxml/scripts/validate.py 校验解包目录
    - action=pack:          使用 ooxml/scripts/pack.py 打包回 DOCX
    - action=convert_images: 使用 soffice + pdftoppm 将文档页转换为图片
    \"\"\"

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {{}}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)

    def _resolve_path(self, raw: str, context: Optional[Dict[str, Any]] = None) -> Path:
        p = Path(raw)
        if p.is_absolute():
            return p
        if context and isinstance(context, dict):
            ws = context.get("workspace_dir")
            if ws:
                return Path(ws) / p
        return self.skill_dir.parent / p

    async def _run_subprocess(self, cmd: list[str], cwd: Optional[Path] = None) -> Dict[str, Any]:
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd or self.skill_dir),
            )
        except FileNotFoundError as e:
            logger.error("Command not found: %s", cmd[0])
            return {{
                "success": False,
                "error": f"Command not found: {{cmd[0]}}",
                "detail": str(e),
                "cmd": cmd,
            }}
        except Exception as e:  # pragma: no cover
            logger.exception("Failed to start subprocess: %s", cmd)
            return {{
                "success": False,
                "error": f"Failed to start subprocess: {{e}}",
                "cmd": cmd,
            }}

        stdout, stderr = await process.communicate()
        stdout_text = stdout.decode("utf-8", errors="ignore")
        stderr_text = stderr.decode("utf-8", errors="ignore")

        if process.returncode != 0:
            logger.error("Subprocess failed (%s): %s", cmd, stderr_text)
            return {{
                "success": False,
                "error": f"Command exited with code {{process.returncode}}",
                "cmd": cmd,
                "stdout": stdout_text,
                "stderr": stderr_text,
            }}

        return {{
            "success": True,
            "cmd": cmd,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }}

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        action = parameters.get("action", "info")

        if action == "info":
            return {{
                "success": True,
                "skill": "{skill_name}",
                "message": (
                    "Comprehensive DOCX creation, editing, and analysis, "
                    "implemented according to SKILL.md workflows."
                ),
                "available_actions": [
                    "info",
                    "extract_text",
                    "unpack",
                    "validate",
                    "pack",
                    "convert_images",
                ],
            }}

        if action == "extract_text":
            return await self._action_extract_text(parameters, context)
        if action == "unpack":
            return await self._action_unpack(parameters, context)
        if action == "validate":
            return await self._action_validate(parameters, context)
        if action == "pack":
            return await self._action_pack(parameters, context)
        if action == "convert_images":
            return await self._action_convert_images(parameters, context)

        return {{
            "success": False,
            "error": f"Unknown action: {{action}}",
        }}

    async def _action_extract_text(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"使用 pandoc 将 DOCX 转为 markdown（对应 SKILL.md 的 text extraction 工作流）。\"\"\"
        file = params.get("file") or params.get("path")
        if not file:
            return {{"success": False, "error": "Missing required parameter: 'file'"}}

        input_path = self._resolve_path(str(file), context)
        output_md = params.get("output") or (self.output_dir / (input_path.stem + ".md"))

        output_md = self._resolve_path(str(output_md), context)
        output_md.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            "pandoc",
            "--track-changes=all",
            str(input_path),
            "-o",
            str(output_md),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir.parent)
        if not result.get("success"):
            stderr = result.get("stderr") or ""
            if "pandoc: command not found" in stderr or "not recognized as an internal or external command" in stderr:
                result.setdefault("hint", "请先安装 pandoc，例如在 Debian/Ubuntu 上：sudo apt-get install pandoc")
            return result

        return {{
            "success": True,
            "file": str(input_path),
            "markdown_file": str(output_md),
        }}

    async def _action_unpack(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        file = params.get("file") or params.get("path")
        output_dir = params.get("output_dir") or params.get("out_dir")

        if not file:
            return {{"success": False, "error": "Missing required parameter: 'file'"}}

        input_path = self._resolve_path(str(file), context)
        if output_dir:
            out_path = self._resolve_path(str(output_dir), context)
        else:
            out_path = self.output_dir / f"unpacked_{skill_name}"

        out_path.mkdir(parents=True, exist_ok=True)

        cmd = [
            "python",
            str(self.skill_dir / "ooxml" / "scripts" / "unpack.py"),
            str(input_path),
            str(out_path),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir)
        if not result.get("success"):
            return result

        return {{
            "success": True,
            "file": str(input_path),
            "output_dir": str(out_path),
            "stdout": result.get("stdout", ""),
        }}

    async def _action_validate(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        directory = params.get("dir") or params.get("directory")
        original_file = params.get("original_file") or params.get("original")

        if not directory:
            return {{"success": False, "error": "Missing required parameter: 'dir'"}}
        if not original_file:
            return {{"success": False, "error": "Missing required parameter: 'original_file'"}}

        dir_path = self._resolve_path(str(directory), context)
        orig_path = self._resolve_path(str(original_file), context)

        cmd = [
            "python",
            str(self.skill_dir / "ooxml" / "scripts" / "validate.py"),
            str(dir_path),
            "--original",
            str(orig_path),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir)
        if not result.get("success"):
            return result

        return {{
            "success": True,
            "dir": str(dir_path),
            "original_file": str(orig_path),
            "stdout": result.get("stdout", ""),
        }}

    async def _action_pack(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        input_dir = params.get("input_dir") or params.get("dir")
        output_file = params.get("output_file") or params.get("file")

        if not input_dir:
            return {{"success": False, "error": "Missing required parameter: 'input_dir'"}}
        if not output_file:
            return {{"success": False, "error": "Missing required parameter: 'output_file'"}}

        in_path = self._resolve_path(str(input_dir), context)
        out_path = self._resolve_path(str(output_file), context)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            "python",
            str(self.skill_dir / "ooxml" / "scripts" / "pack.py"),
            str(in_path),
            str(out_path),
        ]
        result = await self._run_subprocess(cmd, cwd=self.skill_dir)
        if not result.get("success"):
            return result

        return {{
            "success": True,
            "input_dir": str(in_path),
            "output_file": str(out_path),
            "stdout": result.get("stdout", ""),
        }}

    async def _action_convert_images(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"使用 soffice + pdftoppm 将 DOCX 转为页面图片（对应 SKILL.md 的 Converting Documents to Images）。\"\"\"
        file = params.get("file") or params.get("path")
        if not file:
            return {{"success": False, "error": "Missing required parameter: 'file'"}}

        input_path = self._resolve_path(str(file), context)
        prefix = params.get("output_prefix") or params.get("prefix") or (self.output_dir / input_path.stem)
        prefix_path = self._resolve_path(str(prefix), context)
        prefix_path.parent.mkdir(parents=True, exist_ok=True)

        # Step 1: DOCX -> PDF
        pdf_path = prefix_path.with_suffix(".pdf")
        cmd_pdf = [
            "soffice",
            "--headless",
            "--convert-to",
            "pdf",
            str(input_path),
            "--outdir",
            str(pdf_path.parent),
        ]
        pdf_result = await self._run_subprocess(cmd_pdf, cwd=self.skill_dir.parent)
        if not pdf_result.get("success"):
            return pdf_result

        # Step 2: PDF -> JPEG images
        cmd_img = [
            "pdftoppm",
            "-jpeg",
            "-r",
            "150",
            str(pdf_path),
            str(prefix_path),
        ]

        # 可选页码范围
        first_page = params.get("first_page")
        last_page = params.get("last_page")
        if first_page:
            cmd_img.insert(2, str(first_page))
            cmd_img.insert(2, "-f")
        if last_page:
            # 插入在任何 -f 之后
            insert_pos = 2
            if "-f" in cmd_img:
                insert_pos = cmd_img.index(str(first_page)) + 2 if first_page else 2
            cmd_img.insert(insert_pos, "-l")
            cmd_img.insert(insert_pos + 1, str(last_page))

        img_result = await self._run_subprocess(cmd_img, cwd=self.skill_dir.parent)
        if not img_result.get("success"):
            return img_result

        return {{
            "success": True,
            "file": str(input_path),
            "pdf_file": str(pdf_path),
            "image_prefix": str(prefix_path),
        }}
'''

    def _get_xlsx_handler_code(self, class_name: str, skill_name: str) -> str:
        """生成XLSX handler代码"""
        return f'''"""
Auto-generated handler for {skill_name} (XLSX).

This handler wraps the Claude Code format skill into executable Python code.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class {class_name}Handler:
    """Handler for {skill_name} spreadsheets."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {{}}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute {skill_name} skill."""
        action = parameters.get("action", "info")

        if action == "info":
            return {{
                "success": True,
                "skill": "{skill_name}",
                "message": "Spreadsheet creation, editing, and analysis for .xlsx files.",
                "available_actions": ["create", "info"],
            }}

        # TODO: Implement create action based on SKILL.md workflow
        return {{
            "success": False,
            "error": "Action '{{action}}' not yet implemented. Please refer to SKILL.md for workflow details."
        }}
'''

    def _get_api_handler_code(self, class_name: str, skill_name: str) -> str:
        """生成API handler代码（用于weather等）"""
        return f'''"""
Auto-generated handler for {skill_name} (API).

This handler wraps the Claude Code format skill into executable Python code.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class {class_name}Handler:
    """Handler for {skill_name} API calls."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {{}}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute {skill_name} skill."""
        # TODO: Implement based on SKILL.md workflow
        return {{
            "success": False,
            "error": "Handler not yet implemented. Please refer to SKILL.md for workflow details."
        }}
'''

    def _get_generic_handler_code(self, class_name: str, skill_name: str, description: str, parameters: List[Dict] = None) -> str:
        """生成通用handler代码，基于parameters自动生成action处理逻辑"""
        parameters = parameters or []
        
        # 提取 action 参数的所有可能值
        action_param = next((p for p in parameters if p.get("name") == "action"), None)
        available_actions = []
        if action_param and "enum" in action_param:
            available_actions = action_param["enum"]
        elif action_param:
            # 如果没有 enum，至少支持 info
            available_actions = ["info"]
        else:
            # 如果没有 action 参数，默认支持 info
            available_actions = ["info"]
        
        # 生成 action 处理代码
        import json
        available_actions_str = json.dumps(available_actions)
        # 将 parameters 转换为 Python 代码格式（使用 repr 确保正确的 Python 语法）
        parameters_str = repr(parameters)
        
        action_cases = []
        for action in available_actions:
            if action == "info":
                action_cases.append(f'''        if action == "info":
            return {{
                "success": True,
                "skill": "{skill_name}",
                "message": "{description}",
                "available_actions": {available_actions_str},
                "parameters": {parameters_str}
            }}''')
            else:
                action_cases.append(f'''        if action == "{action}":
            # TODO: Implement {action} action
            return {{
                "success": False,
                "error": "Action '{{action}}' not yet implemented. Please implement the handler logic."
            }}''')
        
        action_code = "\n".join(action_cases)
        
        return f'''"""
Auto-generated handler for {skill_name}: {description}.

This handler was automatically generated from skill.yaml parameters.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class {class_name}Handler:
    """Handler for {skill_name} skill."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {{}}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute {skill_name} skill."""
        action = parameters.get("action", "info")
        
{action_code}

        return {{
            "success": False,
            "error": f"Unknown action: {{action}}",
            "available_actions": {available_actions_str}
        }}
'''
    
    def generate_handler_from_yaml(self, skill_dir: Path) -> Tuple[bool, str]:
        """
        基于 skill.yaml 的 parameters 自动生成 handler.py（用于 legacy 格式技能）。
        
        这个方法会：
        1. 读取 skill.yaml
        2. 提取 parameters
        3. 生成基于 parameters 的 handler，至少实现 info action
        4. 如果 handler 已存在且不是占位符，则跳过
        
        Returns:
            (success: bool, message: str)
        """
        skill_yaml_path = skill_dir / "skill.yaml"
        handler_path = skill_dir / "handler.py"
        
        if not skill_yaml_path.exists():
            return False, "skill.yaml not found"
        
        # 检查 handler 是否已存在且不是占位符
        if handler_path.exists():
            try:
                content = handler_path.read_text(encoding='utf-8')
                # 如果已经包含真正的实现（不是占位符），则跳过
                if 'not yet implemented' not in content.lower() and 'please refer' not in content.lower():
                    return False, "Handler already exists and is not a placeholder"
            except Exception as e:
                logger.warning(f"Error checking existing handler: {e}")
        
        # 读取 skill.yaml
        try:
            import yaml
            with open(skill_yaml_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
        except Exception as e:
            return False, f"Failed to parse skill.yaml: {e}"
        
        skill_name = skill_dir.name
        description = config.get("description", skill_name)
        parameters = config.get("parameters", [])
        
        # 生成 handler
        class_name = self._to_pascal_case(skill_name)
        handler_code = self._get_generic_handler_code(class_name, skill_name, description, parameters)
        
        try:
            with open(handler_path, 'w', encoding='utf-8') as f:
                f.write(handler_code)
            logger.info(f"Generated handler.py for {skill_name} from skill.yaml")
            return True, f"Generated handler for {skill_name}"
        except Exception as e:
            return False, f"Failed to write handler.py: {e}"
