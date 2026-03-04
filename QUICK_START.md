# 快速开始：让模型能够调用技能

## 问题

你的系统已经可以导入技能，但模型调用时无法运行。这是因为技能虽然被注册了，但可能：
1. 没有正确加载 handler
2. 没有正确注册为工具
3. 工具格式不符合 LLM 要求
4. 模型不知道如何使用工具

## 解决方案

我已经为你创建了以下工具和改进：

### 1. 诊断工具

运行诊断工具，检查当前状态：

```bash
python scripts/diagnose_skills.py
```

这将显示：
- ✅ 发现了多少个技能
- ✅ 加载了多少个技能
- ✅ 注册了多少个工具
- ✅ 工具格式是否正确
- ✅ LLM 适配器是否可用

### 2. 测试脚本

运行测试脚本，验证模型能否调用工具：

```bash
python scripts/test_skill_execution.py
```

这将：
- 初始化所有组件
- 加载所有技能
- 注册所有工具
- 测试模型调用

### 3. 代码改进

我已经做了以下改进：

#### a) 增强工具注册 (`agent/router.py`)
- ✅ 自动为有参数但无工具定义的技能创建默认工具
- ✅ 支持仅基于 metadata 注册工具
- ✅ 改进错误处理和日志

#### b) 优化系统提示词 (`agent/orchestrator.py`)
- ✅ 在提示词中列出可用工具
- ✅ 明确说明何时应该调用工具
- ✅ 强调工具调用的重要性

#### c) 增强日志记录
- ✅ 记录工具注册过程
- ✅ 记录工具调用过程
- ✅ 详细记录每个工具的信息

## 使用步骤

### 步骤 1：运行诊断

```bash
python scripts/diagnose_skills.py
```

查看输出，确认：
- 技能是否被正确发现
- 技能是否被正确加载
- 工具是否被正确注册
- 是否有格式问题

### 步骤 2：修复问题

根据诊断结果修复问题：

**如果技能未加载**：
- 检查 `skill.yaml` 是否正确
- 检查 `handler.py` 是否存在且正确
- 检查是否有依赖问题

**如果工具未注册**：
- 检查技能是否有 `tools` 定义
- 检查 handler 是否有 `get_tools()` 方法
- 检查技能是否有 `parameters`（系统会自动创建工具）

**如果工具格式错误**：
- 检查工具定义是否符合 JSON Schema
- 检查参数定义是否正确

### 步骤 3：测试执行

```bash
python scripts/test_skill_execution.py
```

这将测试：
- 模型能否看到工具
- 模型是否会调用工具
- 工具调用是否成功执行

### 步骤 4：使用系统

如果测试通过，你可以：

**命令行模式**：
```bash
python -m app.main --provider anthropic --interactive
```

**API 模式**：
```bash
uvicorn app.api_server:app --reload --port 8000
```

## 常见问题

### Q: 诊断显示工具已注册，但模型不调用？

**A**: 可能的原因：
1. 系统提示词不够明确 - 已改进 ✅
2. 工具描述不够清晰 - 检查 `skill.yaml` 中的 `description`
3. 模型参数设置 - 尝试降低 `temperature`

### Q: 模型调用了工具但执行失败？

**A**: 检查：
1. handler 实现是否正确
2. 参数验证是否通过
3. 查看执行日志

### Q: 技能有参数但没有工具定义？

**A**: 系统会自动创建默认工具 ✅
- 工具名 = 技能名
- 参数来自 `skill.yaml` 中的 `parameters`
- 描述来自 `skill.yaml` 中的 `description`

## 下一步

1. **立即运行诊断**：`python scripts/diagnose_skills.py`
2. **根据结果修复问题**
3. **运行测试**：`python scripts/test_skill_execution.py`
4. **开始使用**：`python -m app.main --interactive`

## 需要帮助？

如果遇到问题：
1. 查看 `IMPLEMENTATION_PLAN.md` 了解详细计划
2. 查看日志输出（设置 `LOG_LEVEL=DEBUG`）
3. 检查技能定义是否符合规范
