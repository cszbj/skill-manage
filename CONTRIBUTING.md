# 贡献指南

感谢您对 Enterprise Skill Runtime 的关注！我们欢迎各种形式的贡献。

## 📋 目录

- [行为准则](#行为准则)
- [如何贡献](#如何贡献)
- [开发流程](#开发流程)
- [代码规范](#代码规范)
- [提交规范](#提交规范)
- [Pull Request 指南](#pull-request-指南)
- [获取帮助](#获取帮助)

---

## 🤝 行为准则

在参与本项目之前，请阅读并遵守我们的[行为准则](CODE_OF_CONDUCT.md)。

- 🌈 **尊重差异**：欢迎不同背景和观点的贡献者
- 💬 **建设性讨论**：专注于问题本身，而非个人
- 🔧 **优雅接受批评**：建设性批评有助于改进
- 🎯 **关注社区利益**：做对整个社区最有利的事

---

## 🚀 如何贡献

### 报告 Bug

如果您发现了 Bug，请：

1. 检查 [Issues](https://gitee.com/cszfs/skill-tool/issues) 是否已有相同报告
2. 如果没有，创建新 Issue，包含以下信息：
   - **标题**：简洁描述 Bug（如：`[Bug] API 返回 500 错误`）
   - **环境**：
     ```bash
     python --version
     pip list | grep skill-tool
     ```
   - **复现步骤**：
     1. 步骤 1
     2. 步骤 2
     3. 步骤 3
   - **预期行为**：您期望发生什么
   - **实际行为**：实际发生了什么
   - **日志/截图**：相关的错误日志或截图
   - **附加信息**：任何其他有助于诊断的信息

### 提交功能建议

如果您有好的功能建议：

1. 先检查 [Issues](https://gitee.com/cszfs/skill-tool/issues) 是否已有类似建议
2. 创建新 Issue，包含：
   - **标题**：简洁描述功能（如：`[Feature] 支持新的 LLM 提供商`）
   - **问题描述**：这个功能解决什么问题
   - **建议方案**：您认为应该如何实现
   - **替代方案**：考虑过哪些其他方案
   - **附加信息**：示例代码、设计图、参考链接等

### 提交代码

这是最直接的贡献方式！请遵循以下流程。

---

## 🔧 开发流程

### 1. 环境设置

```bash
# 1. Fork 本仓库到您的 Gitee 账号
# 访问 https://gitee.com/cszfs/skill-tool 点击 "Fork"

# 2. 克隆您的 Fork
git clone https://gitee.com/<您的用户名>/skill-tool.git
cd skill-tool

# 3. 添加上游仓库（方便同步最新代码）
git remote add upstream https://gitee.com/cszfs/skill-tool.git

# 4. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
venv\Scripts\activate  # Windows

# 5. 安装依赖
pip install -r requirements.txt
pip install -r requirements-dev.txt  # 开发依赖

# 6. 安装 pre-commit hooks（可选但推荐）
pip install pre-commit
pre-commit install
```

### 2. 创建分支

```bash
# 同步最新代码
git fetch upstream
git checkout dev-1.0
git merge upstream/dev-1.0

# 创建功能分支（命名规范）
git checkout -b feature/your-feature-name    # 新功能
git checkout -b fix/your-bug-fix             # Bug 修复
git checkout -b docs/your-doc-update         # 文档更新
git checkout -b refactor/your-refactor       # 代码重构
git checkout -b test/your-test-improvement   # 测试改进
```

**分支命名规范**：

| 类型 | 前缀 | 示例 |
|------|------|------|
| 新功能 | `feature/` | `feature/openai-adapter` |
| Bug 修复 | `fix/` | `fix/api-timeout-error` |
| 文档更新 | `docs/` | `docs/update-readme` |
| 代码重构 | `refactor/` | `refactor/skill-registry` |
| 性能优化 | `perf/` | `perf/reduce-memory` |
| 测试相关 | `test/` | `test/add-unit-tests` |
| 破坏性变更 | `break/` | `break/change-api-signature` |

### 3. 进行开发

```bash
# 编写代码
vim your_file.py

# 运行测试
pytest tests/

# 运行类型检查（可选）
mypy runtime/

# 运行代码格式化
black runtime/
isort runtime/

# 检查代码规范
flake8 runtime/
```

### 4. 提交代码

```bash
# 添加文件
git add your_file.py

# 提交（遵循提交规范，见下文）
git commit -m "feat: 添加 OpenAI API 适配器"
```

### 5. 推送到您的 Fork

```bash
git push origin feature/your-feature-name
```

### 6. 创建 Pull Request

1. 访问您 Fork 的仓库页面
2. 点击 "Pull Request"
3. 填写 PR 模板
4. 等待审查和合并

---

## 📐 代码规范

### Python 代码规范

我们遵循 **PEP 8** 标准，并使用以下工具：

```bash
# Black - 代码格式化
pip install black
black runtime/ llm/ agent/ app/

# isort - import 排序
pip install isort
isort runtime/ llm/ agent/ app/

# flake8 - 代码检查
pip install flake8
flake8 runtime/ llm/ agent/ app/ --max-line-length=100

# mypy - 类型检查（可选）
pip install mypy
mypy runtime/
```

### 代码风格示例

```python
# ✅ 好的代码风格
from typing import Optional, List


class SkillRegistry:
    """技能注册表类。

    负责技能的注册、查找和生命周期管理。
    """

    def __init__(self, skills_dir: str) -> None:
        """初始化技能注册表。

        Args:
            skills_dir: 技能目录路径
        """
        self.skills_dir = skills_dir
        self._skills: dict[str, Skill] = {}

    def get_skill(self, name: str) -> Optional[Skill]:
        """获取指定名称的技能。

        Args:
            name: 技能名称

        Returns:
            技能对象，如果不存在返回 None
        """
        return self._skills.get(name)


# ❌ 避免的代码风格
class skillRegistry:  # 类名应该是 PascalCase
    def __init__(self, skills_dir):
        self.skills_dir=skills_dir  # 运算符周围缺少空格
        self._skills = {}  # 缺少类型注解

    def get_skill(self,name):  # 参数列表缺少空格
        return self._skills.get(name)  # 缺少返回类型注解
```

### 文档字符串规范

使用 **Google 风格**的文档字符串：

```python
def execute_skill(
    skill_name: str,
    parameters: dict[str, Any],
    timeout: int = 30
) -> ExecutionResult:
    """执行指定的技能。

    Args:
        skill_name: 要执行的技能名称
        parameters: 技能参数字典
        timeout: 超时时间（秒），默认 30 秒

    Returns:
        ExecutionResult: 包含执行结果的对象

    Raises:
        SkillNotFoundError: 如果技能不存在
        TimeoutError: 如果执行超时
        ValidationError: 如果参数验证失败

    Example:
        >>> result = execute_skill("weather", {"city": "Tokyo"})
        >>> print(result.output)
        "Tokyo: 晴天, 20°C"
    """
    ...
```

### 导入顺序

```python
# 1. 标准库导入
import asyncio
import os
from pathlib import Path
from typing import Optional, Dict, Any

# 2. 第三方库导入
import yaml
from fastapi import FastAPI
from pydantic import BaseModel

# 3. 本地导入
from runtime.registry import SkillRegistry
from runtime.executor import SkillExecutor
from utils.config import load_config
```

---

## 📝 提交规范

我们遵循 **[Conventional Commits](https://www.conventionalcommits.org/)** 规范。

### 提交格式

```
<类型>(<范围>): <简短描述>

<详细描述>

<footer>
```

### 类型（Type）

| 类型 | 说明 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat(api): 添加批量执行接口` |
| `fix` | Bug 修复 | `fix(executor): 修复超时未生效的问题` |
| `docs` | 文档更新 | `docs(readme): 更新安装说明` |
| `style` | 代码格式（不影响逻辑） | `style(runtime): 统一代码格式` |
| `refactor` | 代码重构 | `refactor(registry): 重构技能加载逻辑` |
| `perf` | 性能优化 | `perf(db): 优化数据库查询性能` |
| `test` | 测试相关 | `test(validator): 添加参数验证测试` |
| `chore` | 构建/工具相关 | `chore(deps): 更新依赖版本` |
| `revert` | 回退提交 | `revert: 回退 feat(xxx)` |

### 示例

```bash
# 简单提交
git commit -m "feat: 添加 DeepSeek API 适配器"

# 带范围的提交
git commit -m "fix(api): 修复 WebSocket 连接断开问题"

# 带详细描述的提交
git commit -m "feat(skill): 支持技能版本管理

- 添加 skill.yaml 的 version 字段
- 实现技能版本冲突检测
- 添加版本兼容性检查逻辑

Closes #123"
```

---

## 📨 Pull Request 指南

### PR 标题格式

```
<类型>: <简短描述>
```

示例：
- `feat: 添加批量执行技能功能`
- `fix: 修复内存泄漏问题`
- `docs: 更新 API 文档`

### PR 描述模板

创建 PR 时，请包含以下信息：

```markdown
## 变更类型
- [ ] 新功能
- [ ] Bug 修复
- [ ] 代码重构
- [ ] 文档更新
- [ ] 性能优化
- [ ] 测试相关

## 变更说明
<!-- 简要描述您的变更内容 -->

## 相关 Issue
<!-- 如果解决了某个 Issue，请使用 "Closes #123" 格式 -->
Closes #

## 测试
<!-- 描述您如何测试这些变更 -->
- [ ] 单元测试通过
- [ ] 集成测试通过
- [ ] 手动测试通过

## 截图（如适用）
<!-- 添加截图或录屏展示变更效果 -->

## 检查清单
- [ ] 代码遵循项目的代码规范
- [ ] 已添加必要的文档和注释
- [ ] 已添加/更新相应的测试
- [ ] 所有测试通过
- [ ] 已更新相关文档（如有需要）
```

### PR 审查流程

1. **自动检查**
   - CI/CD 自动运行测试
   - 代码覆盖率检查
   - 代码规范检查

2. **人工审查**
   - 维护者会审查您的代码
   - 可能会提出修改建议
   - 请及时响应审查意见

3. **修改要求**
   - 根据反馈修改代码
   - 推送到同一分支
   - PR 会自动更新

4. **合并**
   - 审查通过后，维护者会合并 PR
   - 您的贡献将包含在下一个版本中

### 常见 PR 问题

| 问题 | 原因 | 解决方法 |
|------|------|---------|
| 测试失败 | 代码有 Bug 或测试不完整 | 查看失败日志，修复代码 |
| 代码覆盖率低 | 缺少测试 | 添加对应的单元测试 |
| 规范检查失败 | 代码格式不符合规范 | 运行 `black .` 格式化 |
| 文档不完整 | 缺少文档字符串 | 添加 Google 风格的 docstring |
| 冲突 | 与主分支有冲突 | 同步最新代码，解决冲突 |

---

## 🧪 测试指南

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定文件
pytest tests/test_runtime.py

# 运行特定测试
pytest tests/test_runtime.py::TestSkillRegistry::test_register_skill

# 生成覆盖率报告
pytest --cov=runtime --cov-report=html

# 只运行快速测试
pytest -m "not slow"

# 运行需要 API 的测试
pytest -m "requires_api"
```

### 编写测试

```python
import pytest
from runtime.registry import SkillRegistry


class TestSkillRegistry:
    """技能注册表测试类。"""

    @pytest.fixture
    def registry(self, tmp_path):
        """创建测试用的注册表。"""
        return SkillRegistry(skills_dir=str(tmp_path))

    def test_register_skill(self, registry):
        """测试注册技能。"""
        # Arrange
        skill = create_mock_skill()

        # Act
        registry.register(skill)

        # Assert
        assert registry.get_skill("test") == skill
```

---

## 🆘 获取帮助

### 查阅文档

- 📖 [项目结构](PROJECT_STRUCTURE.md)
- 🏗️ [系统架构](docs/ARCHITECTURE.md)
- 🚀 [部署指南](docs/DEPLOYMENT.md)
- 🧪 [测试指南](docs/TESTING.md)

### 提问

如果您有任何问题：

1. 先搜索 [Issues](https://gitee.com/cszfs/skill-tool/issues)
2. 如果没有找到答案，创建新 Issue
3. 使用 `question` 标签

### 联系方式

- 📧 Email: 948827486@qq.com
- 🌐 Gitee: https://gitee.com/cszfs/skill-tool

---

## 🎖️ 贡献者

感谢所有贡献者的付出！

<!-- 贡献者列表将通过 GitHub/Gitee 自动生成 -->

---

## 📄 许可证

通过贡献代码，您同意您的贡献将根据 [MIT License](LICENSE) 进行许可。

---

**再次感谢您的贡献！** 🎉

**最后更新**: 2026-03-04
