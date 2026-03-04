"""技能运行时数据模型。"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, field


@dataclass
class SkillMetadata:
    """已注册技能的元数据。"""

    name: str
    version: str
    description: str
    author: Optional[str] = None
    note_zh: Optional[str] = None  # 中文备注说明
    license: Optional[str] = None  # Claude Code skills have license
    timeout: int = 30
    parameters: List[Dict] = field(default_factory=list)
    tools: List[Dict] = field(default_factory=list)
    permissions: List[Dict] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    registered_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    loaded: bool = False
    enabled: bool = True
    # Claude Code format support
    format: str = "legacy"  # "claude-code" or "legacy"
    skill_md_content: Optional[str] = None  # Full SKILL.md content for Claude Code format
    # 扩展元信息：来源与可用性
    source_type: Optional[str] = None  # e.g. "local", "claude", "skillsmp", "remote"
    source_uri: Optional[str] = None   # 原始导入路径或 URL
    is_usable: bool = False            # 是否“开箱即用”（有可执行 handler 且非纯文档）
    # 技能类型分级：A/B/C
    # - A: 验证通过，可直接调用并返回正确结果
    # - B: 部分通过，或需要外部接口/依赖
    # - C: 验证失败，缺少必要内容
    category: Optional[str] = None
    # 验证结果详情
    verified_actions: List[str] = field(default_factory=list)  # 已验证的 action 列表
    verification_result: Optional[str] = None  # 验证摘要


@dataclass
class ExecutionRecord:
    """技能执行记录。"""

    skill_name: str
    execution_id: str
    started_at: str
    completed_at: Optional[str] = None
    duration_ms: Optional[float] = None
    success: bool = False
    error: Optional[str] = None
    traceback: Optional[str] = None
    parameters: Dict = field(default_factory=dict)
    result: Optional[Dict] = None
