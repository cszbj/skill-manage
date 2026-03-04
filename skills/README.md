# Skills 目录使用说明

## 从 Claude Code 导入 Skills

```bash
# 导入单个 skill
cp -r ~/.claude/skills/docx ./docx

# 导入多个 skills
cp -r ~/.claude/skills/docx ./docx
cp -r ~/.claude/skills/xlsx ./xlsx
cp -r ~/.claude/skills/pptx ./pptx
cp -r ~/.claude/skills/pdf ./pdf
cp -r ~/.claude/skills/algorithmic-art ./algorithmic_art

# 导入所有 Claude Code skills
for skill in docx xlsx pptx pdf algorithmic-art canvas-design webapp-testing; do
  cp -r ~/.claude/skills/$skill ${skill/-/_}
done
```

## Claude Code Skill 格式

每个 skill 只需要一个文件：

```text
my_skill/
└── SKILL.md    ← 包含 YAML front matter + Markdown 文档
```

## 重启后端

如果你是通过直接复制目录的方式导入 skills，重启后端以重新发现并注册工具：

```bash
cd /Users/lucifer/work/test/skill-tool
./stop.sh && ./start.sh
```

如果你是通过 API `/api/skills/import` 导入，后端会在导入后自动加载并注册工具（导入后即可用），无需重启。

## 可用的 Claude Code Skills

- docx - Word 文档操作
- xlsx - Excel 表格操作
- pptx - PowerPoint 演示文稿
- pdf - PDF 文档处理
- algorithmic-art - 算法艺术生成
- canvas-design - 视觉设计
- webapp-testing - Web 应用测试
- artifacts-builder - HTML 构件构建
- mcp-builder - MCP 服务器构建
- brand-guidelines - 品牌规范
- skill-creator - Skill 创建指南
