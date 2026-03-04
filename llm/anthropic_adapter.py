"""Anthropic Claude LLM adapter."""

import os
import asyncio
import json
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
import logging

try:
    from anthropic import Anthropic, AsyncAnthropic  # type: ignore
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

logger = logging.getLogger(__name__)


class AnthropicAdapter:
    """
    Adapter for Anthropic's Claude API.

    Supports:
    - Message generation
    - Tool/function calling
    - Streaming responses
    - Multi-turn conversations
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-3-5-sonnet-20241022",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        default_timeout: int = 120
    ):
        """
        Initialize the Anthropic adapter.

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model: Model identifier to use
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature (0-1)
            default_timeout: Default request timeout in seconds
        """
        if not ANTHROPIC_AVAILABLE:
            raise ImportError("anthropic package is not installed. Install with: pip install anthropic")

        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("Anthropic API key not provided and ANTHROPIC_API_KEY not set")

        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.default_timeout = default_timeout

        self.client = AsyncAnthropic(api_key=self.api_key)
        self._sync_client = Anthropic(api_key=self.api_key)

    async def generate(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Generate a response using Claude.

        Args:
            messages: List of message dicts with 'role' and 'content'
            tools: Optional list of tool definitions for function calling
            system: Optional system prompt
            max_tokens: Override max_tokens
            temperature: Override temperature
            timeout: Request timeout in seconds

        Returns:
            Response dict with content, tool_calls, usage, etc.
        """
        anthropic_messages = self._convert_messages(messages)

        kwargs = {
            "model": self.model,
            "messages": anthropic_messages,
            "max_tokens": max_tokens or self.max_tokens,
            "temperature": temperature if temperature is not None else self.temperature,
        }

        if system:
            kwargs["system"] = system

        if tools:
            kwargs["tools"] = self._format_tools(tools)

        try:
            response = await asyncio.wait_for(
                self.client.messages.create(**kwargs),
                timeout=timeout or self.default_timeout
            )

            return self._parse_response(response)

        except asyncio.TimeoutError:
            raise TimeoutError(f"Anthropic API request timed out after {timeout or self.default_timeout}s")
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise

    async def generate_stream(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ):
        """
        Generate a streaming response.

        Yields chunks of the response as they arrive.

        Args:
            messages: List of message dicts
            tools: Optional tool definitions
            system: Optional system prompt
            max_tokens: Override max_tokens
            temperature: Override temperature

        Yields:
            Response chunks
        """
        kwargs = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens or self.max_tokens,
            "temperature": temperature if temperature is not None else self.temperature,
        }

        if system:
            kwargs["system"] = system

        if tools:
            kwargs["tools"] = self._format_tools(tools)

        async with self.client.messages.stream(**kwargs) as stream:
            async for text in stream.text_stream:
                yield {"type": "content", "content": text}

            # Get final message for tool calls and usage
            response = await stream.get_final_message()
            yield {
                "type": "final",
                "tool_calls": self._extract_tool_calls(response),
                "usage": self._extract_usage(response)
            }

    def _format_tools(self, tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format tools for Anthropic's API."""
        formatted = []

        for tool in tools:
            # Our internal tool format uses OpenAI-like JSON Schema under tool["parameters"]
            # (already a full schema: {"type":"object","properties":...,"required":[...]}).
            input_schema = tool.get("parameters") or {"type": "object", "properties": {}, "required": []}
            # Be defensive if someone passed properties directly.
            if isinstance(input_schema, dict) and "type" not in input_schema and "properties" in input_schema:
                input_schema = {"type": "object", **input_schema}

            tool_def = {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "input_schema": input_schema
            }
            formatted.append(tool_def)

        return formatted

    def format_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Format tool calls for assistant messages stored in the orchestrator conversation history.

        The orchestrator uses a standard/internal format:
        {"id": "...", "name": "...", "arguments": dict|str}

        AnthropicAdapter._convert_messages understands this standard format and will convert it
        into Anthropic's "tool_use" content blocks. So here we keep it unchanged.
        """
        return tool_calls

    def _convert_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Convert our internal OpenAI-style message list into Anthropic Messages API format.

        Internal conventions used by the orchestrator:
        - user/assistant messages: {"role": "...", "content": "..."}
        - assistant tool calls: assistant message may include "tool_calls": [{"id","name","arguments"}]
        - tool results: {"role":"tool","tool_call_id": "...", "name": "...", "content": "..."}

        Anthropic requires:
        - roles: "user" | "assistant"
        - tool calls embedded as assistant content blocks of type "tool_use"
        - tool results embedded as user content blocks of type "tool_result"
        """
        converted: List[Dict[str, Any]] = []

        def _as_text_blocks(content: Any) -> List[Dict[str, Any]]:
            if content is None:
                return []
            if isinstance(content, list):
                # Assume already a list of blocks; keep as-is.
                return content
            return [{"type": "text", "text": str(content)}]

        def _parse_tool_args(args: Any) -> Dict[str, Any]:
            if args is None:
                return {}
            if isinstance(args, dict):
                return args
            if isinstance(args, str):
                try:
                    loaded = json.loads(args)
                    return loaded if isinstance(loaded, dict) else {}
                except Exception:
                    return {}
            return {}

        pending_tool_results: List[Dict[str, Any]] = []

        def _flush_tool_results() -> None:
            nonlocal pending_tool_results
            if not pending_tool_results:
                return
            converted.append({"role": "user", "content": pending_tool_results})
            pending_tool_results = []

        for msg in messages:
            role = msg.get("role")

            # Tool results are represented as role=tool internally; Anthropic wants them as
            # user messages containing tool_result blocks.
            if role == "tool":
                tool_use_id = msg.get("tool_call_id") or msg.get("tool_use_id") or msg.get("id")
                pending_tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": str(msg.get("content", "")),
                    }
                )
                continue

            # If we reach a normal user/assistant message, flush any accumulated tool results first.
            _flush_tool_results()

            if role not in ("user", "assistant"):
                # Ignore unsupported roles (e.g., system); system is passed separately.
                continue

            content_blocks: List[Dict[str, Any]] = []
            content_blocks.extend(_as_text_blocks(msg.get("content")))

            # Re-embed tool calls into assistant content blocks for Anthropic.
            if role == "assistant":
                tool_calls = msg.get("tool_calls") or []
                for tc in tool_calls:
                    tc_id = tc.get("id")
                    tc_name = tc.get("name")
                    tc_args = _parse_tool_args(tc.get("arguments"))
                    if tc_id and tc_name:
                        content_blocks.append(
                            {
                                "type": "tool_use",
                                "id": tc_id,
                                "name": tc_name,
                                "input": tc_args,
                            }
                        )

            # Anthropic requires content to be a list of blocks (or a string). Use blocks for consistency.
            converted.append({"role": role, "content": content_blocks})

        # Flush trailing tool results if any
        _flush_tool_results()

        return converted

    def _parse_response(self, response: Any) -> Dict[str, Any]:
        """Parse Anthropic response into standard format."""
        content_blocks = []
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                content_blocks.append({
                    "type": "text",
                    "text": block.text
                })
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input
                })

        return {
            "content": content_blocks,
            "tool_calls": tool_calls,
            "model": response.model,
            "id": response.id,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens + response.usage.output_tokens
            },
            "stop_reason": response.stop_reason
        }

    def _extract_tool_calls(self, response: Any) -> List[Dict[str, Any]]:
        """Extract tool calls from response."""
        tool_calls = []

        for block in response.content:
            if block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input
                })

        return tool_calls

    def _extract_usage(self, response: Any) -> Dict[str, int]:
        """Extract usage information."""
        return {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "total_tokens": response.usage.input_tokens + response.usage.output_tokens
        }

    def supports_streaming(self) -> bool:
        """Check if streaming is supported."""
        return True

    def supports_tools(self) -> bool:
        """Check if tool calling is supported."""
        return True

    @classmethod
    def available(cls) -> bool:
        """Check if Anthropic adapter is available."""
        return ANTHROPIC_AVAILABLE
