"""Built-in bash/shell tool for LLM to execute shell commands."""

import asyncio
import subprocess
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class BashTool:
    """
    Built-in bash tool for executing shell commands.

    This allows the LLM to execute shell commands (curl, python, etc.)
    when following instructions from Claude Code format skills.
    """

    def __init__(self, timeout: int = 30, allowed_commands: Optional[list] = None):
        """
        Initialize the bash tool.

        Args:
            timeout: Default timeout for commands (seconds)
            allowed_commands: Optional list of allowed commands. None means all commands allowed.
        """
        self.timeout = timeout
        self.allowed_commands = allowed_commands

    async def execute(self, command: str, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        Execute a shell command.

        Args:
            command: The shell command to execute
            timeout: Optional timeout override (seconds)

        Returns:
            Dict with success, stdout, stderr, return_code
        """
        # Check if command is allowed
        if self.allowed_commands:
            first_word = command.strip().split()[0] if command.strip() else ""
            if first_word not in self.allowed_commands:
                return {
                    "success": False,
                    "error": f"Command '{first_word}' is not allowed",
                    "stdout": "",
                    "stderr": "",
                    "return_code": -1
                }

        cmd_timeout = timeout or self.timeout

        try:
            # Execute command asynchronously
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                shell=True
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=cmd_timeout
                )

                stdout_text = stdout.decode('utf-8', errors='replace')
                stderr_text = stderr.decode('utf-8', errors='replace')

                return {
                    "success": process.returncode == 0,
                    "stdout": stdout_text,
                    "stderr": stderr_text,
                    "return_code": process.returncode
                }

            except asyncio.TimeoutError:
                # Kill the process on timeout
                try:
                    process.kill()
                    await process.wait()
                except Exception:
                    pass

                return {
                    "success": False,
                    "error": f"Command timed out after {cmd_timeout}s",
                    "stdout": "",
                    "stderr": f"Command timed out after {cmd_timeout}s",
                    "return_code": -1
                }

        except Exception as e:
            logger.error(f"Error executing command: {e}")
            return {
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": str(e),
                "return_code": -1
            }

    def get_tool_definition(self) -> Dict[str, Any]:
        """Get the tool definition for LLM."""
        return {
            "name": "bash",
            "description": "Execute shell commands. Use this when you need to run commands like curl, python, grep, etc. Be careful with destructive commands.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute"
                    },
                    "timeout": {
                        "type": "number",
                        "description": "Optional timeout in seconds (default: 30)"
                    }
                },
                "required": ["command"]
            }
        }


# Singleton instance for the system
_bash_tool_instance: Optional[BashTool] = None


def get_bash_tool() -> BashTool:
    """Get the singleton bash tool instance."""
    global _bash_tool_instance
    if _bash_tool_instance is None:
        _bash_tool_instance = BashTool()
    return _bash_tool_instance
