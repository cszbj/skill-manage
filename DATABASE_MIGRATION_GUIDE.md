# 数据库存储迁移指南

## 📋 概述

系统已从内存存储迁移到 SQLite 数据库存储，提供数据持久化和更好的查询能力。

---

## ✅ 自动迁移

**无需手动操作！** 系统会自动处理迁移：

1. **首次启动**：自动创建数据库文件（`data/skills.db`）
2. **初始化时**：从文件系统扫描技能，保存到数据库
3. **状态保留**：如果技能已存在于数据库，会保留 `enabled` 和 `loaded` 状态

---

## 🔧 配置选项

### 环境变量

```bash
# 数据库路径（默认：skills 目录的父目录/data/skills.db）
export SKILL_DATABASE_PATH="data/skills.db"

# 是否使用数据库存储（默认：true）
export SKILL_USE_DATABASE="true"

# 是否启用内存缓存（默认：true，提高性能）
export SKILL_CACHE_ENABLED="true"
```

### 代码配置

```python
from runtime import SkillRegistry
from runtime.storage import DatabaseStorage, MemoryStorage
from pathlib import Path

# 方式 1: 使用默认配置（自动选择数据库存储）
registry = SkillRegistry(skills_dir=Path("skills"))

# 方式 2: 显式指定数据库存储
storage = DatabaseStorage(Path("data/skills.db"))
registry = SkillRegistry(skills_dir=Path("skills"), storage=storage)

# 方式 3: 使用内存存储（向后兼容，不推荐）
registry = SkillRegistry(skills_dir=Path("skills"), use_database=False)
```

---

## 📊 数据库结构

### skills 表

存储技能元数据：

```sql
CREATE TABLE skills (
    name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    description TEXT NOT NULL,
    author TEXT,
    note_zh TEXT,
    license TEXT,
    timeout INTEGER DEFAULT 30,
    parameters TEXT,      -- JSON 字符串
    tools TEXT,           -- JSON 字符串
    permissions TEXT,     -- JSON 字符串
    dependencies TEXT,    -- JSON 字符串
    registered_at TEXT NOT NULL,
    loaded BOOLEAN DEFAULT 0,
    enabled BOOLEAN DEFAULT 1,
    format TEXT DEFAULT 'legacy',
    skill_md_content TEXT,
    updated_at TEXT NOT NULL
);
```

### executions 表

存储执行历史：

```sql
CREATE TABLE executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT NOT NULL,
    execution_id TEXT NOT NULL UNIQUE,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    duration_ms REAL,
    success BOOLEAN DEFAULT 0,
    error TEXT,
    traceback TEXT,
    parameters TEXT,  -- JSON 字符串
    result TEXT,      -- JSON 字符串
    FOREIGN KEY (skill_name) REFERENCES skills(name) ON DELETE CASCADE
);
```

---

## 🔍 查询示例

### 使用 SQLite 命令行工具

```bash
# 打开数据库
sqlite3 data/skills.db

# 查看所有技能
SELECT name, version, enabled, loaded FROM skills;

# 查看执行历史（最近 10 条）
SELECT skill_name, execution_id, started_at, success 
FROM executions 
ORDER BY started_at DESC 
LIMIT 10;

# 统计每个技能的执行次数
SELECT skill_name, COUNT(*) as count 
FROM executions 
GROUP BY skill_name 
ORDER BY count DESC;

# 统计成功率
SELECT 
    skill_name,
    COUNT(*) as total,
    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful,
    ROUND(100.0 * SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) as success_rate
FROM executions
GROUP BY skill_name;
```

---

## 🚀 新功能

### 1. 数据持久化

- ✅ 服务重启后，技能状态（enabled/disabled）不会丢失
- ✅ 执行历史永久保存（不再限制为 1000 条）

### 2. 分页查询

API 现在支持分页：

```bash
# 获取第 1 页（每页 50 条）
GET /api/executions?limit=50&offset=0

# 获取第 2 页
GET /api/executions?limit=50&offset=50
```

### 3. 无限历史记录

不再限制执行历史数量，可以保存所有历史记录。

### 4. 高效查询

数据库索引提供快速查询：
- 按技能名称查询
- 按时间范围查询
- 按成功/失败状态查询

---

## ⚠️ 注意事项

### 1. 数据库文件位置

默认数据库文件位置：`skills 目录的父目录/data/skills.db`

例如：
- `skills/` 目录在 `/path/to/project/skills/`
- 数据库文件在 `/path/to/project/data/skills.db`

### 2. 备份建议

定期备份数据库文件：

```bash
# 备份
cp data/skills.db data/skills.db.backup

# 恢复
cp data/skills.db.backup data/skills.db
```

### 3. 性能优化

- **内存缓存**：默认启用，提高读取性能
- **批量写入**：执行历史使用批量写入（未来优化）
- **索引**：已创建必要的索引以提高查询速度

### 4. 并发访问

SQLite 支持多进程读取，但写入时会锁定。对于高并发场景，建议：
- 使用 PostgreSQL 等更强大的数据库（需要修改 `DatabaseStorage` 实现）
- 或者使用文件锁机制

---

## 🔄 回退到内存存储

如果需要回退到内存存储（不推荐）：

```python
# 方式 1: 环境变量
export SKILL_USE_DATABASE="false"

# 方式 2: 代码
registry = SkillRegistry(skills_dir=Path("skills"), use_database=False)
```

**注意**：回退后，数据库中的数据不会自动同步到内存，需要重新初始化。

---

## 📈 性能对比

| 操作 | 内存存储 | 数据库存储（无缓存） | 数据库存储（有缓存） |
|------|---------|-------------------|-------------------|
| 读取技能元数据 | O(1) | O(log n) | O(1) |
| 写入技能元数据 | O(1) | O(log n) | O(1) |
| 查询执行历史 | O(n) | O(log n) | O(log n) |
| 数据持久化 | ❌ | ✅ | ✅ |
| 历史记录限制 | 1000 条 | 无限制 | 无限制 |

---

## 🐛 故障排除

### 问题 1: 数据库文件权限错误

**错误**：`sqlite3.OperationalError: unable to open database file`

**解决**：
```bash
# 确保目录存在且有写权限
mkdir -p data
chmod 755 data
```

### 问题 2: 数据库损坏

**错误**：`sqlite3.DatabaseError: database disk image is malformed`

**解决**：
```bash
# 使用 SQLite 工具修复
sqlite3 data/skills.db ".recover" | sqlite3 data/skills.db.fixed
mv data/skills.db.fixed data/skills.db
```

### 问题 3: 数据不同步

**症状**：数据库中的数据和内存缓存不一致

**解决**：
```python
# 清除缓存（重启服务）
# 或者手动刷新
registry._skills_cache.clear()
```

---

## 📚 相关文档

- [数据库存储设计方案](./DATABASE_STORAGE_DESIGN.md)
- [API 文档](./ARCHITECTURE.md)
