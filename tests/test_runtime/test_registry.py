"""Tests for runtime.registry module."""

import pytest
from pathlib import Path
from runtime.registry import SkillRegistry


class TestSkillRegistry:
    """Test SkillRegistry functionality."""

    @pytest.mark.asyncio
    async def test_registry_initialization(self, mock_registry):
        """Test registry can be initialized."""
        assert mock_registry is not None
        skills = mock_registry.list_skills()
        assert isinstance(skills, list)

    @pytest.mark.asyncio
    async def test_list_skills(self, mock_registry):
        """Test listing all skills."""
        skills = mock_registry.list_skills()
        assert len(skills) > 0
        assert "test_skill" in [s.name for s in skills]

    @pytest.mark.asyncio
    async def test_get_skill(self, mock_registry):
        """Test getting a specific skill."""
        skill = mock_registry.get_skill("test_skill")
        assert skill is not None
        assert skill.name == "test_skill"
        assert skill.description == "A test skill"

    @pytest.mark.asyncio
    async def test_get_nonexistent_skill(self, mock_registry):
        """Test getting a skill that doesn't exist."""
        skill = mock_registry.get_skill("nonexistent_skill")
        assert skill is None

    @pytest.mark.asyncio
    async def test_enable_skill(self, mock_registry):
        """Test enabling a skill."""
        mock_registry.enable_skill("test_skill")
        skill = mock_registry.get_skill("test_skill")
        assert skill.enabled is True

    @pytest.mark.asyncio
    async def test_disable_skill(self, mock_registry):
        """Test disabling a skill."""
        mock_registry.disable_skill("test_skill")
        skill = mock_registry.get_skill("test_skill")
        assert skill.enabled is False

    @pytest.mark.asyncio
    async def test_get_execution_history(self, mock_registry):
        """Test getting execution history."""
        history = mock_registry.get_execution_history(limit=10)
        assert isinstance(history, list)
