# 中文摘要 (note_zh) 功能使用指南

## 📖 功能说明

`note_zh` 是一个用于为技能添加中文描述的字段。当您导入 Claude Code 格式的技能时，如果在 `SKILL.md` 文件的 frontmatter 中定义了 `note_zh` 字段，系统会自动将其保留到生成的 `skill.yaml` 文件中，前端可以读取并显示这个中文说明。

---

## 🎯 使用方法

### 步骤 1：在 SKILL.md 中添加 note_zh

在技能目录下的 `SKILL.md` 文件顶部添加 frontmatter（元数据），包含 `note_zh` 字段：

```markdown
---
name: your_skill_name
version: 1.0.0
author: Your Name
description: Skill description in English
note_zh: 这里填写技能的中文描述
timeout: 60
---

# 技能详细说明

这里是技能的详细内容...
```

### 步骤 2：导入技能

使用系统导入技能时，`note_zh` 字段会自动被读取并保存到 `skill.yaml`：

```bash
python -m app.main --import-skills
```

### 步骤 3：查看生成的 skill.yaml

导入后，在生成的 `skill.yaml` 中会包含：

```yaml
name: your_skill_name
version: 1.0.0
author: Your Name
description: Skill description in English
note_zh: 这里填写技能的中文描述  # ← 中文说明被保留
timeout: 60
parameters:
  # ...
```

---

## 📝 完整示例

### 示例 1：文档处理技能

```markdown
---
name: document_processor
version: 1.0.0
author: cszfs
license: MIT
description: Process and analyze documents
note_zh: 文档处理与分析工具 - 支持多种格式的文档处理和智能分析
timeout: 120
---

# Document Processor

A powerful tool for processing various document formats...
```

### 示例 2：数据可视化技能

```markdown
---
name: data_visualizer
version: 2.0.0
author: Your Name
license: MIT
description: Create beautiful charts and graphs
note_zh: 数据可视化工具 - 将数据转换为精美的图表和图形
timeout: 60
---

# Data Visualizer

Transform your data into stunning visualizations...
```

---

## 🎨 最佳实践

### 1. 简洁明了

`note_zh` 应该简短精炼，用一句话说明技能的核心功能：

```markdown
note_zh: 文档处理工具 - 一键转换格式、提取内容、智能分析
```

### 2. 突出核心价值

强调技能能解决什么问题或提供什么价值：

```markdown
note_zh: 智能表格分析 - 自动识别数据模式、生成报告、预测趋势
```

### 3. 包含关键信息

如果有必要，可以包含使用场景或关键特性：

```markdown
note_zh: PDF工具包 - 合并、拆分、提取、转换，一站式PDF处理解决方案
```

---

## 🔍 技术实现

### 代码位置

`runtime/handler_generator.py` 第 771-772 行：

```python
# 如果 SKILL.md frontmatter 中包含 note_zh，则保留到 skill.yaml，供前端显示中文说明
"note_zh": metadata.get("note_zh"),
```

### 编码支持

生成的 `skill.yaml` 使用 UTF-8 编码，完美支持中文：

```python
with open(yaml_path, 'w', encoding='utf-8') as f:
    yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
```

---

## ✅ 功能验证

### 检查点 1：SKILL.md 包含 note_zh

```bash
# 查看 SKILL.md 的 frontmatter
head -10 skills/your_skill/SKILL.md
```

应该看到：
```markdown
---
name: your_skill
note_zh: 中文描述
---
```

### 检查点 2：生成的 skill.yaml 包含 note_zh

```bash
# 查看生成的 skill.yaml
cat skills/your_skill/skill.yaml | grep note_zh
```

应该看到：
```yaml
note_zh: 中文描述
```

---

## 🆚 对比：有 note_zh vs 没有 note_zh

### 没有 note_zh

```yaml
name: data_visualizer
description: Create beautiful charts and graphs
# 前端只显示英文描述
```

**用户体验**：中文用户可能不理解技能功能

### 有 note_zh

```yaml
name: data_visualizer
description: Create beautiful charts and graphs
note_zh: 数据可视化工具 - 将数据转换为精美的图表和图形
# 前端可以显示中文说明
```

**用户体验**：中文用户更容易理解技能功能

---

## 💡 使用建议

### 1. 所有技能都添加 note_zh

建议为所有技能添加中文说明，提升中文用户体验。

### 2. 保持 description 和 note_zh 的一致性

- `description`：英文描述，面向国际用户
- `note_zh`：中文描述，面向中文用户
- 两者描述的是同一个技能，保持含义一致

### 3. 定期更新

当技能功能更新时，记得同步更新 `note_zh` 描述。

---

## 📚 相关文档

- [Skill Import Guide](docs/DEPLOYMENT.md) - 技能导入流程
- [SKILL.md Format](docs/PROJECT_STRUCTURE.md) - 技能格式说明
- [Frontend Integration](README.md) - 前端集成说明

---

## 🎉 总结

### ✅ 功能状态

- **功能存在**：是的，`note_zh` 功能已实现
- **位置**：`runtime/handler_generator.py`
- **使用方式**：在 SKILL.md frontmatter 中添加
- **编码支持**：UTF-8，完美支持中文

### 🚀 立即使用

1. 在您的技能 `SKILL.md` 中添加 `note_zh` 字段
2. 重新导入技能
3. 前端就会显示中文说明

---

**最后更新**: 2026-03-04
**版本**: 1.0
