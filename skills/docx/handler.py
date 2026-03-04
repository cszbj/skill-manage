"""
Auto-generated handler for docx (DOCX).

This handler wraps the Claude Code format skill into executable Python code.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class DocxHandler:
    """Handler for docx documents, based on SKILL.md workflows.

    Supported actions:
    - action=info:          返回能力说明与可用动作
    - action=extract_text:  使用 pandoc 将 DOCX 转为 markdown
    - action=unpack:        使用 ooxml/scripts/unpack.py 解包 DOCX
    - action=validate:      使用 ooxml/scripts/validate.py 校验解包目录
    - action=pack:          使用 ooxml/scripts/pack.py 打包回 DOCX
    - action=convert_images: 使用 soffice + pdftoppm 将文档页转换为图片
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}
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
            return {
                "success": False,
                "error": f"Command not found: {cmd[0]}",
                "detail": str(e),
                "cmd": cmd,
            }
        except Exception as e:  # pragma: no cover
            logger.exception("Failed to start subprocess: %s", cmd)
            return {
                "success": False,
                "error": f"Failed to start subprocess: {e}",
                "cmd": cmd,
            }

        stdout, stderr = await process.communicate()
        stdout_text = stdout.decode("utf-8", errors="ignore")
        stderr_text = stderr.decode("utf-8", errors="ignore")

        if process.returncode != 0:
            logger.error("Subprocess failed (%s): %s", cmd, stderr_text)
            return {
                "success": False,
                "error": f"Command exited with code {process.returncode}",
                "cmd": cmd,
                "stdout": stdout_text,
                "stderr": stderr_text,
            }

        return {
            "success": True,
            "cmd": cmd,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        action = parameters.get("action", "info")

        if action == "info":
            return {
                "success": True,
                "skill": "docx",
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
            }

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

        return {
            "success": False,
            "error": f"Unknown action: {action}",
        }

    async def _action_extract_text(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """使用 pandoc 将 DOCX 转为 markdown（对应 SKILL.md 的 text extraction 工作流）。"""
        file = params.get("file") or params.get("path")
        if not file:
            return {"success": False, "error": "Missing required parameter: 'file'"}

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

        return {
            "success": True,
            "file": str(input_path),
            "markdown_file": str(output_md),
        }

    async def _action_unpack(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        file = params.get("file") or params.get("path")
        output_dir = params.get("output_dir") or params.get("out_dir")

        if not file:
            return {"success": False, "error": "Missing required parameter: 'file'"}

        input_path = self._resolve_path(str(file), context)
        if output_dir:
            out_path = self._resolve_path(str(output_dir), context)
        else:
            out_path = self.output_dir / f"unpacked_docx"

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

        return {
            "success": True,
            "file": str(input_path),
            "output_dir": str(out_path),
            "stdout": result.get("stdout", ""),
        }

    async def _action_validate(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        directory = params.get("dir") or params.get("directory")
        original_file = params.get("original_file") or params.get("original")

        if not directory:
            return {"success": False, "error": "Missing required parameter: 'dir'"}
        if not original_file:
            return {"success": False, "error": "Missing required parameter: 'original_file'"}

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

        return {
            "success": True,
            "dir": str(dir_path),
            "original_file": str(orig_path),
            "stdout": result.get("stdout", ""),
        }

    async def _action_pack(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        input_dir = params.get("input_dir") or params.get("dir")
        output_file = params.get("output_file") or params.get("file")

        if not input_dir:
            return {"success": False, "error": "Missing required parameter: 'input_dir'"}
        if not output_file:
            return {"success": False, "error": "Missing required parameter: 'output_file'"}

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

        return {
            "success": True,
            "input_dir": str(in_path),
            "output_file": str(out_path),
            "stdout": result.get("stdout", ""),
        }

    async def _action_convert_images(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """使用 soffice + pdftoppm 将 DOCX 转为页面图片（对应 SKILL.md 的 Converting Documents to Images）。"""
        file = params.get("file") or params.get("path")
        if not file:
            return {"success": False, "error": "Missing required parameter: 'file'"}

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

        return {
            "success": True,
            "file": str(input_path),
            "pdf_file": str(pdf_path),
            "image_prefix": str(prefix_path),
        }
