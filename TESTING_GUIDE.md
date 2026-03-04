# 测试指南

## 快速开始

### 运行所有测试

```bash
# 使用测试脚本
./scripts/test.sh

# 或直接使用pytest
python3 -m pytest tests/ -v
```

### 运行特定测试

```bash
# 运行特定模块的测试
python3 -m pytest tests/test_runtime/ -v

# 运行特定文件
python3 -m pytest tests/test_runtime/test_registry.py -v

# 运行特定测试函数
python3 -m pytest tests/test_runtime/test_registry.py::TestSkillRegistry::test_list_skills -v
```

## 测试分类

### 按标记运行

```bash
# 只运行单元测试
python3 -m pytest tests/ -m unit -v

# 只运行集成测试
python3 -m pytest tests/ -m integration -v

# 跳过需要API密钥的测试
python3 -m pytest tests/ -m "not requires_api" -v

# 跳过需要网络的测试
python3 -m pytest tests/ -m "not requires_network" -v
```

### 可用标记

- `unit`: 单元测试（快速，无外部依赖）
- `integration`: 集成测试（较慢，可能需要外部服务）
- `slow`: 慢速测试（运行时间较长）
- `requires_api`: 需要API密钥的测试
- `requires_network`: 需要网络访问的测试

## 覆盖率报告

### 生成覆盖率报告

```bash
# 生成HTML覆盖率报告
python3 -m pytest tests/ --cov=. --cov-report=html

# 在浏览器中查看
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

### 查看终端覆盖率

```bash
python3 -m pytest tests/ --cov=. --cov-report=term-missing
```

### 覆盖率目标

项目目标覆盖率：
- **最低要求**: 60%
- **推荐**: 80%
- **理想**: 90%

## 编写测试

### 测试文件结构

```
tests/
├── conftest.py              # 共享fixtures
├── test_runtime/            # Runtime模块测试
│   ├── __init__.py
│   ├── test_registry.py
│   ├── test_executor.py
│   └── test_validator.py
├── test_llm/                # LLM模块测试
│   ├── __init__.py
│   └── test_adapters.py
└── test_skills/             # 技能测试
    ├── __init__.py
    └── test_weather.py
```

### 测试用例示例

```python
"""示例测试用例。"""
import pytest
from runtime import SkillRegistry

class TestSkillRegistry:
    """测试SkillRegistry"""

    @pytest.mark.asyncio
    async def test_registry_init(self, mock_registry):
        """测试注册表初始化"""
        assert mock_registry is not None

    @pytest.mark.unit
    def test_something(self):
        """简单的单元测试"""
        assert True

    @pytest.mark.requires_api_key
    @pytest.mark.asyncio
    async def test_with_api(self):
        """需要API密钥的测试"""
        pass
```

### 使用Fixtures

```python
def test_with_fixture(temp_dir):
    """使用临时目录fixture"""
    # temp_dir 是一个Path对象
    test_file = temp_dir / "test.txt"
    test_file.write_text("test")
    assert test_file.exists()

@pytest.mark.asyncio
async def test_with_mock_registry(mock_registry):
    """使用模拟注册表fixture"""
    skills = mock_registry.list_skills()
    assert len(skills) > 0
```

## 持续集成

### 在CI中运行测试

```bash
# 设置环境变量
export ANTHROPIC_API_KEY=$CI_API_KEY

# 运行测试
python3 -m pytest tests/ -v --cov=. --cov-report=xml

# 上传覆盖率报告
# (根据CI平台配置)
```

### GitHub Actions示例

```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements-dev.txt
      - name: Run tests
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          pytest tests/ -v --cov=. --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## 调试测试

### 查看详细输出

```bash
# 显示print输出
python3 -m pytest tests/ -v -s

# 显示更长的traceback
python3 -m pytest tests/ -v --tb=long

# 在第一个失败时停止
python3 -m pytest tests/ -v -x
```

### 使用pdb调试

```bash
# 在失败时进入pdb
python3 -m pytest tests/ --pdb

# 在开始时就进入pdb
python3 -m pytest tests/ --trace
```

## 最佳实践

1. **测试命名**: 使用描述性的测试名称
   ```python
   def test_registry_returns_correct_skill_when_skill_exists():
       """好：清晰的测试名称"""
       pass

   def test_registry_1():
       """不好：不清晰的测试名称"""
       pass
   ```

2. **一个测试一个断言**: 保持测试简单
   ```python
   # 好
   def test_skill_name():
       assert skill.name == "weather"

   def test_skill_version():
       assert skill.version == "1.0.0"

   # 不好
   def test_skill():
       assert skill.name == "weather"
       assert skill.version == "1.0.0"
       assert skill.enabled is True
   ```

3. **使用fixtures**: 复用测试代码
   ```python
   @pytest.fixture
   def test_skill():
       return Skill(name="test", version="1.0.0")

   def test_with_fixture(test_skill):
       assert test_skill.name == "test"
   ```

4. **标记测试**: 使用标记组织测试
   ```python
   @pytest.mark.unit
   def test_unit_test():
       pass

   @pytest.mark.integration
   @pytest.mark.slow
   def test_slow_integration():
       pass
   ```

## 常见问题

### 导入错误

如果遇到导入错误，确保：
1. 在 `tests/conftest.py` 中添加了路径
2. 测试目录有 `__init__.py` 文件

### 异步测试

使用 `@pytest.mark.asyncio` 标记异步测试：
```python
@pytest.mark.asyncio
async def test_async_function():
    result = await async_function()
    assert result is not None
```

### 跳过测试

```python
@pytest.mark.skip("暂时跳过")
def test_something():
    pass

@pytest.mark.skipif(os.getenv("CI") == "true", reason="CI中跳过")
def test_local_only():
    pass
```

## 参考资源

- [pytest文档](https://docs.pytest.org/)
- [pytest-asyncio文档](https://pytest-asyncio.readthedocs.io/)
- [pytest-cov文档](https://pytest-cov.readthedocs.io/)
