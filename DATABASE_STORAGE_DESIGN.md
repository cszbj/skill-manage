# Skill Registry 数据库存储设计方案

## 📋 当前问题分析

### 1. 内存存储的局限性

**当前实现** (`runtime/registry.py`):
- `self._skills: Dict[str, SkillMetadata]` - 内存字典存储技能元数据
- `self._execution_history: List[ExecutionRecord]` - 内存列表存储执行历史（最多 1000 条）

**问题**:
1. ❌ **数据不持久化**：服务重启后，技能状态（enabled/disabled）和执行历史都会丢失
2. ❌ **无法跨进程共享**：多个实例无法共享数据
3. ❌ **执行历史有限**：最多只保留 1000 条记录，无法进行历史分析
4. ❌ **查询效率低**：没有索引，复杂查询需要遍历所有数据
5. ❌ **无法统计分析**：无法按时间、技能、成功率等维度进行分析

---

## ✅ 改进方案：SQLite 数据库存储

### 设计原则

1. **持久化存储**：使用 SQLite 存储技能元数据和执行历史
2. **内存缓存**：保持内存缓存以提高读取性能
3. **向后兼容**：保持现有 API 不变，只改变底层存储
4. **渐进式迁移**：支持从内存存储平滑迁移到数据库存储

---

## 📊 数据库 Schema 设计

### 1. `skills` 表 - 技能元数据

```sql
CREATE TABLE skills (
    name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    description TEXT NOT NULL,
    author TEXT,
    note_zh TEXT,
    license TEXT,
    timeout INTEGER DEFAULT 30,
    parameters TEXT,  -- JSON 字符串
    tools TEXT,       -- JSON 字符串
    permissions TEXT, -- JSON 字符串
    dependencies TEXT, -- JSON 字符串
    registered_at TEXT NOT NULL,  -- ISO 8601 格式
    loaded BOOLEAN DEFAULT 0,
    enabled BOOLEAN DEFAULT 1,
    format TEXT DEFAULT 'legacy',  -- 'claude-code' or 'legacy'
    skill_md_content TEXT,  -- Full SKILL.md content for Claude Code format
    updated_at TEXT NOT NULL  -- 最后更新时间
);

CREATE INDEX idx_skills_enabled ON skills(enabled);
CREATE INDEX idx_skills_loaded ON skills(loaded);
CREATE INDEX idx_skills_format ON skills(format);
```

### 2. `executions` 表 - 执行历史

```sql
CREATE TABLE executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT NOT NULL,
    execution_id TEXT NOT NULL UNIQUE,
    started_at TEXT NOT NULL,  -- ISO 8601 格式
    completed_at TEXT,         -- ISO 8601 格式
    duration_ms REAL,
    success BOOLEAN DEFAULT 0,
    error TEXT,
    traceback TEXT,
    parameters TEXT,  -- JSON 字符串
    result TEXT,      -- JSON 字符串
    FOREIGN KEY (skill_name) REFERENCES skills(name) ON DELETE CASCADE
);

CREATE INDEX idx_executions_skill_name ON executions(skill_name);
CREATE INDEX idx_executions_started_at ON executions(started_at);
CREATE INDEX idx_executions_success ON executions(success);
CREATE INDEX idx_executions_execution_id ON executions(execution_id);
```

---

## 🏗️ 架构设计

### 分层架构

```
┌─────────────────────────────────────┐
│   SkillRegistry (API Layer)        │  ← 保持现有 API 不变
├─────────────────────────────────────┤
│   SkillStorage (Interface)         │  ← 抽象存储接口
├─────────────────────────────────────┤
│   DatabaseStorage (SQLite)         │  ← 数据库实现
│   MemoryStorage (Legacy)            │  ← 内存实现（可选）
└─────────────────────────────────────┘
```

### 存储策略

1. **技能元数据**：
   - 写入：同时写入数据库和内存缓存
   - 读取：优先从内存缓存读取，缓存未命中时从数据库加载

2. **执行历史**：
   - 写入：直接写入数据库（异步批量写入以提高性能）
   - 读取：从数据库查询（支持分页和过滤）

---

## 🔄 迁移策略

### 阶段 1：双写模式（过渡期）

- 同时写入内存和数据库
- 读取优先从内存，数据库作为备份
- 服务启动时从数据库恢复内存缓存

### 阶段 2：数据库优先模式

- 写入直接到数据库
- 内存缓存仅用于热数据
- 支持完全基于数据库的查询

---

## 📝 实现计划

1. ✅ 创建数据库存储层 (`runtime/storage.py`)
2. ✅ 更新 `SkillRegistry` 使用数据库存储
3. ✅ 添加数据库迁移和初始化逻辑
4. ✅ 保持向后兼容性
5. ✅ 添加配置选项（选择存储后端）

---

## 🎯 优势

1. ✅ **数据持久化**：服务重启后数据不丢失
2. ✅ **无限历史记录**：不再限制执行历史数量
3. ✅ **高效查询**：支持索引和复杂查询
4. ✅ **统计分析**：可以按时间、技能、成功率等维度分析
5. ✅ **跨进程共享**：多个实例可以共享同一个数据库文件
6. ✅ **向后兼容**：保持现有 API 不变

---

## ⚙️ 配置选项

```python
# 配置示例
SKILL_STORAGE_BACKEND = "database"  # "database" or "memory"
SKILL_DATABASE_PATH = "data/skills.db"  # SQLite 数据库路径
SKILL_CACHE_ENABLED = True  # 是否启用内存缓存
SKILL_EXECUTION_HISTORY_LIMIT = None  # None = 无限制
```
