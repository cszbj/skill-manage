"""智谱AI GLM LLM 适配器。"""

import os
import json
import asyncio
from typing import Any, Dict, List, Optional
import logging

try:
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logger = logging.getLogger(__name__)


class GLMAdapter:
    """
    适配器用于智谱AI GLM API (兼容 OpenAI 格式)。

    支持：
    - 消息生成
    - 工具/函数调用
    - 流式响应
    - 多轮对话
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "glm-4.5-air",
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        default_timeout: Optional[int] = None,
        base_url: str = "https://open.bigmodel.cn/api/paas/v4/"
    ):
        """
        初始化 GLM 适配器。

        Args:
            api_key: 智谱AI API 密钥（默认使用 GLM_API_KEY 环境变量）
            model: 要使用的模型标识符 (glm-4-plus, glm-4-air, glm-4.5-air, etc.)
            max_tokens: 响应的最大 token 数
            temperature: 采样温度 (0-1)
            default_timeout: 默认请求超时时间（秒）
            base_url: API 基础 URL
        """
        if not OPENAI_AVAILABLE:
            raise ImportError("openai 包未安装。请运行: pip install openai")

        self.api_key = api_key or os.getenv("GLM_API_KEY")
        if not self.api_key:
            raise ValueError("未提供 GLM API 密钥且未设置 GLM_API_KEY")

        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

        # 允许通过环境变量或参数配置超时时间，避免长工具调用（如 docx 技能）频繁超时
        if default_timeout is None:
            env_timeout = os.getenv("GLM_DEFAULT_TIMEOUT") or os.getenv("SKLL_LLM_TIMEOUT")
            if env_timeout:
                try:
                    self.default_timeout = int(env_timeout)
                except ValueError:
                    logger.warning("Invalid GLM_DEFAULT_TIMEOUT/SKLL_LLM_TIMEOUT value, fallback to 300s")
                    self.default_timeout = 300
            else:
                # 相比原来的 120s 提高默认值，以适配文档类复杂任务
                self.default_timeout = 300
        else:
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
        使用 GLM 生成响应。

        Args:
            messages: 包含 'role' 和 'content' 的消息字典列表
            tools: 可选的工具定义列表，用于函数调用
            system: 可选的系统提示
            max_tokens: 覆盖 max_tokens
            temperature: 覆盖 temperature
            timeout: 请求超时时间（秒）

        Returns:
            包含 content、tool_calls、usage 等的响应字典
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
            raise TimeoutError(f"GLM API 请求在 {timeout or self.default_timeout} 秒后超时")
        except Exception as e:
            logger.error(f"GLM API 错误: {e}")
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
        生成流式响应。

        在响应到达时产生响应块。

        Args:
            messages: 消息字典列表
            tools: 可选的工具定义
            system: 可选的系统提示
            max_tokens: 覆盖 max_tokens
            temperature: 覆盖 temperature

        Yields:
            响应块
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
        """为 GLM API 格式化工具（OpenAI 兼容）。"""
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
        """将 GLM 响应解析为标准格式。"""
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
        """检查是否支持流式输出。"""
        return True

    def supports_tools(self) -> bool:
        """检查是否支持工具调用。"""
        return True

    def format_tool_response(self, tool_call_id: str, tool_name: str, content: str) -> Dict[str, Any]:
        """
        格式化工具响应消息以适配 GLM API。

        GLM API 需要特定的工具响应格式。
        """
        return {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "name": tool_name,
            "content": content
        }

    def format_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        格式化工具调用列表以适配 GLM API。

        GLM 需要特定的工具调用格式。
        """
        formatted = []
        for tool_call in tool_calls:
            args = tool_call.get("arguments", {})
            # Our standard format may provide arguments as dict or as JSON string.
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {}
            formatted.append({
                "id": tool_call.get("id", ""),
                "type": "function",
                "function": {
                    "name": tool_call.get("name", ""),
                    "arguments": json.dumps(args or {}, ensure_ascii=False)
                }
            })
        return formatted

    @classmethod
    def available(cls) -> bool:
        """检查 GLM 适配器是否可用。"""
        return OPENAI_AVAILABLE
