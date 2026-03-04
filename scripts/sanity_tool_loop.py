"""
Sanity check for Claude-Code-like tool loop and Claude Code skill naming.

This script does NOT call any external LLM APIs. It uses a dummy LLM that:
- first requests two different tools (two different skills) in one turn
- then produces a final answer after tool results are appended
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from runtime import SkillRegistry, SkillExecutor  # noqa: E402
from agent import ToolRouter, AgentOrchestrator, OrchestratorConfig  # noqa: E402


class DummyLLM:
    """
    Minimal adapter implementing the orchestrator's expected interface.

    It emulates a Claude Code style flow: propose tool calls, then finalize after results.
    """

    def __init__(self):
        self._step = 0

    async def generate(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        self._step += 1

        # Step 1: ask to call two different skills (two different tools) independently.
        if self._step == 1:
            return {
                "content": [{"type": "text", "text": "我将分别调用两个不同的 skill 获取信息。"}],
                "tool_calls": [
                    {"id": "call_weather", "name": "weather", "arguments": {"location": "Shanghai", "when": "now", "units": "metric", "language": "zh"}},
                    {"id": "call_docx", "name": "docx", "arguments": {"task": "read"}},
                ],
                "model": "dummy",
                "id": "dummy-1",
                "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
                "finish_reason": "tool_calls",
            }

        # Step 2: finalize after tool results are present
        tool_msgs = [m for m in messages if m.get("role") == "tool"]
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"已收到 {len(tool_msgs)} 条工具结果。示例结果：\n"
                    + "\n".join([json.dumps({"tool_call_id": m.get("tool_call_id"), "content": (m.get("content") or '')[:120]}, ensure_ascii=False) for m in tool_msgs])
                }
            ],
            "tool_calls": [],
            "model": "dummy",
            "id": "dummy-2",
            "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
            "finish_reason": "stop",
        }


async def main() -> None:
    skills_dir = REPO_ROOT / "skills"

    registry = SkillRegistry(skills_dir)
    await registry.initialize()

    executor = SkillExecutor(registry, default_timeout=30, enable_audit_log=False)
    router = ToolRouter(executor)

    # Load all skills and register tools
    for skill in registry.list_skills():
        ok = await registry.load_skill(skill.name)
        if ok:
            router.register_tools_from_skill(skill.name)

    tool_names = [t["name"] for t in router.get_all_tools()]
    print("Registered tools:", tool_names)

    # Weather is still a simple Claude Code style skill, exposed as a single tool
    assert "weather" in tool_names, "Expected Claude Code skill tool to be named 'weather'"

    # DOCX may be:
    #   - a pure Claude Code skill -> single tool named 'docx'
    #   - or a native skill with methods -> namespaced tool(s) like 'docx.create_simple_docx_with_comment'
    has_docx_claude = "docx" in tool_names
    has_docx_native = any(name.startswith("docx.") for name in tool_names)
    assert has_docx_claude or has_docx_native, (
        "Expected a docx-related tool to be registered: either 'docx' (Claude Code style) "
        "or a namespaced native tool like 'docx.create_simple_docx_with_comment'"
    )

    llm = DummyLLM()
    orchestrator = AgentOrchestrator(llm, router, OrchestratorConfig(max_iterations=5))

    result = await orchestrator.run(prompt="请获取上海天气，并参考 docx skill 给出处理文档的建议。")
    print("\nOrchestrator result success:", result.get("success"))
    print("Tool calls made:", result.get("tool_calls_count"))
    assert result.get("tool_calls_count") == 2, "Expected two independent tool calls"


if __name__ == "__main__":
    asyncio.run(main())

