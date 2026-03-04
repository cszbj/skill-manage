"""Pytest configuration and shared fixtures."""

import asyncio
import os
import sys
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Generator

import pytest

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
async def mock_registry(temp_dir: Path) -> AsyncGenerator:
    """Create a mock skill registry for testing."""
    from runtime import SkillRegistry

    # Create a temporary skills directory
    skills_dir = temp_dir / "skills"
    skills_dir.mkdir()

    # Create a minimal test skill
    test_skill_dir = skills_dir / "test_skill"
    test_skill_dir.mkdir()

    # Create skill.yaml
    (test_skill_dir / "skill.yaml").write_text("""
name: test_skill
version: 1.0.0
description: A test skill
timeout: 30
parameters:
  - name: action
    type: string
    required: true
    enum: [info, test]
""")

    # Create handler.py
    (test_skill_dir / "handler.py").write_text("""
class TestSkillHandler:
    def __init__(self, config=None):
        self.config = config or {}

    async def execute(self, parameters, context=None):
        action = parameters.get('action', 'info')
        if action == 'info':
            return {'success': True, 'message': 'Test skill'}
        elif action == 'test':
            return {'success': True, 'result': 'test passed'}
        return {'success': False, 'error': 'Unknown action'}
""")

    # Create registry
    registry = SkillRegistry(skills_dir=skills_dir)
    await registry.initialize()

    yield registry

    # Cleanup
    import shutil
    shutil.rmtree(skills_dir, ignore_errors=True)


@pytest.fixture
def mock_api_key():
    """Mock API key for testing."""
    return os.getenv("ANTHROPIC_API_KEY", "test-api-key-12345")


@pytest.fixture
def mock_llm_config():
    """Mock LLM configuration."""
    return {
        "model": "claude-3-haiku-20240307",
        "max_tokens": 1000,
        "temperature": 0.7
    }


# Skip tests that require API keys if not available
def requires_api_key():
    """Decorator to skip tests that require API keys."""
    return pytest.mark.skipif(
        not os.getenv("ANTHROPIC_API_KEY"),
        reason="ANTHROPIC_API_KEY not set"
    )


# Skip tests that require network
def requires_network():
    """Decorator to skip tests that require network access."""
    return pytest.mark.skipif(
        os.getenv("SKIP_NETWORK_TESTS", "1") == "1",
        reason="Network tests skipped"
    )
