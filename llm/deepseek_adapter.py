"""DeepSeek LLM adapter (OpenAI-compatible API)."""

import os
import asyncio
from typing import Any, Dict, List, Optional
import logging

try:
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logger = logging.getLogger(__name__)


class DeepSeekAdapter:
    """
    Adapter for DeepSeek's API (OpenAI-compatible).

    Supports:
    - Message generation
    - Tool/function calling
    - Streaming responses
    - Multi-turn conversations
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "deepseek-chat",
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        default_timeout: int = 120,
        base_url: str = "https://api.deepseek.com"
    ):
        """
        Initialize the DeepSeek adapter.

        Args:
            api_key: DeepSeek API key (defaults to DEEPSEEK_API_KEY env var)
            model: Model identifier to use (deepseek-chat or deepseek-coder)
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature (0-2)
            default_timeout: Default request timeout in seconds
            base_url: API base URL
        """
        if not OPENAI_AVAILABLE:
            raise ImportError("openai package is not installed. Install with: pip install openai")

        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise ValueError("DeepSeek API key not provided and DEEPSEEK_API_KEY not set")

        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.default_timeout = default_timeout
        self.base_url = base_url

        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=base_url
        )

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
        Generate a response using DeepSeek.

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
        prepared_messages = list(messages)

        if system:
            prepared_messages = [{"role": "system", "content": system}] + prepared_messages

        kwargs = {
            "model": self.model,
            "messages": prepared_messages,
            "temperature": temperature if temperature is not None else self.temperature,
        }

        if max_tokens or self.max_tokens:
            kwargs["max_tokens"] = max_tokens or self.max_tokens

        if tools:
            kwargs["tools"] = self._format_tools(tools)

        try:
            response = await asyncio.wait_for(
                self.client.chat.completions.create(**kwargs),
                timeout=timeout or self.default_timeout
            )

            return self._parse_response(response)

        except asyncio.TimeoutError:
            raise TimeoutError(f"DeepSeek API request timed out after {timeout or self.default_timeout}s")
        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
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
        prepared_messages = list(messages)

        if system:
            prepared_messages = [{"role": "system", "content": system}] + prepared_messages

        kwargs = {
            "model": self.model,
            "messages": prepared_messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "stream": True,
        }

        if max_tokens or self.max_tokens:
            kwargs["max_tokens"] = max_tokens or self.max_tokens

        if tools:
            kwargs["tools"] = self._format_tools(tools)

        stream = await self.client.chat.completions.create(**kwargs)

        async for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta

                if delta.content:
                    yield {"type": "content", "content": delta.content}

                if delta.tool_calls:
                    yield {"type": "tool_call_delta", "tool_calls": delta.tool_calls}

                if chunk.choices[0].finish_reason:
                    yield {
                        "type": "finish",
                        "finish_reason": chunk.choices[0].finish_reason
                    }

    def _format_tools(self, tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format tools for DeepSeek's API (OpenAI-compatible)."""
        formatted = []

        for tool in tools:
            parameters = tool.get("parameters", {})

            tool_def = {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": {
                        "type": "object",
                        "properties": parameters.get("properties", {}),
                        "required": parameters.get("required", [])
                    }
                }
            }
            formatted.append(tool_def)

        return formatted

    def _parse_response(self, response: Any) -> Dict[str, Any]:
        """Parse DeepSeek response into standard format."""
        choice = response.choices[0]
        message = choice.message

        content_blocks = []
        tool_calls = []

        if message.content:
            content_blocks.append({
                "type": "text",
                "text": message.content
            })

        if message.tool_calls:
            for tool_call in message.tool_calls:
                tool_calls.append({
                    "id": tool_call.id,
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments
                })

        return {
            "content": content_blocks,
            "tool_calls": tool_calls,
            "model": response.model,
            "id": response.id,
            "usage": {
                "input_tokens": response.usage.prompt_tokens,
                "output_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            },
            "finish_reason": choice.finish_reason
        }

    def supports_streaming(self) -> bool:
        """Check if streaming is supported."""
        return True

    def supports_tools(self) -> bool:
        """Check if tool calling is supported."""
        return True

    @classmethod
    def available(cls) -> bool:
        """Check if DeepSeek adapter is available."""
        return OPENAI_AVAILABLE
