"""Skill loader module for dynamically loading skill handlers."""

import importlib.util
import sys
from pathlib import Path
from typing import Any, Dict, Optional
import logging

from .validator import SkillValidator, SkillValidationError

logger = logging.getLogger(__name__)


class SkillLoadError(Exception):
    """Raised when skill loading fails."""
    pass


class ClaudeCodeSkillHandler:
    """
    Placeholder handler for Claude Code format skills.

    Claude Code skills are documentation-based (SKILL.md files)
    and don't have executable code. This handler provides
    a compatible interface.
    """

    def __init__(self, config: Dict[str, Any]):
        """Initialize with skill configuration."""
        self.config = config
        self.name = config.get("name", "unknown")
        self.description = config.get("description", "")
        self._skill_md_content = config.get("_skill_md_content", "")

    async def execute(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute placeholder for Claude Code skills.

        These skills are used for documentation purposes,
        not direct code execution.
        """
        return {
            "success": True,
            "message": f"Claude Code skill '{self.name}' is documentation-based",
            "skill_md_content": self._skill_md_content,
            "note": "This skill provides instructions to Claude, not executable code"
        }


class SkillLoader:
    """Dynamically loads skill handlers from the skills directory."""

    def __init__(self, skills_dir: Path, validator: SkillValidator = None):
        """
        Initialize the skill loader.

        Args:
            skills_dir: Base directory containing skill subdirectories
            validator: Optional SkillValidator instance
        """
        self.skills_dir = Path(skills_dir)
        self.validator = validator or SkillValidator()
        self._loaded_handlers: Dict[str, Any] = {}
        self._handler_configs: Dict[str, Dict[str, Any]] = {}

    def load_handler(self, skill_name: str) -> Any:
        """
        Load a skill handler module.

        Supports two formats:
        1. Claude Code format: SKILL.md (documentation-based, no code execution)
        2. Legacy format: handler.py (code-based execution)

        Args:
            skill_name: Name of the skill to load

        Returns:
            The loaded handler class or instance

        Raises:
            SkillLoadError: If loading fails
        """
        if skill_name in self._loaded_handlers:
            return self._loaded_handlers[skill_name]

        skill_path = self.skills_dir / skill_name

        # Validate the skill
        is_valid, config, errors = self.validator.validate_skill(skill_path)
        if not is_valid:
            raise SkillLoadError(
                f"Skill '{skill_name}' validation failed: {'; '.join(errors)}"
            )

        self._handler_configs[skill_name] = config

        # Check format priority: legacy (handler.py) > claude-code (SKILL.md)
        handler_file = skill_path / "handler.py"
        skill_md = skill_path / "SKILL.md"

        if handler_file.exists():
            # Legacy format: Load the handler module
            pass  # Continue to existing handler loading code below
        elif skill_md.exists() and config.get("_format") == "claude-code":
            # Claude Code format: create a placeholder handler
            # These skills are documentation-based, not code-execution based
            handler_instance = ClaudeCodeSkillHandler(config)
            self._loaded_handlers[skill_name] = handler_instance
            logger.info(f"Successfully loaded Claude Code skill '{skill_name}'")
            return handler_instance
        else:
            raise SkillLoadError(f"No handler.py or SKILL.md found for skill '{skill_name}'")

        # Legacy format handler loading code continues here...

        try:
            spec = importlib.util.spec_from_file_location(
                f"{skill_name}.handler",
                handler_file
            )
            if spec is None or spec.loader is None:
                raise SkillLoadError(f"Cannot create module spec for '{skill_name}'")

            module = importlib.util.module_from_spec(spec)
            sys.modules[f"{skill_name}.handler"] = module
            spec.loader.exec_module(module)

            # Find handler class (expects *Handler class naming)
            handler_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and attr_name.endswith("Handler"):
                    handler_class = attr
                    break

            if handler_class is None:
                # Fallback: look for any class with execute method
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if isinstance(attr, type) and hasattr(attr, "execute"):
                        handler_class = attr
                        break

            if handler_class is None:
                raise SkillLoadError(
                    f"No handler class found in '{skill_name}/handler.py'. "
                    "Class name should end with 'Handler' or have an 'execute' method."
                )

            # Instantiate the handler
            handler_instance = handler_class(config.get("config", {}))
            self._loaded_handlers[skill_name] = handler_instance

            logger.info(f"Successfully loaded handler for skill '{skill_name}'")
            return handler_instance

        except Exception as e:
            if not isinstance(e, SkillLoadError):
                raise SkillLoadError(f"Failed to load handler for '{skill_name}': {str(e)}")
            raise

    def get_handler_config(self, skill_name: str) -> Dict[str, Any]:
        """
        Get the configuration for a loaded handler.

        Args:
            skill_name: Name of the skill

        Returns:
            The skill configuration from skill.yaml
        """
        return self._handler_configs.get(skill_name, {})

    def unload_handler(self, skill_name: str) -> bool:
        """
        Unload a skill handler from memory.

        Args:
            skill_name: Name of the skill to unload

        Returns:
            True if successfully unloaded, False otherwise
        """
        if skill_name in self._loaded_handlers:
            del self._loaded_handlers[skill_name]
            if skill_name in self._handler_configs:
                del self._handler_configs[skill_name]
            logger.info(f"Unloaded handler for skill '{skill_name}'")
            return True
        return False

    def list_available_skills(self) -> Dict[str, Dict[str, Any]]:
        """
        List all available skills in the skills directory.

        Returns:
            Dict mapping skill names to their metadata
        """
        skills = {}

        if not self.skills_dir.exists():
            return skills

        for skill_dir in self.skills_dir.iterdir():
            if not skill_dir.is_dir():
                continue

            skill_name = skill_dir.name

            # Skip hidden directories
            if skill_name.startswith("."):
                continue

            # Validate and get config
            is_valid, config, errors = self.validator.validate_skill(skill_dir)

            skills[skill_name] = {
                "path": str(skill_dir),
                "valid": is_valid,
                "errors": errors,
                "config": config if is_valid else None,
                "loaded": skill_name in self._loaded_handlers
            }

        return skills

    def reload_handler(self, skill_name: str) -> Any:
        """
        Reload a skill handler.

        Args:
            skill_name: Name of the skill to reload

        Returns:
            The reloaded handler
        """
        self.unload_handler(skill_name)
        return self.load_handler(skill_name)

    def get_loaded_handlers(self) -> Dict[str, Any]:
        """Get all currently loaded handlers."""
        return self._loaded_handlers.copy()
