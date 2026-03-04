"""技能注册模块 - 管理可用和已加载的技能。"""

import asyncio
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
import logging

from .loader import SkillLoader, SkillLoadError
from .validator import SkillValidator
from .storage import SkillStorage, DatabaseStorage, MemoryStorage
from .models import SkillMetadata, ExecutionRecord

logger = logging.getLogger(__name__)


class SkillRegistry:
    """
    系统中所有技能的中央注册表。

    提供：
    - 技能注册和发现
    - 生命周期管理（加载、卸载、重新加载）
    - 执行历史记录
    - 健康监控
    """

    def __init__(
        self,
        skills_dir: Path,
        storage: Optional[SkillStorage] = None,
        use_database: bool = True
    ):
        """
        初始化技能注册表。

        Args:
            skills_dir: 包含技能子目录的目录
            storage: 存储后端实例（可选，如果不提供则根据 use_database 自动创建）
            use_database: 是否使用数据库存储（默认 True）
        """
        self.skills_dir = Path(skills_dir)
        self.validator = SkillValidator()
        self.loader = SkillLoader(skills_dir, self.validator)

        # 初始化存储后端
        if storage is not None:
            self.storage = storage
        elif use_database:
            # 使用数据库存储
            db_path = Path(os.getenv(
                "SKILL_DATABASE_PATH",
                self.skills_dir.parent / "data" / "skills.db"
            ))
            self.storage = DatabaseStorage(db_path)
            logger.info(f"使用数据库存储: {db_path}")
        else:
            # 使用内存存储（向后兼容）
            self.storage = MemoryStorage()
            logger.info("使用内存存储（数据不会持久化）")

        # 内存缓存（用于快速访问）
        self._skills_cache: Dict[str, SkillMetadata] = {}
        self._cache_enabled = os.getenv("SKILL_CACHE_ENABLED", "true").lower() == "true"

    def _classify_skill(self, metadata: SkillMetadata, force_reclassify: bool = False) -> str:
        """
        根据业务需求对技能进行分类：

        - A: 验证通过，所有 action 都能成功调用并返回正确结果
        - B: 部分通过，或需要外部接口/依赖
        - C: 验证失败，缺少必要内容

        优先级：
        1. 如果 metadata 中已有验证结果（category），直接使用
        2. 否则根据基础指标判断
        """
        # 优先使用验证结果（导入时已通过 SkillVerifier 更新）
        # 但如果没有任何验证痕迹（verified_actions/verification_result 为空），则允许根据最新文件重新推断，
        # 避免“历史分类”把已修复的技能永久锁死在 C 类。
        if not force_reclassify:
            existing_category = getattr(metadata, "category", None)
            has_verification = bool(getattr(metadata, "verified_actions", None)) or bool(getattr(metadata, "verification_result", None))
            if existing_category in ("A", "B", "C") and has_verification:
                return existing_category

        # 没有验证结果时，按基础指标判断
        tools = metadata.tools or []
        parameters = metadata.parameters or []

        # 没有 tools 且没有 parameters -> C
        if not tools and not parameters:
            return "C"

        # handler 未实现（缺失/占位符）：
        # - legacy 技能：属于“有骨架但不可用/待完善” -> B
        # - claude-code 纯文档技能：保持 C
        if not self._check_handler_implementation(metadata.name):
            fmt = (getattr(metadata, "format", None) or "").lower()
            return "C" if fmt == "claude-code" else "B"

        # 检查外部依赖
        permissions = metadata.permissions or []
        dependencies = metadata.dependencies or []
        source_type = (metadata.source_type or "").lower()

        has_network = any(
            isinstance(p, dict) and str(p.get("resource", "")).lower() in {"network", "external_service", "http", "api"}
            for p in permissions
        )
        has_external_deps = bool(dependencies) or any(
            isinstance(p, dict) and str(p.get("resource", "")).lower() in {"database", "db", "sql", "redis"}
            for p in permissions
        )
        from_market = source_type in {"skillsmp", "remote", "claude-remote"}

        if has_network or has_external_deps or from_market:
            return "B"

        return "A"

    def refresh_skill_from_disk(self, name: str, force_reclassify: bool = True) -> bool:
        """
        从磁盘重新读取 skill.yaml/SKILL.md，并刷新存储中的技能元数据。

        主要用于修复“技能文件已更新但数据库/缓存仍是旧分类”的场景。
        """
        skill_path = self.skills_dir / name
        if not skill_path.exists():
            return False

        is_valid, config, errors = self.validator.validate_skill(skill_path)
        if not is_valid:
            logger.warning(f"刷新技能元数据失败 '{name}': {errors}")
            return False

        existing = self.storage.get_skill(name)
        is_claude_code = (config.get("_format") == "claude-code")

        if existing:
            metadata = existing
        else:
            # 新技能（尽量与 initialize() 的默认行为保持一致）
            metadata = SkillMetadata(
                name=name,
                version=config.get("version", "1.0.0"),
                description=config.get("description", ""),
                author=config.get("author"),
                note_zh=config.get("note_zh"),
                license=config.get("license"),
                timeout=int(config.get("timeout", 30) or 30),
                parameters=config.get("parameters", []) or [],
                tools=config.get("tools", []) or [],
                permissions=config.get("permissions", []) or [],
                dependencies=config.get("dependencies", []) or [],
                format="claude-code" if is_claude_code else "legacy",
                skill_md_content=config.get("_skill_md_content") if is_claude_code else None,
                source_type="claude" if is_claude_code else "local",
                source_uri=None,
                is_usable=not is_claude_code,
                category=None,
            )

        # 覆盖为磁盘上的最新配置（保留 enabled/loaded/registered_at 等运行态字段）
        metadata.version = config.get("version", metadata.version)
        metadata.description = config.get("description", metadata.description)
        metadata.author = config.get("author", metadata.author)
        metadata.note_zh = config.get("note_zh", metadata.note_zh)
        metadata.license = config.get("license", metadata.license)
        try:
            metadata.timeout = int(config.get("timeout", metadata.timeout) or metadata.timeout)
        except Exception:
            pass
        metadata.parameters = config.get("parameters", metadata.parameters) or []
        metadata.tools = config.get("tools", metadata.tools) or []
        metadata.permissions = config.get("permissions", metadata.permissions) or []
        metadata.dependencies = config.get("dependencies", metadata.dependencies) or []
        metadata.format = "claude-code" if is_claude_code else "legacy"
        metadata.skill_md_content = config.get("_skill_md_content") if is_claude_code else getattr(metadata, "skill_md_content", None)

        try:
            metadata.category = self._classify_skill(metadata, force_reclassify=force_reclassify)
        except Exception as e:
            logger.warning(f"刷新分类失败 '{name}': {e}")

        self.storage.save_skill(metadata)
        if self._cache_enabled:
            self._skills_cache[name] = metadata
        return True
    
    def _check_handler_implementation(self, skill_name: str) -> bool:
        """
        检查技能的 handler 是否真的实现了功能（不是占位符）。
        
        Returns:
            True 如果 handler 已实现，False 如果是占位符
        """
        import re
        handler_path = self.skills_dir / skill_name / "handler.py"
        if not handler_path.exists():
            return False
        
        try:
            content = handler_path.read_text(encoding='utf-8')
            content_lower = content.lower()
            
            # 识别常见占位符实现（更稳健：匹配所有 return {...} 片段，避免被后续 f-string 干扰）
            placeholder_keywords = ("not yet implemented", "please refer")
            return_error_re = re.compile(
                r'return\s+\{[\s\S]*?"success"\s*:\s*False[\s\S]*?"error"\s*:\s*(?:f)?["\']([^"\']+)["\']',
                re.IGNORECASE,
            )

            for m in return_error_re.finditer(content):
                error_msg = (m.group(1) or "").lower()
                if any(k in error_msg for k in placeholder_keywords):
                    return False

            # 其它占位符信号：显式 NotImplementedError 或 TODO 提示
            if re.search(r'raise\s+NotImplementedError', content, re.IGNORECASE):
                return False
            if "todo:" in content_lower and "implement" in content_lower:
                return False
            
            return True
        except Exception as e:
            logger.warning(f"检查 handler 实现时出错 ({skill_name}): {e}")
            # 出错时保守处理，假设已实现
            return True

    async def initialize(self) -> Dict[str, Any]:
        """
        通过发现和验证所有技能来初始化注册表。

        Returns:
            发现的技能摘要
        """
        logger.info(f"从 {self.skills_dir} 初始化技能注册表")

        available = self.loader.list_available_skills()

        # 清理数据库中已不存在的技能（例如重命名/删除了 skills/<name> 目录）
        # 避免前端仍展示“幽灵技能”。
        try:
            available_names = set(available.keys())
            for meta in self.storage.list_skills():
                if meta.name not in available_names:
                    self.storage.delete_skill(meta.name)
                    if self._cache_enabled:
                        self._skills_cache.pop(meta.name, None)
        except Exception as e:
            logger.warning(f"Failed to prune missing skills from storage: {e}")

        registered = 0
        failed = 0
        updated = 0

        for skill_name, info in available.items():
            if info["valid"]:
                config = info["config"]

                # Handle both Claude Code and legacy formats
                is_claude_code = config.get("_format") == "claude-code"

                # 检查数据库中是否已存在该技能
                existing = self.storage.get_skill(skill_name)
                if existing:
                    # 如果已存在，保留 enabled 和 loaded 状态，更新其他字段
                    # 注意：note_zh 需要从最新的配置中读取，这样修改 skill.yaml 后前端才能看到最新的中文说明
                    metadata = SkillMetadata(
                        name=skill_name,
                        version=config.get("version", existing.version),
                        description=config.get("description", existing.description),
                        author=config.get("author", existing.author),
                        note_zh=config.get("note_zh", existing.note_zh),
                        license=config.get("license", existing.license),
                        timeout=config.get("timeout", existing.timeout),
                        parameters=config.get("parameters", existing.parameters),
                        tools=config.get("tools", existing.tools),
                        permissions=config.get("permissions", existing.permissions),
                        dependencies=config.get("dependencies", existing.dependencies),
                        registered_at=existing.registered_at,  # 保留原始注册时间
                        loaded=existing.loaded,  # 保留加载状态
                        enabled=existing.enabled,  # 保留启用状态
                        format="claude-code" if is_claude_code else "legacy",
                        skill_md_content=config.get("_skill_md_content") if is_claude_code else existing.skill_md_content,
                        source_type=existing.source_type,
                        source_uri=existing.source_uri,
                        is_usable=existing.is_usable,
                        category=existing.category,
                    )
                    updated += 1
                else:
                    # 新技能
                    metadata = SkillMetadata(
                        name=skill_name,
                        version=config.get("version", "1.0.0"),
                        description=config.get("description", ""),
                        author=config.get("author"),
                        note_zh=config.get("note_zh"),
                        timeout=config.get("timeout", 30),
                        parameters=config.get("parameters", []),
                        tools=config.get("tools", []),
                        permissions=config.get("permissions", []),
                        dependencies=config.get("dependencies", []),
                        license=config.get("license"),
                        format="claude-code" if is_claude_code else "legacy",
                        skill_md_content=config.get("_skill_md_content") if is_claude_code else None,
                        # 默认来源与可用性：本地扫描的技能标记为 local，可执行性由 format 推断
                        source_type="claude" if is_claude_code else "local",
                        source_uri=None,
                        is_usable=not is_claude_code,
                        category=None,
                    )

                # 基于最新元数据推断/刷新技能类型分级
                try:
                    metadata.category = self._classify_skill(metadata)
                    
                    # 如果分类为 B 类且 handler 是占位符，尝试自动生成 handler
                    if metadata.category == "B":
                        handler_implemented = self._check_handler_implementation(skill_name)
                        if not handler_implemented:
                            # handler 是占位符，尝试自动生成
                            from .handler_generator import HandlerGenerator
                            generator = HandlerGenerator()
                            skill_dir = self.skills_dir / skill_name
                            
                            # 尝试从 skill.yaml 生成 handler
                            success, msg = generator.generate_handler_from_yaml(skill_dir)
                            if success:
                                logger.info(f"Auto-generated handler for B-class skill '{skill_name}': {msg}")
                                # 重新检查分类（handler 已生成，应该变成 A 类）
                                metadata.category = self._classify_skill(metadata)
                            else:
                                logger.debug(f"Could not auto-generate handler for '{skill_name}': {msg}")
                except Exception as e:
                    # 分类失败时不影响主流程，保持原有值或 None
                    logger.warning(f"Error classifying skill '{skill_name}': {e}")

                # 保存到存储后端
                self.storage.save_skill(metadata)
                # 更新内存缓存
                if self._cache_enabled:
                    self._skills_cache[skill_name] = metadata
                registered += 1
            else:
                logger.warning(f"跳过无效的技能 '{skill_name}': {info['errors']}")
                failed += 1

        logger.info(f"注册表初始化完成: {registered} 个技能已注册 ({updated} 个更新), {failed} 个失败")

        return {
            "registered": registered,
            "updated": updated,
            "failed": failed,
            "total": registered + failed
        }

    def list_skills(
        self,
        loaded_only: bool = False,
        enabled_only: bool = False
    ) -> List[SkillMetadata]:
        """
        列出所有已注册的技能。

        Args:
            loaded_only: 仅返回已加载的技能
            enabled_only: 仅返回已启用的技能

        Returns:
            技能元数据列表
        """
        # 从存储后端获取所有技能
        if self._cache_enabled and self._skills_cache:
            skills = list(self._skills_cache.values())
        else:
            skills = self.storage.list_skills()
            # 更新缓存
            if self._cache_enabled:
                self._skills_cache = {s.name: s for s in skills}

        if loaded_only:
            skills = [s for s in skills if s.loaded]

        if enabled_only:
            skills = [s for s in skills if s.enabled]

        return skills

    def get_skill(self, name: str) -> Optional[SkillMetadata]:
        """获取特定技能的元数据。"""
        # 优先从缓存读取
        if self._cache_enabled and name in self._skills_cache:
            return self._skills_cache[name]
        # 从存储后端读取
        metadata = self.storage.get_skill(name)
        if metadata and self._cache_enabled:
            self._skills_cache[name] = metadata
        return metadata

    def skill_exists(self, name: str) -> bool:
        """检查技能是否已注册。"""
        if self._cache_enabled and name in self._skills_cache:
            return True
        return self.storage.get_skill(name) is not None

    async def load_skill(self, name: str) -> bool:
        """
        将技能处理程序加载到内存中。

        Args:
            name: 要加载的技能名称

        Returns:
            成功返回 True，否则返回 False
        """
        # 尽量以磁盘为准，避免“文件已更新但元数据仍旧”的现象
        self.refresh_skill_from_disk(name, force_reclassify=True)
        metadata = self.get_skill(name)
        if metadata is None:
            logger.error(f"无法加载未注册的技能 '{name}'")
            return False

        if not metadata.enabled:
            logger.warning(f"无法加载已禁用的技能 '{name}'")
            return False

        try:
            self.loader.load_handler(name)
            metadata.loaded = True
            # 保存到存储后端
            self.storage.save_skill(metadata)
            # 更新缓存
            if self._cache_enabled:
                self._skills_cache[name] = metadata
            logger.info(f"已加载技能 '{name}'")
            return True
        except SkillLoadError as e:
            logger.error(f"加载技能 '{name}' 失败: {e}")
            return False

    async def unload_skill(self, name: str) -> bool:
        """
        从内存中卸载技能处理程序。

        Args:
            name: 要卸载的技能名称

        Returns:
            成功返回 True，否则返回 False
        """
        metadata = self.get_skill(name)
        if metadata is None:
            return False

        result = self.loader.unload_handler(name)
        if result:
            metadata.loaded = False
            # 保存到存储后端
            self.storage.save_skill(metadata)
            # 更新缓存
            if self._cache_enabled:
                self._skills_cache[name] = metadata
            logger.info(f"已卸载技能 '{name}'")

        return result

    async def reload_skill(self, name: str) -> bool:
        """
        重新加载技能处理程序。

        Args:
            name: 要重新加载的技能名称

        Returns:
            成功返回 True，否则返回 False
        """
        # reload 应体现磁盘上的最新 skill.yaml / handler.py
        self.refresh_skill_from_disk(name, force_reclassify=True)
        metadata = self.get_skill(name)
        if metadata is None:
            return False

        try:
            self.loader.reload_handler(name)
            metadata.loaded = True
            # 保存到存储后端
            self.storage.save_skill(metadata)
            # 更新缓存
            if self._cache_enabled:
                self._skills_cache[name] = metadata
            logger.info(f"已重新加载技能 '{name}'")
            return True
        except SkillLoadError as e:
            logger.error(f"重新加载技能 '{name}' 失败: {e}")
            metadata.loaded = False
            # 保存到存储后端
            self.storage.save_skill(metadata)
            # 更新缓存
            if self._cache_enabled:
                self._skills_cache[name] = metadata
            return False

    def enable_skill(self, name: str) -> bool:
        """启用技能。"""
        metadata = self.get_skill(name)
        if metadata:
            metadata.enabled = True
            # 保存到存储后端
            self.storage.save_skill(metadata)
            # 更新缓存
            if self._cache_enabled:
                self._skills_cache[name] = metadata
            return True
        return False

    def disable_skill(self, name: str) -> bool:
        """禁用技能。"""
        metadata = self.get_skill(name)
        if metadata:
            metadata.enabled = False
            # 保存到存储后端
            self.storage.save_skill(metadata)
            # 更新缓存
            if self._cache_enabled:
                self._skills_cache[name] = metadata
            return True
        return False

    def get_handler(self, name: str) -> Optional[Any]:
        """
        获取技能的已加载处理程序实例。

        Args:
            name: 技能名称

        Returns:
            处理程序实例，如果未加载则返回 None
        """
        return self.loader.get_loaded_handlers().get(name)

    def update_skill_metadata(self, name: str, **fields: Any) -> bool:
        """
        更新指定技能的元数据（例如来源、中文说明、可用性标志等）。

        Args:
            name: 技能名称
            fields: 要更新的字段和值

        Returns:
            True 如果更新成功，否则 False
        """
        metadata = self.get_skill(name)
        if not metadata:
            return False

        changed = False
        for key, value in fields.items():
            if hasattr(metadata, key):
                setattr(metadata, key, value)
                changed = True

        if not changed:
            return False

        # 根据可能更新的字段重新计算分类（例如 format / is_usable / source_type 变化）
        try:
            metadata.category = self._classify_skill(metadata, force_reclassify=False)
        except Exception:
            # 分类失败不影响元数据其它字段更新
            pass

        # 持久化到存储后端
        self.storage.save_skill(metadata)

        # 更新缓存
        if self._cache_enabled:
            self._skills_cache[name] = metadata

        return True

    def record_execution(self, record: ExecutionRecord) -> None:
        """添加执行记录到历史记录。"""
        # 保存到存储后端（数据库会自动处理，无需限制）
        self.storage.record_execution(record)

    def get_execution_history(
        self,
        skill_name: Optional[str] = None,
        limit: Optional[int] = 100,
        offset: int = 0
    ) -> List[ExecutionRecord]:
        """
        获取执行历史记录。

        Args:
            skill_name: 按技能名称过滤（可选）
            limit: 返回的最大记录数（None 表示无限制）
            offset: 偏移量（用于分页）

        Returns:
            执行记录列表
        """
        return self.storage.get_execution_history(
            skill_name=skill_name,
            limit=limit,
            offset=offset
        )

    def get_health_status(self) -> Dict[str, Any]:
        """获取注册表和所有技能的健康状态。"""
        skills = self.list_skills()
        return {
            "total_skills": len(skills),
            "loaded_skills": sum(1 for s in skills if s.loaded),
            "enabled_skills": sum(1 for s in skills if s.enabled),
            "execution_records": self.storage.get_execution_count(),
            "storage_type": type(self.storage).__name__,
            "cache_enabled": self._cache_enabled,
            "skills": {
                meta.name: {
                    "loaded": meta.loaded,
                    "enabled": meta.enabled,
                    "version": meta.version
                }
                for meta in skills
            }
        }

    async def shutdown(self) -> None:
        """关闭注册表并卸载所有技能。"""
        logger.info("关闭技能注册表")

        # 卸载当前已加载的所有技能处理器
        for meta in self.list_skills():
            if meta.loaded:
                try:
                    await self.unload_skill(meta.name)
                except Exception as e:
                    logger.error(f"卸载技能 '{meta.name}' 时出错: {e}")

        logger.info("技能注册表关闭完成")
