"""Tool router for mapping LLM tool calls to skill executions."""

import json
from typing import Any, Dict, List, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class ToolRouter:
    """
    Routes LLM tool calls to skill executions.

    Maintains a registry of available tools from loaded skills
    and routes tool calls from the LLM to the appropriate skill handler.
    Also supports built-in tools like bash.
    """

    def __init__(self, executor):
        """
        Initialize the tool router.

        Args:
            executor: The SkillExecutor instance to use for tool execution
        """
        self.executor = executor
        self._tools: Dict[str, Dict[str, Any]] = {}
        self._skill_tools: Dict[str, List[str]] = {}
        # Built-in tools (bash, etc.) that don't come from skills
        self._builtin_tools: Dict[str, Dict[str, Any]] = {}
        # Built-in tool handlers: tool_name -> async function
        self._builtin_handlers: Dict[str, Callable] = {}

    def register_builtin_tool(self, name: str, description: str, handler: Callable, parameters: Dict[str, Any] = None) -> None:
        """
        Register a built-in tool that's not from a skill.

        Args:
            name: Tool name
            description: Tool description for the LLM
            handler: Async function that executes the tool
            parameters: JSON Schema parameters dict (default: no params)
        """
        if parameters is None:
            parameters = {
                "type": "object",
                "properties": {},
                "required": []
            }

        self._builtin_tools[name] = {
            "name": name,
            "description": description,
            "parameters": parameters
        }
        self._builtin_handlers[name] = handler
        logger.info(f"Registered built-in tool '{name}'")

    def register_tools_from_skill(self, skill_name: str) -> int:
        """
        Register tools from a skill.

        Supports two skill formats:
        1. Native format: get_tools() returns dict of tool methods
        2. Claude Code format: execute() method handles all operations

        Args:
            skill_name: Name of the skill

        Returns:
            Number of tools registered
        """
        registry = self.executor.registry
        skill_metadata = registry.get_skill(skill_name)

        if not skill_metadata:
            logger.warning(f"Cannot register tools from unknown skill: {skill_name}")
            return 0

        # Try to get handler
        handler = registry.get_handler(skill_name)
        
        if not handler:
            logger.warning(f"Cannot register tools from unloaded skill: {skill_name}")
            # Still try to register tools from metadata only (for skills without handlers)
            if skill_metadata.parameters or skill_metadata.tools:
                logger.info(f"Registering tools from metadata only for '{skill_name}'")
            else:
                return 0

        # Claude Code format: in Claude Code, each skill is typically a single tool named as the skill itself.
        is_claude_code = getattr(skill_metadata, "format", "legacy") == "claude-code"
        if is_claude_code:
            has_execute = hasattr(handler, "execute") and callable(getattr(handler, "execute"))
            if not has_execute:
                logger.warning(f"Claude Code skill '{skill_name}' has no execute() handler")
                return 0

            tool_key = skill_name  # no namespacing for Claude Code skills

            # Build parameters from skill metadata
            parameters = {"type": "object", "properties": {}, "required": []}
            if skill_metadata.parameters:
                for param in skill_metadata.parameters:
                    param_name = param["name"]
                    param_type = param.get("type", "string")

                    # Build JSON Schema for parameter
                    param_schema: Dict[str, Any] = {"type": param_type}

                    if "description" in param:
                        param_schema["description"] = param["description"]

                    if "enum" in param:
                        param_schema["enum"] = param["enum"]

                    if param.get("default") is not None:
                        param_schema["default"] = param["default"]

                    parameters["properties"][param_name] = param_schema

                    if param.get("required", False):
                        parameters["required"].append(param_name)

            tool_def = {
                "name": skill_name,
                "description": (skill_metadata.description or "").strip() or f"Load the SKILL.md instructions for '{skill_name}'",
                "parameters": parameters,
            }

            handler._is_claude_code_format = True
            self._tools[tool_key] = {
                "skill": skill_name,
                "name": skill_name,
                "handler": handler,
                "definition": tool_def,
            }
            self._skill_tools.setdefault(skill_name, []).append(tool_key)

            logger.info(f"Registered 1 tool from Claude Code skill '{skill_name}' as '{tool_key}'")
            return 1

        # Legacy/native format
        has_get_tools = hasattr(handler, "get_tools") and callable(getattr(handler, "get_tools"))
        has_execute = hasattr(handler, "execute") and callable(getattr(handler, "execute"))

        # Get tools from skill metadata (YAML)
        tools_from_yaml = skill_metadata.tools or []

        # Case 1: Native format with get_tools()
        if has_get_tools:
            try:
                tools_dict = handler.get_tools()
                if isinstance(tools_dict, dict):
                    tools_from_handler = list(tools_dict.keys())
                else:
                    # If returns list, try to extract names
                    tools_from_handler = []
                    logger.warning(f"{skill_name}.get_tools() returned non-dict type")
            except Exception as e:
                logger.error(f"Error calling get_tools() on {skill_name}: {e}")
                tools_from_handler = []
        else:
            tools_from_handler = []

        # Case 2: Claude Code format - no explicit tools defined, but has execute()
        # Auto-generate a generic tool from skill description
        if not tools_from_yaml and not tools_from_handler and has_execute:
            logger.info(f"{skill_name} appears to be Claude Code format, auto-creating tool")
            # Tool names should be stable identifiers (avoid spaces to keep providers happy).
            generic_tool_name = skill_name
            # Build parameters from skill metadata if available
            parameters = []
            if skill_metadata.parameters:
                parameters = skill_metadata.parameters
            generic_tool_def = {
                "name": generic_tool_name,
                "description": skill_metadata.description or f"Execute {skill_name} skill",
                "parameters": parameters
            }
            tools_from_yaml = [generic_tool_def]
            # Note: keep legacy namespacing for this fallback registration

        # Combine both sources
        all_tool_names = list({t["name"] for t in tools_from_yaml} | set(tools_from_handler))
        
        # Case 3: If still no tools found but skill has parameters, create a default tool
        if not all_tool_names and skill_metadata.parameters:
            logger.info(f"{skill_name} has parameters but no tools defined, creating default tool")
            default_tool_name = skill_name
            default_tool_def = {
                "name": default_tool_name,
                "description": skill_metadata.description or f"Execute {skill_name} skill",
                "parameters": skill_metadata.parameters
            }
            tools_from_yaml = [default_tool_def]
            all_tool_names = [default_tool_name]

        # Register each tool
        count = 0
        for tool_name in all_tool_names:
            tool_key = f"{skill_name}.{tool_name}"
            self._tools[tool_key] = {
                "skill": skill_name,
                "name": tool_name,
                "handler": handler,
                "definition": next((t for t in tools_from_yaml if t["name"] == tool_name), None)
            }

            if skill_name not in self._skill_tools:
                self._skill_tools[skill_name] = []
            self._skill_tools[skill_name].append(tool_key)
            count += 1

        logger.info(f"Registered {count} tools from skill '{skill_name}'")
        return count

    def unregister_tools_from_skill(self, skill_name: str) -> int:
        """
        Unregister tools from a skill.

        Args:
            skill_name: Name of the skill

        Returns:
            Number of tools unregistered
        """
        tool_keys = self._skill_tools.get(skill_name, [])

        for tool_key in tool_keys:
            self._tools.pop(tool_key, None)

        count = len(tool_keys)
        self._skill_tools.pop(skill_name, None)

        logger.info(f"Unregistered {count} tools from skill '{skill_name}'")
        return count

    def get_all_tools(self) -> List[Dict[str, Any]]:
        """
        Get all registered tools in LLM-compatible format.

        Returns:
            List of tool definitions (includes both skill tools and built-in tools)
        """
        tools = []

        # Add built-in tools first (no namespacing)
        for name, tool_def in self._builtin_tools.items():
            tools.append({
                "name": name,
                "description": tool_def["description"],
                "parameters": tool_def["parameters"]
            })

        # Add skill tools
        for tool_key, tool_info in self._tools.items():
            skill_name = tool_info["skill"]
            tool_name = tool_info["name"]

            # Get tool definition from skill metadata
            skill_metadata = self.executor.registry.get_skill(skill_name)
            tool_def = tool_info.get("definition")

            if tool_def is None and skill_metadata and skill_metadata.tools:
                for t in skill_metadata.tools:
                    if t["name"] == tool_name:
                        tool_def = t
                        break

            # Build tool definition for LLM
            parameters: Dict[str, Any] = {}
            required: List[str] = []

            if tool_def and "parameters" in tool_def:
                raw_params = tool_def.get("parameters")
                # Support both JSON Schema dict and legacy list-of-params definitions
                if isinstance(raw_params, dict):
                    parameters = raw_params.get("properties", {}) or {}
                    required = raw_params.get("required", []) or []
                elif isinstance(raw_params, list):
                    for param in raw_params:
                        param_name = param["name"]
                        param_type = param.get("type", "string")

                        # Build JSON Schema for parameter
                        param_schema: Dict[str, Any] = {"type": param_type}

                        if "description" in param:
                            param_schema["description"] = param["description"]

                        if "enum" in param:
                            param_schema["enum"] = param["enum"]

                        if param.get("default") is not None:
                            param_schema["default"] = param["default"]

                        parameters[param_name] = param_schema

                        if param.get("required", False):
                            required.append(param_name)

            tools.append({
                "name": tool_key,
                "description": tool_def.get("description", f"Tool from {skill_name}") if tool_def else f"Tool from {skill_name}",
                "parameters": {
                    "type": "object",
                    "properties": parameters,
                    "required": required
                }
            })

        return tools

    async def execute_tool_call(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Execute a tool call.

        Args:
            tool_name: Full tool key (skill.tool_name), just tool_name, or built-in tool name
            arguments: Tool arguments
            context: Optional execution context

        Returns:
            Tool execution result
        """
        # Check for built-in tools first (highest priority)
        if tool_name in self._builtin_handlers:
            try:
                handler = self._builtin_handlers[tool_name]
                result = await handler(**(arguments or {}))
                return result
            except Exception as e:
                logger.error(f"Error executing built-in tool {tool_name}: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "tool": tool_name
                }

        # Try to find by full key first
        tool_info = self._tools.get(tool_name)

        # If not found, search by tool_name only
        if not tool_info:
            for key, info in self._tools.items():
                if info["name"] == tool_name:
                    tool_info = info
                    break

        if not tool_info:
            return {
                "error": f"Tool '{tool_name}' not found",
                "success": False
            }

        skill_name = tool_info["skill"]
        actual_tool_name = tool_info["name"]
        handler = tool_info["handler"]

        # Check if this is a Claude Code format skill
        if getattr(handler, '_is_claude_code_format', False):
            # Claude Code format: return SKILL.md as plain text so the model can read it directly.
            try:
                skill_md = getattr(handler, "_skill_md_content", None)
                if isinstance(skill_md, str) and skill_md.strip():
                    return {
                        "success": True,
                        "skill_md_content": skill_md,
                        "tool": tool_name
                    }

                import asyncio
                if asyncio.iscoroutinefunction(handler.execute):
                    result = await handler.execute({"tool": actual_tool_name, **(arguments or {})}, context)
                else:
                    result = handler.execute({"tool": actual_tool_name, **(arguments or {})}, context)

                # If the handler returned markdown content, bubble it up.
                if isinstance(result, dict) and isinstance(result.get("skill_md_content"), str):
                    return {"success": True, "skill_md_content": result["skill_md_content"], "tool": tool_name}

                return {"success": True, "result": result, "tool": tool_name}
            except Exception as e:
                logger.error(f"Error executing Claude Code format tool {tool_name}: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "tool": tool_name
                }

        # Native format: check if handler has a direct method for this tool
        if hasattr(handler, actual_tool_name):
            try:
                method = getattr(handler, actual_tool_name)
                import asyncio
                if asyncio.iscoroutinefunction(method):
                    result = await method(**arguments)
                else:
                    result = method(**arguments)

                return {
                    "success": True,
                    "result": result,
                    "tool": tool_name
                }
            except Exception as e:
                logger.error(f"Error executing tool {tool_name}: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "tool": tool_name
                }
        else:
            # Fall back to executing the skill itself with the tool name as parameter
            try:
                result = await self.executor.execute(
                    skill_name,
                    {"tool": actual_tool_name, **arguments},
                    context
                )
                return result
            except Exception as e:
                logger.error(f"Error executing tool {tool_name}: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "tool": tool_name
                }

    def find_tool(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Find a tool by name.

        Args:
            tool_name: Tool name or skill.tool_name

        Returns:
            Tool info dict or None
        """
        return self._tools.get(tool_name)

    def list_tools_for_skill(self, skill_name: str) -> List[str]:
        """List all tools for a specific skill."""
        return self._skill_tools.get(skill_name, [])
