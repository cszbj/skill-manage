"""
Auto-generated handler for test: Run tests for the React codebase with various channels and configurations.

This handler was automatically generated from SKILL.md using LLM.
Generated actions: run_tests, info
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class TestHandler:
    """Handler for test skill, auto-generated from SKILL.md."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}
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
            return {
                "success": False,
                "error": f"Command not found: {cmd[0]}",
                "detail": str(e),
                "cmd": cmd,
            }
        except Exception as e:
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
            logger.error("Subprocess failed: %s", stderr_text)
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
        """Execute test skill."""
        action = parameters.get("action", "info")

        if action == "info":
            return {
                "success": True,
                "skill": "test",
                "message": "Run tests for the React codebase with various channels and configurations.",
                "available_actions": ['run_tests', 'info'],
            }

        if action == "run_tests":
            return await self._action_run_tests(parameters, context)

        return {
            "success": False,
            "error": f"Unknown action: {action}",
            "available_actions": ['run_tests', 'info']
        }


    async def _action_run_tests(
        self,
        params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute tests for React with specified channel, flags, and test pattern"""
        import subprocess
        import shlex
        
        # Get the arguments
        args = params.get('arguments', '').strip()
        if not args:
            return {'success': False, 'error': 'No test pattern provided. Please specify a test pattern.'}
        
        # Parse channel and flags
        parts = shlex.split(args)
        channel = 'source'  # default
        flags = []
        test_pattern = ''
        
        # Parse the arguments
        for i, part in enumerate(parts):
            if part in ['experimental', 'stable', 'classic', 'www']:
                channel = part
            elif part == 'variant' and i+1 < len(parts) and parts[i+1] == 'false':
                flags.extend(['--variant=false'])
                i += 1  # skip next part as we've consumed it
            elif part == 'watch':
                flags.append('--watch')
            else:
                # This is likely the test pattern
                test_pattern = ' '.join(parts[i:])
                break
        
        # Build the command based on channel
        base_cmd = ['yarn', 'test', '--silent', '--no-watchman']
        
        if channel == 'experimental':
            base_cmd.insert(2, '-r=experimental')
        elif channel == 'stable':
            base_cmd[1] = 'test-stable'
        elif channel == 'classic':
            base_cmd[1] = 'test-classic'
        elif channel == 'www':
            base_cmd[1] = 'test-www'
            if '--variant=false' not in flags:
                flags.append('--variant=true')
        
        # Add flags and test pattern
        full_cmd = base_cmd + flags + [test_pattern] if test_pattern else base_cmd + flags
        
        try:
            # Execute the command
            result = subprocess.run(
                full_cmd,
                check=True,
                capture_output=True,
                text=True,
                cwd=context.get('working_directory', '.')
            )
            
            return {
                'success': True,
                'output': result.stdout,
                'command': ' '.join(full_cmd),
                'channel': channel,
                'flags': flags,
                'test_pattern': test_pattern
            }
        except subprocess.CalledProcessError as e:
            return {
                'success': False,
                'error': f'Tests failed with exit code {e.returncode}',
                'output': e.stdout,
                'stderr': e.stderr,
                'command': ' '.join(full_cmd),
                'channel': channel,
                'flags': flags,
                'test_pattern': test_pattern
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to run tests: {str(e)}',
                'command': ' '.join(full_cmd),
                'channel': channel,
                'flags': flags,
                'test_pattern': test_pattern
            }

