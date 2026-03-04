"""LLM adapters for multiple providers."""

from .anthropic_adapter import AnthropicAdapter
from .openai_adapter import OpenAIAdapter
from .deepseek_adapter import DeepSeekAdapter
from .glm_adapter import GLMAdapter

__all__ = [
    "AnthropicAdapter",
    "OpenAIAdapter",
    "DeepSeekAdapter",
    "GLMAdapter",
]

# Provider factory
ADAPTERS = {
    "anthropic": AnthropicAdapter,
    "openai": OpenAIAdapter,
    "deepseek": DeepSeekAdapter,
    "glm": GLMAdapter,
    "zhipu": GLMAdapter,  # Alias
    "claude": AnthropicAdapter,  # Alias
    "gpt": OpenAIAdapter,  # Alias
}


def create_adapter(provider: str, **kwargs) -> object:
    """
    Create an LLM adapter instance.

    Args:
        provider: Provider name (anthropic, openai, deepseek)
        **kwargs: Additional arguments to pass to the adapter

    Returns:
        Adapter instance

    Raises:
        ValueError: If provider is not supported
    """
    provider_lower = provider.lower()

    if provider_lower not in ADAPTERS:
        raise ValueError(
            f"Unsupported provider: {provider}. "
            f"Supported: {', '.join(ADAPTERS.keys())}"
        )

    adapter_class = ADAPTERS[provider_lower]
    return adapter_class(**kwargs)


def list_providers() -> list:
    """List available LLM providers."""
    return list(ADAPTERS.keys())


def is_available(provider: str) -> bool:
    """Check if a provider's adapter is available."""
    provider_lower = provider.lower()
    if provider_lower not in ADAPTERS:
        return False

    adapter_class = ADAPTERS[provider_lower]
    return adapter_class.available()
