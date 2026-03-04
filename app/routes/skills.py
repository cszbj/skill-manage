'''技能相关 API 路由'''

import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse, urljoin
from urllib.request import urlopen, Request

from fastapi import APIRouter, HTTPException, UploadFile, File
import yaml

from app.models import (
    CreateSkillRequest,
    ImportSkillRequest,
    ClaudeSkillInfo,
)
from app.security import _safe_extract_zip, MAX_ZIP_SIZE_BYTES, MAX_ZIP_SIZE_MB

router = APIRouter(prefix="/api/skills", tags=["skills"])

# 全局应用实例引用（由主模块设置）
_app_instance = None


def set_app_instance(app):
    """设置全局应用实例引用"""
    global _app_instance
    _app_instance = app


def get_app():
    """获取全局应用实例"""
    if not _app_instance:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return _app_instance


# ========== 技能列表与详情 ==========


@router.get("")
async def list_skills(loaded_only: bool = False, enabled_only: bool = False):
    '''列出所有技能'''
    app = get_app()
    skills = app.registry.list_skills(loaded_only=loaded_only, enabled_only=enabled_only)

    return {
        "skills": [
            {
                "name": s.name,
                "version": s.version,
                "description": s.description,
                "author": s.author,
                "note_zh": s.note_zh,
                "timeout": s.timeout,
                "loaded": s.loaded,
                "enabled": s.enabled,
                "parameters": s.parameters,
                "tools": s.tools,
                "format": getattr(s, "format", "legacy"),
                "source_type": getattr(s, "source_type", None),
                "source_uri": getattr(s, "source_uri", None),
                "is_usable": getattr(s, "is_usable", False),
                "category": getattr(s, "category", None),
            }
            for s in skills
        ]
    }


@router.get("/claude")
async def list_claude_skills() -> Dict[str, Any]:
    '''列出 Claude Code 技能目录中的技能'''
    claude_dir_env = os.getenv("CLAUDE_SKILLS_DIR") or "~/.claude/skills"
    root = Path(claude_dir_env).expanduser().resolve()

    if not root.exists() or not root.is_dir():
        return {"root": str(root), "skills": []}

    skills: list[ClaudeSkillInfo] = []

    for entry in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir():
            continue

        skill_yaml = None
        for name in ["skill.yaml", "skill.yml", "config.yaml", "config.yml"]:
            candidate = entry / name
            if candidate.exists():
                skill_yaml = candidate
                break

        info: Dict[str, Any] = {
            "name": entry.name,
            "path": str(entry),
            "has_skill_yaml": skill_yaml is not None,
            "description": None,
            "author": None,
            "version": None,
        }

        if skill_yaml is not None:
            try:
                with open(skill_yaml, "r", encoding="utf-8") as f:
                    cfg = yaml.safe_load(f) or {}
                if isinstance(cfg, dict):
                    info["description"] = cfg.get("description") or cfg.get("desc")
                    info["author"] = cfg.get("author")
                    info["version"] = cfg.get("version")
            except Exception:
                pass

        skills.append(ClaudeSkillInfo(**info))

    return {"root": str(root), "skills": [s.model_dump() for s in skills]}


@router.get("/{skill_name}")
async def get_skill(skill_name: str):
    '''获取单个技能详情'''
    app = get_app()
    skill = app.registry.get_skill(skill_name)
    if not skill:
        raise HTTPException(status_code=404, detail=f"Skill '{skill_name}' not found")

    return {
        "skill": {
            "name": skill.name,
            "version": skill.version,
            "description": skill.description,
            "author": skill.author,
            "note_zh": skill.note_zh,
            "timeout": skill.timeout,
            "loaded": skill.loaded,
            "enabled": skill.enabled,
            "parameters": skill.parameters,
            "tools": skill.tools,
        }
    }


# ========== 技能加载/卸载/重载 ==========


@router.post("/{skill_name}/load")
async def load_skill(skill_name: str):
    '''加载技能'''
    app = get_app()
    success = await app.registry.load_skill(skill_name)
    if success:
        app.router.register_tools_from_skill(skill_name)
    return {"success": success}


@router.post("/{skill_name}/unload")
async def unload_skill(skill_name: str):
    '''卸载技能'''
    app = get_app()
    success = await app.registry.unload_skill(skill_name)
    if success:
        app.router.unregister_tools_from_skill(skill_name)
    return {"success": success}


@router.post("/{skill_name}/reload")
async def reload_skill(skill_name: str):
    '''重新加载技能'''
    app = get_app()
    success = await app.registry.reload_skill(skill_name)
    if success:
        app.router.register_tools_from_skill(skill_name)
    return {"success": success}


@router.post("/{skill_name}/enable")
async def enable_skill(skill_name: str):
    '''启用技能'''
    app = get_app()
    return {"success": app.registry.enable_skill(skill_name)}


@router.post("/{skill_name}/disable")
async def disable_skill(skill_name: str):
    '''禁用技能'''
    app = get_app()
    return {"success": app.registry.disable_skill(skill_name)}


@router.delete("/{skill_name}")
async def delete_skill(skill_name: str):
    '''删除技能'''
    app = get_app()

    skill_dir = app.skills_dir / skill_name
    if not skill_dir.exists():
        raise HTTPException(status_code=404, detail=f"Skill '{skill_name}' not found")

    skill = app.registry.get_skill(skill_name)
    if skill and skill.loaded:
        await app.registry.unload_skill(skill_name)
        app.router.unregister_tools_from_skill(skill_name)

    try:
        shutil.rmtree(skill_dir)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete skill directory: {str(e)}")

    try:
        app.registry.storage.delete_skill(skill_name)
        if getattr(app.registry, "_cache_enabled", False):
            cache = getattr(app.registry, "_skills_cache", {})
            if isinstance(cache, dict) and skill_name in cache:
                del cache[skill_name]
    except Exception:
        import logging
        logging.getLogger(__name__).error(f"Failed to delete skill from storage: {e}")

    await app.registry.initialize()
    return {"success": True, "message": f"Skill '{skill_name}' deleted successfully"}


# ========== 创建技能 ==========


@router.post("")
async def create_skill(req: CreateSkillRequest):
    '''创建新技能'''
    app = get_app()

    skill_name = req.name.strip().lower().replace(" ", "_").replace("-", "_")
    if not skill_name or not skill_name.isidentifier():
        raise HTTPException(status_code=400, detail="Invalid skill name")

    skill_dir = app.skills_dir / skill_name
    if skill_dir.exists():
        raise HTTPException(status_code=409, detail=f"Skill '{skill_name}' already exists")

    try:
        skill_dir.mkdir(parents=True, exist_ok=True)

        frontmatter = {
            "name": skill_name,
            "version": req.version,
            "description": req.description,
        }
        if req.author:
            frontmatter["author"] = req.author
        if req.license:
            frontmatter["license"] = req.license
        if req.timeout:
            frontmatter["timeout"] = req.timeout
        if req.parameters:
            frontmatter["parameters"] = []
            for p in req.parameters:
                param_def = {"name": p.name, "type": p.type, "required": p.required, "description": p.description}
                if p.default is not None:
                    param_def["default"] = p.default
                if p.enum is not None:
                    param_def["enum"] = p.enum
                frontmatter["parameters"].append(param_def)
        if req.permissions:
            frontmatter["permissions"] = [{"resource": p.resource, "actions": p.actions} for p in req.permissions]

        skill_md_content = "---\n" + yaml.dump(frontmatter, allow_unicode=True, default_flow_style=False) + "---\n\n"
        skill_md_content += f"# {req.description}\n\n"
        if req.documentation:
            skill_md_content += req.documentation
        else:
            skill_md_content += "## Overview\n\nAdd your skill documentation here.\n\n## Usage\n\nDescribe how to use this skill.\n"

        with open(skill_dir / "SKILL.md", "w", encoding="utf-8") as f:
            f.write(skill_md_content)

        skill_config = {
            "name": skill_name,
            "version": req.version,
            "description": req.description,
            "author": req.author,
            "timeout": req.timeout,
            "parameters": [{"name": p.name, "type": p.type, "required": p.required, "description": p.description} for p in req.parameters],
            "tools": req.tools,
            "permissions": [{"resource": p.resource, "actions": p.actions} for p in req.permissions],
            "dependencies": [],
        }

        with open(skill_dir / "skill.yaml", "w", encoding="utf-8") as f:
            yaml.dump(skill_config, f, allow_unicode=True, default_flow_style=False)

        generator_success = False
        try:
            from runtime.handler_generator import HandlerGenerator

            generator = HandlerGenerator()
            generator_success, generator_message = await generator.generate_for_skill(skill_dir)
        except Exception:
            pass

        if not generator_success or not (skill_dir / "handler.py").exists():
            handler_code = f'''"""
{req.description}
This handler was auto-generated from SKILL.md.
"""

from typing import Dict, Any


class Handler:
    """{skill_name} 技能处理器"""

    def __init__(self):
        pass

    async def execute(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        return {{
            "success": True,
            "message": "{skill_name} 技能执行成功",
            "parameters": parameters
        }}

    def get_tools(self) -> list:
        return []
'''
            with open(skill_dir / "handler.py", "w", encoding="utf-8") as f:
                f.write(handler_code)

        await app.registry.initialize()
        await app.registry.load_skill(skill_name)
        app.router.register_tools_from_skill(skill_name)

        return {"success": True, "skill_name": skill_name, "message": f"Skill '{skill_name}' created successfully"}

    except Exception as e:
        if skill_dir.exists():
            shutil.rmtree(skill_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Failed to create skill: {str(e)}")


# ========== 导入技能 ==========


@router.post("/import")
async def import_skill(req: ImportSkillRequest):
    '''从目录或 URL 导入技能'''
    app = get_app()

    raw_source = req.source_path.strip()
    parsed = urlparse(raw_source)
    is_url = parsed.scheme in ("http", "https")

    temp_dir: Optional[Path] = None

    if is_url:
        temp_dir = Path(tempfile.mkdtemp(prefix="skill_import_"))

        host = parsed.netloc.lower()
        if "skillsmp.com" in host and not parsed.path.lower().endswith(".zip"):
            try:
                page_req = Request(
                    raw_source,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    },
                )
                page_resp = urlopen(page_req)
                page_html = page_resp.read()
                page_text = page_html.decode("utf-8", errors="ignore") if isinstance(page_html, bytes) else str(page_html)

                m = re.search(r'href=["\']([^"\']+\.zip)["\']', page_text, re.IGNORECASE)
                if m:
                    zip_href = m.group(1)
                    raw_source = urljoin(raw_source, zip_href)
                    parsed = urlparse(raw_source)
                else:
                    raise HTTPException(status_code=400, detail="Cannot find ZIP download link on SkillsMP page")
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to resolve ZIP from SkillsMP page: {e}")

        try:
            download_req = Request(
                raw_source,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
                    "Accept": "*/*",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
            )
            resp = urlopen(download_req)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to download skill: {e}")

        content_type = resp.headers.get("Content-Type", "")
        data = resp.read()

        if len(data) > MAX_ZIP_SIZE_BYTES:
            raise HTTPException(status_code=413, detail=f"ZIP too large. Max {MAX_ZIP_SIZE_MB}MB")

        if "zip" in content_type or raw_source.lower().endswith(".zip"):
            zip_path = temp_dir / "skill.zip"
            with open(zip_path, "wb") as f:
                f.write(data)
            try:
                with zipfile.ZipFile(zip_path, "r") as zf:
                    _safe_extract_zip(zf, temp_dir)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to extract ZIP: {e}")

            children = [p for p in temp_dir.iterdir() if p.is_dir()]
            source_path = children[0] if len(children) == 1 else temp_dir
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported content type: {content_type}")
    else:
        source_path = Path(raw_source).expanduser().resolve()
        if not source_path.exists():
            raise HTTPException(status_code=404, detail=f"Source path does not exist: {raw_source}")
        if not source_path.is_dir():
            raise HTTPException(status_code=400, detail="Source path must be a directory")

    if req.new_name:
        skill_name = req.new_name
    else:
        if is_url:
            base = Path(parsed.path).name or "imported_skill"
            if "." in base:
                base = base.rsplit(".", 1)[0]
            skill_name = base
        else:
            skill_name = source_path.name

    skill_name = skill_name.strip().lower().replace(" ", "_").replace("-", "_")
    if not skill_name or not skill_name.isidentifier():
        raise HTTPException(status_code=400, detail="Invalid skill name")

    target_dir = app.skills_dir / skill_name
    if target_dir.exists():
        raise HTTPException(status_code=409, detail=f"Skill '{skill_name}' already exists")

    try:
        source_yaml = source_path / "skill.yaml"
        if not source_yaml.exists():
            for alt_name in ["skill.yml", "config.yaml", "config.yml"]:
                alt_path = source_path / alt_name
                if alt_path.exists():
                    source_yaml = alt_path
                    break

        if source_yaml.exists():
            try:
                with open(source_yaml, "r", encoding="utf-8") as f:
                    skill_config = yaml.safe_load(f)

                if not isinstance(skill_config, dict):
                    raise ValueError("Invalid skill.yaml format")

                skill_config.setdefault("name", skill_name)
                raw_version = str(skill_config.get("version", "1.0.0"))
                skill_config["version"] = raw_version if re.match(r"^\d+\.\d+\.\d+$", raw_version) else "1.0.0"
                desc = skill_config.get("description") or f"Imported skill: {skill_name}"
                skill_config["description"] = desc if isinstance(desc, str) and len(desc.strip()) >= 10 else f"Imported skill: {skill_name}"

                timeout = skill_config.get("timeout", 30)
                try:
                    timeout_int = int(timeout)
                except (TypeError, ValueError):
                    timeout_int = 30
                skill_config["timeout"] = max(1, min(300, timeout_int))

            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Invalid skill.yaml: {str(e)}")
        else:
            skill_config = {
                "name": skill_name,
                "version": "1.0.0",
                "description": f"Imported skill: {skill_name}",
                "author": None,
                "timeout": 30,
                "parameters": [],
                "tools": [],
                "permissions": [],
                "dependencies": [],
            }

        target_dir.mkdir(parents=True, exist_ok=True)

        for item in source_path.iterdir():
            if item.is_file():
                shutil.copy2(item, target_dir / item.name)
            elif item.is_dir() and item.name != "__pycache__":
                shutil.copytree(item, target_dir / item.name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

        with open(target_dir / "skill.yaml", "w", encoding="utf-8") as f:
            yaml.dump(skill_config, f, allow_unicode=True, default_flow_style=False)

        skill_md_path = target_dir / "SKILL.md"
        if skill_md_path.exists():
            from runtime.handler_generator import HandlerGenerator

            generator = HandlerGenerator()
            await generator.generate_for_skill(target_dir, app.llm)
        elif not (target_dir / "handler.py").exists():
            handler_code = f'''"""
{skill_config.get("description", skill_name)}
"""

from typing import Dict, Any


class Handler:
    """{skill_name} 技能处理器"""

    async def execute(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        return {{"success": True, "message": "{skill_name} 技能执行成功", "parameters": parameters}}
'''
            with open(target_dir / "handler.py", "w", encoding="utf-8") as f:
                f.write(handler_code)

        await app.registry.initialize()
        await app.registry.load_skill(skill_name)
        app.router.register_tools_from_skill(skill_name)

        from runtime.verifier import SkillVerifier

        verifier = SkillVerifier(app.executor)
        verify_result = await verifier.verify_skill(skill_name, timeout=10)

        category = verify_result.get("category", "C")
        is_usable = verify_result.get("success", False)

        source_type_value = "local"
        if is_url:
            host = parsed.netloc.lower()
            source_type_value = "skillsmp" if "skillsmp.com" in host else "remote"

        app.registry.update_skill_metadata(
            skill_name,
            source_type=source_type_value,
            source_uri=raw_source,
            is_usable=is_usable,
            category=category,
            verified_actions=verify_result.get("tested_actions", []),
            verification_result=verify_result.get("summary", ""),
        )

        imported_files = list(target_dir.glob("*"))

        return {
            "success": True,
            "skill_name": skill_name,
            "message": f"Skill '{skill_name}' imported successfully",
            "files_count": len(imported_files),
            "description": skill_config.get("description", ""),
            "tools": skill_config.get("tools", []),
            "is_usable": is_usable,
            "category": category,
            "verification": verify_result,
        }

    except HTTPException:
        raise
    except Exception as e:
        if target_dir.exists():
            shutil.rmtree(target_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Failed to import skill: {str(e)}")
    finally:
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


@router.post("/import/upload")
async def import_skill_from_upload(
    file: UploadFile = File(..., description="技能 ZIP 压缩包"),
    new_name: Optional[str] = None,
):
    '''通过上传 ZIP 文件导入技能'''
    app = get_app()

    filename = file.filename or "uploaded_skill.zip"
    if not filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only ZIP files are supported")

    temp_dir = Path(tempfile.mkdtemp(prefix="skill_upload_"))
    zip_path = temp_dir / filename

    try:
        content = await file.read()
        if len(content) > MAX_ZIP_SIZE_BYTES:
            raise HTTPException(status_code=413, detail=f"ZIP too large. Max {MAX_ZIP_SIZE_MB}MB")

        with open(zip_path, "wb") as f:
            f.write(content)

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                _safe_extract_zip(zf, temp_dir)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to extract ZIP: {e}")

        children = [p for p in temp_dir.iterdir() if p.is_dir()]
        source_path = children[0] if len(children) == 1 else temp_dir

        if new_name:
            skill_name = new_name
        else:
            if len(children) == 1:
                skill_name = children[0].name
            else:
                base = Path(filename).name
                skill_name = base.rsplit(".", 1)[0] if "." in base else "uploaded_skill"

        skill_name = skill_name.strip().lower().replace(" ", "_").replace("-", "_")
        if not skill_name or not skill_name.isidentifier():
            raise HTTPException(status_code=400, detail="Invalid skill name")

        target_dir = app.skills_dir / skill_name
        if target_dir.exists():
            raise HTTPException(status_code=409, detail=f"Skill '{skill_name}' already exists")

        target_dir.mkdir(parents=True, exist_ok=False)

        source_yaml = source_path / "skill.yaml"
        if not source_yaml.exists():
            for alt_name in ["skill.yml", "config.yaml", "config.yml"]:
                alt_path = source_path / alt_name
                if alt_path.exists():
                    source_yaml = alt_path
                    break

        if source_yaml.exists():
            try:
                with open(source_yaml, "r", encoding="utf-8") as f:
                    skill_config = yaml.safe_load(f)

                if not isinstance(skill_config, dict):
                    raise ValueError("Invalid skill.yaml format")

                skill_config.setdefault("name", skill_name)
                raw_version = str(skill_config.get("version", "1.0.0"))
                skill_config["version"] = raw_version if re.match(r"^\d+\.\d+\.\d+$", raw_version) else "1.0.0"
                skill_config.setdefault("description", f"Imported skill '{skill_name}' from uploaded ZIP.")
                skill_config.setdefault("author", "unknown")
                try:
                    timeout_val = int(skill_config.get("timeout", 30))
                    skill_config["timeout"] = timeout_val if 0 < timeout_val <= 3600 else 30
                except Exception:
                    skill_config["timeout"] = 30

                for field, default in [("parameters", []), ("tools", []), ("permissions", []), ("dependencies", [])]:
                    if field not in skill_config or skill_config[field] is None:
                        skill_config[field] = default

                with open(target_dir / "skill.yaml", "w", encoding="utf-8") as f:
                    yaml.safe_dump(skill_config, f, sort_keys=False, allow_unicode=True)

            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to normalize skill.yaml: {e}")
        else:
            skill_config = {
                "name": skill_name,
                "version": "1.0.0",
                "description": f"Imported skill '{skill_name}' from uploaded ZIP.",
                "author": "unknown",
                "timeout": 30,
                "parameters": [],
                "tools": [],
                "permissions": [],
                "dependencies": [],
            }
            with open(target_dir / "skill.yaml", "w", encoding="utf-8") as f:
                yaml.safe_dump(skill_config, f, sort_keys=False, allow_unicode=True)

        description = skill_config.get("description", f"Skill '{skill_name}' imported from uploaded ZIP.")

        for item in source_path.iterdir():
            if item.name in {"__pycache__"}:
                continue
            if item.is_file():
                if item.name.endswith(".pyc"):
                    continue
                shutil.copy2(item, target_dir / item.name)
            elif item.is_dir():
                shutil.copytree(item, target_dir / item.name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

        skill_md_path = target_dir / "SKILL.md"
        if skill_md_path.exists():
            from runtime.handler_generator import HandlerGenerator

            generator = HandlerGenerator()
            await generator.generate_for_skill(target_dir, app.llm)

        await app.registry.initialize()
        await app.registry.load_skill(skill_name)
        app.router.register_tools_from_skill(skill_name)

        from runtime.verifier import SkillVerifier

        verifier = SkillVerifier(app.executor)
        verify_result = await verifier.verify_skill(skill_name, timeout=10)

        category = verify_result.get("category", "C")
        is_usable = verify_result.get("success", False)

        app.registry.update_skill_metadata(
            skill_name,
            source_type="upload",
            source_uri=filename,
            is_usable=is_usable,
            category=category,
            verified_actions=verify_result.get("tested_actions", []),
            verification_result=verify_result.get("summary", ""),
        )

        return {
            "success": True,
            "skill_name": skill_name,
            "message": f"Skill '{skill_name}' imported successfully",
            "format": "legacy",
            "description": description,
            "is_usable": is_usable,
            "category": category,
            "verification": verify_result,
        }

    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
