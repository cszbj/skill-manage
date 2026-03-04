"""Tests for LLM adapters."""

import pytest
from llm import create_adapter
from llm.anthropic_adapter import AnthropicAdapter
from llm.openai_adapter import OpenAIAdapter


class TestLLMAdapters:
    """Test LLM adapter functionality."""

    def test_create_anthropic_adapter(self):
        """Test creating Anthropic adapter."""
        adapter = create_adapter(
            "anthropic",
            api_key="test-key-12345"
        )
        assert isinstance(adapter, AnthropicAdapter)
        assert adapter.api_key == "test-key-12345"

    def test_create_openai_adapter(self):
        """Test creating OpenAI adapter."""
        adapter = create_adapter(
            "openai",
            api_key="test-key-67890"
        )
        assert isinstance(adapter, OpenAIAdapter)
        assert adapter.api_key == "test-key-67890"

    def test_create_invalid_adapter(self):
        """Test creating an invalid adapter."""
        with pytest.raises(ValueError):
            create_adapter("invalid_provider")

    def test_anthropic_adapter_default_config(self):
        """Test Anthropic adapter default configuration."""
        adapter = AnthropicAdapter(api_key="test-key")
        assert adapter.model == "claude-3-haiku-20240307"
        assert adapter.max_tokens == 4096

    def test_anthropic_adapter_custom_config(self):
        """Test Anthropic adapter with custom configuration."""
        adapter = AnthropicAdapter(
            api_key="test-key",
            model="claude-3-opus-20240229",
            max_tokens=2000
        )
        assert adapter.model == "claude-3-opus-20240229"
        assert adapter.max_tokens == 2000

    @pytest.mark.requires_api_key
    @pytest.mark.asyncio
    async def test_anthropic_generate_simple(self, mock_llm_config):
        """Test Anthropic simple generation (requires API key)."""
        adapter = create_adapter(
            "anthropic",
            api_key=pytest.mock_api_key
        )

        messages = [{"role": "user", "content": "Hello"}]
        response = await adapter.generate(messages, **mock_llm_config)

        assert "content" in response
        assert "usage" in response

    @pytest.mark.requires_api_key
    @pytest.mark.asyncio
    async def test_anthropic_generate_with_tools(self, mock_llm_config):
        """Test Anthropic generation with tools (requires API key)."""
        adapter = create_adapter(
            "anthropic",
            api_key=pytest.mock_api_key
        )

        messages = [{"role": "user", "content": "What's 2+2?"}]
        tools = [
            {
                "name": "calculator.add",
                "description": "Add two numbers",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "a": {"type": "number"},
                        "b": {"type": "number"}
                    },
                    "required": ["a", "b"]
                }
            }
        ]

        response = await adapter.generate(messages, tools=tools, **mock_llm_config)

        assert "content" in response
        # May or may not have tool_calls depending on the model
