"""技能存储模块 - 提供数据库持久化存储。"""

import json
import sqlite3
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime
from contextlib import contextmanager

from .models import SkillMetadata, ExecutionRecord

logger = logging.getLogger(__name__)


class StorageError(Exception):
    """存储操作错误。"""
    pass


class SkillStorage:
    """技能存储抽象接口。"""

    def save_skill(self, metadata: SkillMetadata) -> None:
        """保存技能元数据。"""
        raise NotImplementedError

    def get_skill(self, name: str) -> Optional[SkillMetadata]:
        """获取技能元数据。"""
        raise NotImplementedError

    def list_skills(self) -> List[SkillMetadata]:
        """列出所有技能。"""
        raise NotImplementedError

    def delete_skill(self, name: str) -> bool:
        """删除技能。"""
        raise NotImplementedError

    def record_execution(self, record: ExecutionRecord) -> None:
        """记录执行历史。"""
        raise NotImplementedError

    def get_execution_history(
        self,
        skill_name: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> List[ExecutionRecord]:
        """获取执行历史。"""
        raise NotImplementedError

    def get_execution_count(self, skill_name: Optional[str] = None) -> int:
        """获取执行记录总数。"""
        raise NotImplementedError


class DatabaseStorage(SkillStorage):
    """基于 SQLite 的数据库存储实现。"""

    def __init__(self, db_path: Path):
        """
        初始化数据库存储。

        Args:
            db_path: SQLite 数据库文件路径
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self) -> None:
        """初始化数据库表结构。"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 创建 skills 表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS skills (
                    name TEXT PRIMARY KEY,
                    version TEXT NOT NULL,
                    description TEXT NOT NULL,
                    author TEXT,
                    note_zh TEXT,
                    license TEXT,
                    timeout INTEGER DEFAULT 30,
                    parameters TEXT,
                    tools TEXT,
                    permissions TEXT,
                    dependencies TEXT,
                    registered_at TEXT NOT NULL,
                    loaded BOOLEAN DEFAULT 0,
                    enabled BOOLEAN DEFAULT 1,
                    format TEXT DEFAULT 'legacy',
                    skill_md_content TEXT,
                    -- 扩展字段（可能通过迁移添加）
                    source_type TEXT,
                    source_uri TEXT,
                    is_usable BOOLEAN DEFAULT 0,
                    category TEXT,
                    updated_at TEXT NOT NULL
                )
            """)

            # 创建索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_skills_enabled 
                ON skills(enabled)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_skills_loaded 
                ON skills(loaded)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_skills_format 
                ON skills(format)
            """)

            # 确保扩展列存在（向后兼容旧数据库）
            cursor.execute("PRAGMA table_info(skills)")
            columns = {row["name"] for row in cursor.fetchall()}
            if "source_type" not in columns:
                cursor.execute("ALTER TABLE skills ADD COLUMN source_type TEXT")
            if "source_uri" not in columns:
                cursor.execute("ALTER TABLE skills ADD COLUMN source_uri TEXT")
            if "is_usable" not in columns:
                cursor.execute("ALTER TABLE skills ADD COLUMN is_usable BOOLEAN DEFAULT 0")
            if "category" not in columns:
                cursor.execute("ALTER TABLE skills ADD COLUMN category TEXT")

            # 创建 executions 表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    skill_name TEXT NOT NULL,
                    execution_id TEXT NOT NULL UNIQUE,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    duration_ms REAL,
                    success BOOLEAN DEFAULT 0,
                    error TEXT,
                    traceback TEXT,
                    parameters TEXT,
                    result TEXT,
                    FOREIGN KEY (skill_name) REFERENCES skills(name) ON DELETE CASCADE
                )
            """)

            # 创建索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_executions_skill_name 
                ON executions(skill_name)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_executions_started_at 
                ON executions(started_at)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_executions_success 
                ON executions(success)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_executions_execution_id 
                ON executions(execution_id)
            """)

            conn.commit()
            logger.info(f"数据库初始化完成: {self.db_path}")

    @contextmanager
    def _get_connection(self):
        """获取数据库连接（上下文管理器）。"""
        conn = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False,
            timeout=10.0
        )
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _serialize_json(self, obj: Any) -> Optional[str]:
        """序列化对象为 JSON 字符串。"""
        if obj is None:
            return None
        return json.dumps(obj, ensure_ascii=False)

    def _deserialize_json(self, json_str: Optional[str]) -> Any:
        """反序列化 JSON 字符串为对象。"""
        if json_str is None:
            return None
        try:
            return json.loads(json_str)
        except (json.JSONDecodeError, TypeError):
            return None

    def save_skill(self, metadata: SkillMetadata) -> None:
        """保存技能元数据。"""
        now = datetime.utcnow().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO skills (
                    name, version, description, author, note_zh, license,
                    timeout, parameters, tools, permissions, dependencies,
                    registered_at, loaded, enabled, format, skill_md_content,
                    source_type, source_uri, is_usable, category,
                    updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metadata.name,
                metadata.version,
                metadata.description,
                metadata.author,
                metadata.note_zh,
                metadata.license,
                metadata.timeout,
                self._serialize_json(metadata.parameters),
                self._serialize_json(metadata.tools),
                self._serialize_json(metadata.permissions),
                self._serialize_json(metadata.dependencies),
                metadata.registered_at,
                1 if metadata.loaded else 0,
                1 if metadata.enabled else 0,
                metadata.format,
                metadata.skill_md_content,
                metadata.source_type,
                metadata.source_uri,
                1 if metadata.is_usable else 0,
                metadata.category,
                now
            ))
            conn.commit()
            logger.debug(f"保存技能元数据: {metadata.name}")

    def get_skill(self, name: str) -> Optional[SkillMetadata]:
        """获取技能元数据。"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM skills WHERE name = ?", (name,))
            row = cursor.fetchone()
            if row is None:
                return None
            return self._row_to_metadata(row)

    def list_skills(self) -> List[SkillMetadata]:
        """列出所有技能。"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM skills ORDER BY name")
            rows = cursor.fetchall()
            return [self._row_to_metadata(row) for row in rows]

    def delete_skill(self, name: str) -> bool:
        """删除技能。"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM skills WHERE name = ?", (name,))
            conn.commit()
            deleted = cursor.rowcount > 0
            if deleted:
                logger.info(f"从数据库删除技能: {name}")
            return deleted

    def record_execution(self, record: ExecutionRecord) -> None:
        """记录执行历史。"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO executions (
                    skill_name, execution_id, started_at, completed_at,
                    duration_ms, success, error, traceback, parameters, result
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record.skill_name,
                record.execution_id,
                record.started_at,
                record.completed_at,
                record.duration_ms,
                1 if record.success else 0,
                record.error,
                record.traceback,
                self._serialize_json(record.parameters),
                self._serialize_json(record.result)
            ))
            conn.commit()
            logger.debug(f"记录执行历史: {record.execution_id}")

    def get_execution_history(
        self,
        skill_name: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> List[ExecutionRecord]:
        """获取执行历史。"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM executions"
            params = []

            if skill_name:
                query += " WHERE skill_name = ?"
                params.append(skill_name)

            query += " ORDER BY started_at DESC"

            if limit:
                query += " LIMIT ? OFFSET ?"
                params.extend([limit, offset])
            elif offset > 0:
                query += " LIMIT -1 OFFSET ?"
                params.append(offset)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._row_to_execution_record(row) for row in rows]

    def get_execution_count(self, skill_name: Optional[str] = None) -> int:
        """获取执行记录总数。"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if skill_name:
                cursor.execute(
                    "SELECT COUNT(*) FROM executions WHERE skill_name = ?",
                    (skill_name,)
                )
            else:
                cursor.execute("SELECT COUNT(*) FROM executions")
            return cursor.fetchone()[0]

    def _row_to_metadata(self, row: sqlite3.Row) -> SkillMetadata:
        """将数据库行转换为 SkillMetadata。"""
        return SkillMetadata(
            name=row["name"],
            version=row["version"],
            description=row["description"],
            author=row["author"],
            note_zh=row["note_zh"],
            license=row["license"],
            timeout=row["timeout"],
            parameters=self._deserialize_json(row["parameters"]) or [],
            tools=self._deserialize_json(row["tools"]) or [],
            permissions=self._deserialize_json(row["permissions"]) or [],
            dependencies=self._deserialize_json(row["dependencies"]) or [],
            registered_at=row["registered_at"],
            loaded=bool(row["loaded"]),
            enabled=bool(row["enabled"]),
            format=row["format"] or "legacy",
            skill_md_content=row["skill_md_content"],
            source_type=row["source_type"] if "source_type" in row.keys() else None,
            source_uri=row["source_uri"] if "source_uri" in row.keys() else None,
            is_usable=bool(row["is_usable"]) if "is_usable" in row.keys() and row["is_usable"] is not None else False,
            category=row["category"] if "category" in row.keys() else None,
        )

    def _row_to_execution_record(self, row: sqlite3.Row) -> ExecutionRecord:
        """将数据库行转换为 ExecutionRecord。"""
        return ExecutionRecord(
            skill_name=row["skill_name"],
            execution_id=row["execution_id"],
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            duration_ms=row["duration_ms"],
            success=bool(row["success"]),
            error=row["error"],
            traceback=row["traceback"],
            parameters=self._deserialize_json(row["parameters"]) or {},
            result=self._deserialize_json(row["result"])
        )


class MemoryStorage(SkillStorage):
    """内存存储实现（向后兼容）。"""

    def __init__(self):
        self._skills: Dict[str, SkillMetadata] = {}
        self._executions: List[ExecutionRecord] = []
        self._max_history = 1000

    def save_skill(self, metadata: SkillMetadata) -> None:
        """保存技能元数据。"""
        self._skills[metadata.name] = metadata

    def get_skill(self, name: str) -> Optional[SkillMetadata]:
        """获取技能元数据。"""
        return self._skills.get(name)

    def list_skills(self) -> List[SkillMetadata]:
        """列出所有技能。"""
        return list(self._skills.values())

    def delete_skill(self, name: str) -> bool:
        """删除技能。"""
        if name in self._skills:
            del self._skills[name]
            return True
        return False

    def record_execution(self, record: ExecutionRecord) -> None:
        """记录执行历史。"""
        self._executions.append(record)
        if len(self._executions) > self._max_history:
            self._executions = self._executions[-self._max_history:]

    def get_execution_history(
        self,
        skill_name: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> List[ExecutionRecord]:
        """获取执行历史。"""
        history = self._executions
        if skill_name:
            history = [r for r in history if r.skill_name == skill_name]
        history = sorted(history, key=lambda x: x.started_at, reverse=True)
        if offset > 0:
            history = history[offset:]
        if limit:
            history = history[:limit]
        return history

    def get_execution_count(self, skill_name: Optional[str] = None) -> int:
        """获取执行记录总数。"""
        if skill_name:
            return sum(1 for r in self._executions if r.skill_name == skill_name)
        return len(self._executions)
