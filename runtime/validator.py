"""Skill schema validation module."""

import yaml
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
from jsonschema import validate, ValidationError
import logging

logger = logging.getLogger(__name__)


# Skill Schema Definition
SKILL_SCHEMA = {
    "type": "object",
    "required": ["name", "version", "description"],
    "properties": {
        "name": {
            "type": "string",
            "pattern": "^[a-z][a-z0-9_]*$",
            "minLength": 2,
            "maxLength": 64
        },
        "version": {
            "type": "string",
            "pattern": "^\\d+\\.\\d+\\.\\d+$"
        },
        "description": {
            "type": "string",
            "minLength": 10,
            "maxLength": 500
        },
        "author": {
            "type": "string"
        },
        "note_zh": {
            "type": "string",
            "description": "中文备注说明，描述技能的核心功能和用途"
        },
        "timeout": {
            "type": "number",
            "minimum": 1,
            "maximum": 300,
            "default": 30
        },
        "parameters": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "type"],
                "properties": {
                    "name": {"type": "string"},
                    "type": {"enum": ["string", "number", "boolean", "array", "object"]},
                    "required": {"type": "boolean"},
                    "default": {},
                    "description": {"type": "string"},
                    "enum": {"type": "array"}
                }
            }
        },
        "tools": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "description"],
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "parameters": {"type": "array"}
                }
            }
        },
        "permissions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "resource": {"type": "string"},
                    "actions": {"type": "array", "items": {"type": "string"}}
                }
            }
        },
        "dependencies": {
            "type": "array",
            "items": {"type": "string"}
        }
    }
}


class SkillValidationError(Exception):
    """Raised when skill validation fails."""

    def __init__(self, message: str, errors: List[str] = None):
        super().__init__(message)
        self.errors = errors or []


class SkillValidator:
    """Validates skill schemas and configurations."""

    def __init__(self):
        self.schema = SKILL_SCHEMA

    def validate_skill_directory(self, skill_path: Path) -> tuple[bool, List[str]]:
        """
        Validate a skill directory structure.

        Supports two formats:
        1. Legacy format: skill.yaml + handler.py (priority)
        2. Claude Code format: SKILL.md (fallback)

        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []

        # Priority 1: Check for legacy format (skill.yaml + handler.py)
        skill_yaml = skill_path / "skill.yaml"
        handler_py = skill_path / "handler.py"

        if skill_yaml.exists() and handler_py.exists():
            # Legacy format - both files required
            return True, errors

        # Priority 2: Check for Claude Code format (SKILL.md)
        skill_md = skill_path / "SKILL.md"
        if skill_md.exists():
            # Claude Code format - SKILL.md is sufficient
            return True, errors

        # No valid format found
        errors.append(f"Missing valid skill format. Need either: (1) skill.yaml + handler.py, or (2) SKILL.md")
        return False, errors

    def parse_skill_md_frontmatter(self, skill_md_path: Path) -> Tuple[bool, Dict[str, Any], List[str]]:
        """
        Parse Claude Code format SKILL.md front matter.

        Args:
            skill_md_path: Path to SKILL.md file

        Returns:
            Tuple of (is_valid, config_dict, error_messages)
        """
        errors = []
        config = {}

        try:
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Parse YAML front matter (between --- markers)
            frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
            if not frontmatter_match:
                errors.append("SKILL.md missing YAML front matter (---)")
                return False, {}, errors

            frontmatter_yaml = frontmatter_match.group(1)
            frontmatter = yaml.safe_load(frontmatter_yaml)

            if not isinstance(frontmatter, dict):
                errors.append("SKILL.md front matter is not a valid YAML dict")
                return False, {}, errors

            # Extract required fields
            config['name'] = frontmatter.get('name', skill_md_path.parent.name)
            config['version'] = frontmatter.get('version', '1.0.0')
            config['description'] = frontmatter.get('description', '')
            config['author'] = frontmatter.get('author', None)
            config['license'] = frontmatter.get('license', None)
            # Optional fields (keep parity with legacy schema where possible)
            config['note_zh'] = frontmatter.get('note_zh', None)
            config['timeout'] = frontmatter.get('timeout', 30)
            config['parameters'] = frontmatter.get('parameters', []) or []
            config['tools'] = frontmatter.get('tools', []) or []
            config['permissions'] = frontmatter.get('permissions', []) or []
            config['dependencies'] = frontmatter.get('dependencies', []) or []
            config['_format'] = 'claude-code'  # Mark as Claude Code format
            config['_skill_md_content'] = content  # Store full content for later use

            # Validate required fields
            if not config.get('description'):
                errors.append("SKILL.md missing 'description' in front matter")
                return False, {}, errors

            # Basic type validation for optional fields (keep it lightweight)
            if not isinstance(config.get('timeout'), (int, float)):
                errors.append("SKILL.md 'timeout' must be a number")
                return False, {}, errors
            for k in ("parameters", "tools", "permissions", "dependencies"):
                if not isinstance(config.get(k), list):
                    errors.append(f"SKILL.md '{k}' must be a list")
                    return False, {}, errors

            return True, config, errors

        except yaml.YAMLError as e:
            errors.append(f"Failed to parse SKILL.md YAML: {str(e)}")
            return False, {}, errors
        except Exception as e:
            errors.append(f"Failed to read SKILL.md: {str(e)}")
            return False, {}, errors

    def validate_skill_schema(self, skill_yaml_path: Path) -> tuple[bool, Dict[str, Any], List[str]]:
        """
        Validate skill.yaml against the schema.

        Returns:
            Tuple of (is_valid, parsed_config, error_messages)
        """
        errors = []

        try:
            with open(skill_yaml_path, 'r') as f:
                config = yaml.safe_load(f) or {}

            # 兼容外部/旧技能：如果缺少 name，用目录名填充，再做 schema 校验
            if isinstance(config, dict) and "name" not in config:
                config["name"] = skill_yaml_path.parent.name

            # 兼容 Claude Code / 旧格式：author 为 null 时自动修复
            if isinstance(config, dict) and config.get("author") is None:
                config["author"] = "Imported"

            # 兼容 note_zh 字段：允许为 null，自动转为空字符串，避免因类型不符导致整体校验失败
            if isinstance(config, dict) and config.get("note_zh") is None:
                config["note_zh"] = ""

            # 兼容 Claude Code 格式：tools 空列表不是错误，会自动生成
            # 不需要特殊处理，空列表是合法的
        except Exception as e:
            errors.append(f"Failed to parse YAML: {str(e)}")
            return False, {}, errors

        try:
            validate(instance=config, schema=self.schema)
        except ValidationError as e:
            errors.append(f"Schema validation failed: {e.message}")
            # 对于 Claude Code 格式，只报告错误但不阻止
            # 如果只是工具定义问题，继续加载
            if "tools" not in str(e):
                return False, {}, errors

        # Additional validation
        if not self._validate_parameter_names(config.get("parameters", [])):
            errors.append("Duplicate parameter names found")

        if not self._validate_tool_names(config.get("tools", [])):
            errors.append("Duplicate tool names found")

        return len(errors) == 0, config, errors

    def validate_handler_module(self, skill_path: Path) -> tuple[bool, List[str]]:
        """
        Validate that handler.py contains required components.

        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        handler_file = skill_path / "handler.py"

        try:
            with open(handler_file, 'r') as f:
                content = f.read()

            # Check for required class or functions
            if "class" not in content and "def " not in content:
                errors.append("handler.py must contain at least a class or function")

            # Check for async execute method
            if "async def execute" not in content:
                errors.append("handler.py should implement an async 'execute' method")

        except Exception as e:
            errors.append(f"Failed to read handler.py: {str(e)}")

        return len(errors) == 0, errors

    def _validate_parameter_names(self, parameters: List[Dict]) -> bool:
        """Check for duplicate parameter names."""
        names = [p.get("name") for p in parameters]
        return len(names) == len(set(names))

    def _validate_tool_names(self, tools: List[Dict]) -> bool:
        """Check for duplicate tool names."""
        names = [t.get("name") for t in tools]
        return len(names) == len(set(names))

    def validate_skill(self, skill_path: Path) -> tuple[bool, Dict[str, Any], List[str]]:
        """
        Perform complete validation of a skill.

        Supports two formats:
        1. Legacy format: skill.yaml + handler.py (priority)
        2. Claude Code format: SKILL.md (fallback)

        Returns:
            Tuple of (is_valid, config, error_messages)
        """
        all_errors = []

        # Validate directory structure
        valid_dir, dir_errors = self.validate_skill_directory(skill_path)
        all_errors.extend(dir_errors)

        if not valid_dir:
            return False, {}, all_errors

        # Check which format we're dealing with (priority: legacy > claude-code)
        skill_yaml = skill_path / "skill.yaml"
        handler_py = skill_path / "handler.py"
        skill_md = skill_path / "SKILL.md"

        if skill_yaml.exists() and handler_py.exists():
            # Legacy format
            valid_schema, config, schema_errors = self.validate_skill_schema(skill_yaml)
            all_errors.extend(schema_errors)

            # Set format to legacy
            if config:
                config['_format'] = 'legacy'

            # Validate handler
            valid_handler, handler_errors = self.validate_handler_module(skill_path)
            all_errors.extend(handler_errors)

            return len(all_errors) == 0, config if valid_schema else {}, all_errors
        elif skill_md.exists():
            # Claude Code format
            valid_schema, config, schema_errors = self.parse_skill_md_frontmatter(skill_md)
            all_errors.extend(schema_errors)

            # For Claude Code format, handler.py is optional
            # Skills are documentation-based, no code execution required
            return len(all_errors) == 0, config, all_errors
        else:
            # Should not happen if directory validation passed
            return False, {}, ["No valid skill format found"]
