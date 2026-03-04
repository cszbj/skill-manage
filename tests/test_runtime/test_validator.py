"""Tests for runtime.validator module."""

import pytest
import tempfile
from pathlib import Path
from runtime.validator import SkillValidator, ValidationError


class TestSkillValidator:
    """Test SkillValidator functionality."""

    def test_validate_valid_skill_yaml(self):
        """Test validating a valid skill.yaml file."""
        validator = SkillValidator()

        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = Path(temp_dir)
            skill_yaml = skill_dir / "skill.yaml"

            # Write valid skill.yaml
            skill_yaml.write_text("""
name: test_skill
version: 1.0.0
description: A test skill
timeout: 30
parameters:
  - name: action
    type: string
    required: true
""")

            # Should not raise exception
            result = validator.validate_skill_yaml(skill_yaml)
            assert result is not None
            assert result["name"] == "test_skill"

    def test_validate_invalid_skill_yaml(self):
        """Test validating an invalid skill.yaml file."""
        validator = SkillValidator()

        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = Path(temp_dir)
            skill_yaml = skill_dir / "skill.yaml"

            # Write invalid skill.yaml (missing required fields)
            skill_yaml.write_text("""
name: test_skill
# missing version
""")

            with pytest.raises(ValidationError):
                validator.validate_skill_yaml(skill_yaml)

    def test_validate_skill_parameters(self):
        """Test validating skill parameters."""
        validator = SkillValidator()

        parameters = [
            {
                "name": "action",
                "type": "string",
                "required": True,
                "enum": ["info", "test"]
            }
        ]

        # Should not raise exception
        result = validator.validate_parameters(parameters)
        assert result is not None

    def test_validate_invalid_parameters(self):
        """Test validating invalid parameters."""
        validator = SkillValidator()

        # Invalid: missing required 'name' field
        parameters = [
            {
                "type": "string",
                "required": True
            }
        ]

        with pytest.raises(ValidationError):
            validator.validate_parameters(parameters)
