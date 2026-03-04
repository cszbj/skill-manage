# Smoke Test 功能测试指南

## 测试目标

测试技能导入时的自动 smoke test 功能，验证：
1. 导入技能后自动执行轻量级测试
2. smoke test 结果正确反映技能的可用性
3. 测试结果在 API 响应中正确返回

## 推荐的技能类型

从 https://skillsmp.com/zh 选择技能时，建议优先选择以下类型的技能：

### ✅ 适合测试的技能特征

1. **参数简单**
   - 只有基础类型参数（string、number、boolean）
   - 参数数量少（1-3个）
   - 有合理的默认值或枚举值

2. **无外部依赖**
   - 不需要数据库连接
   - 不需要 API 密钥
   - 不需要网络请求（或网络请求失败不影响基本执行）

3. **执行快速**
   - 能在 5 秒内完成
   - 没有长时间运行的操作

4. **有 handler.py**
   - Legacy 格式（有 skill.yaml + handler.py）
   - 或者 Claude Code 格式（只有 SKILL.md，会自动生成 handler）

### ❌ 不适合测试的技能

- 需要特定环境配置的技能
- 需要外部服务（数据库、API）的技能
- 参数复杂（嵌套对象、数组）的技能
- 执行时间长的技能

## 测试步骤

### 1. 选择一个技能

访问 https://skillsmp.com/zh，找一个简单的技能，例如：
- 文本处理类技能
- 数据转换类技能
- 简单的工具类技能

### 2. 获取技能链接

有两种方式：
- **方式一**：直接使用 ZIP 下载链接（推荐）
  - 例如：`https://skillsmp.com/zh/xxx/your_skill.zip`
  
- **方式二**：使用技能页面链接
  - 例如：`https://skillsmp.com/zh/xxx/your_skill`
  - 系统会自动解析页面找到 ZIP 下载链接

### 3. 导入技能

使用前端界面或 API：

**前端界面：**
1. 打开 Skills 页面
2. 点击 "Import Skill"
3. 在 "SkillsMP 下载链接" 输入框中粘贴链接
4. 点击 "Import" 按钮

**API 调用：**
```bash
curl -X POST http://localhost:8000/api/skills/import \
  -H "Content-Type: application/json" \
  -d '{
    "source_path": "https://skillsmp.com/zh/xxx/your_skill.zip",
    "new_name": "test_skill"
  }'
```

### 4. 检查响应结果

导入响应应该包含以下字段：

```json
{
  "success": true,
  "skill_name": "test_skill",
  "message": "...",
  "format": "legacy" 或 "claude-code",
  "description": "...",
  "is_usable": true/false,
  "smoke_test": {
    "success": true/false,
    "error": null 或 "错误信息"
  }
}
```

### 5. 验证结果

**成功情况：**
- `smoke_test.success` 为 `true`
- `smoke_test.error` 为 `null`
- `is_usable` 为 `true`（对于 legacy 格式）

**失败情况：**
- `smoke_test.success` 为 `false`
- `smoke_test.error` 包含具体错误信息
- `is_usable` 为 `false`（如果 smoke test 失败）

## 测试示例

### 示例 1：测试一个简单的文本处理技能

假设从 skillsmp.com 找到一个 "text-uppercase" 技能：

```bash
# 导入
curl -X POST http://localhost:8000/api/skills/import \
  -H "Content-Type: application/json" \
  -d '{
    "source_path": "https://skillsmp.com/zh/text-uppercase/text-uppercase.zip",
    "new_name": "test_uppercase"
  }'

# 预期响应
{
  "success": true,
  "skill_name": "test_uppercase",
  "smoke_test": {
    "success": true,
    "error": null
  },
  "is_usable": true
}
```

### 示例 2：测试一个可能失败的技能

如果技能有运行时错误（例如缺少依赖），smoke test 应该能捕获：

```json
{
  "success": true,
  "skill_name": "test_failed_skill",
  "smoke_test": {
    "success": false,
    "error": "ModuleNotFoundError: No module named 'some_module'"
  },
  "is_usable": false
}
```

## 调试技巧

如果 smoke test 失败，可以：

1. **查看技能详情**
   ```bash
   curl http://localhost:8000/api/skills/test_skill
   ```

2. **手动执行技能**
   ```bash
   curl -X POST http://localhost:8000/api/skills/test_skill/execute \
     -H "Content-Type: application/json" \
     -d '{
       "parameters": {"param1": "test"}
     }'
   ```

3. **查看后端日志**
   - 检查控制台输出的 smoke test 执行日志
   - 查看是否有异常堆栈信息

## 注意事项

1. **网络访问**：确保后端可以访问 skillsmp.com
2. **超时设置**：smoke test 默认超时 5 秒，如果技能执行较慢可能超时
3. **参数生成**：smoke test 会自动生成占位参数，如果技能对参数有严格要求可能失败
4. **环境依赖**：确保技能所需的 Python 包已安装
