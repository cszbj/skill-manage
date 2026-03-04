# 项目结构重组方案

## 📊 当前问题分析

### 1. 文档文件过多（7个）
```
根目录：
├── ARCHITECTURE.md                 # 架构文档
├── DATABASE_STORAGE_DESIGN.md      # 数据库设计
├── DOCUMENTATION.md                # 主文档（综合）
├── COMPREHENSIVE_ANALYSIS_REPORT.md  # 分析报告
├── FIX_VERIFICATION_REPORT.md      # 修复报告
├── OPEN_SOURCE_PREPARATION_REPORT.md  # 开源准备报告
├── DOCKER_DEPLOYMENT.md            # Docker部署
├── TESTING_GUIDE.md                # 测试指南
└── README.md                       # 项目说明
```

**问题**：文档分散，难以查找，有重复内容

### 2. 根目录文件混乱
```
根目录：
├── __init__.py                     # 包入口（保留）
├── package.json                     # ❌ 前端依赖，应该在frontend/
├── package-lock.json                # ❌ 前端依赖，应该在frontend/
├── weather_report.js                # ❌ 测试文件，应删除
├── node_modules/                    # ❌ 应该删除或移到frontend/
├── run.sh                          # ✅ 保留
├── setup.sh                        # ✅ 保留
├── start.sh                        # ✅ 保留
├── status.sh                       # ✅ 保留
├── stop.sh                         # ✅ 保留
├── test_import_skill.sh            # ✅ 保留
└── skillctl                        # ✅ 保留
```

### 3. 空目录
```
docs/                              # ❌ 空目录，删除
```

## 🎯 推荐的新结构

```
skill-tool/
├── README.md                       # 项目主页
├── LICENSE                         # 许可证
├── .gitignore                      # Git忽略
├── .env.example                    # 环境变量示例
├── __init__.py                     # 包入口
├── requirements.txt                # 生产依赖
├── requirements-dev.txt            # 开发依赖
├── pytest.ini                      # 测试配置
├── Dockerfile                      # Docker配置
├── docker-compose.yml              # Docker Compose配置
│
├── docs/                           # 📁 所有文档
│   ├── ARCHITECTURE.md              # 架构文档
│   ├── DATABASE_DESIGN.md           # 数据库设计
│   ├── API.md                       # API文档
│   ├── DEPLOYMENT.md                # 部署文档（Docker + 传统）
│   ├── TESTING.md                   # 测试指南
│   └── reports/                     # 📁 各种报告
│       ├── 2024-03-04-comprehensive-analysis.md
│       ├── 2024-03-04-fix-verification.md
│       └── 2024-03-04-open-source-prep.md
│
├── bin/                            # 📁 可执行脚本
│   ├── run.sh
│   ├── setup.sh
│   ├── start.sh
│   ├── stop.sh
│   ├── status.sh
│   └── skillctl
│
├── tests/                          # 📁 测试
│   ├── conftest.py
│   ├── test_runtime/
│   ├── test_llm/
│   ├── test_agent/
│   └── test_skills/
│
├── scripts/                        # 📁 辅助脚本
│   ├── test.sh
│   ├── diagnose_skills.py
│   └── test_import_skill.sh
│
├── src/                            # 📁 源代码（可选重构）
│   ├── runtime/
│   ├── llm/
│   ├── agent/
│   ├── app/
│   └── skills/
│
├── frontend/                       # 📁 前端（不变）
│   ├── package.json
│   ├── package-lock.json
│   ├── src/
│   └── ...
│
├── skills/                         # 📁 技能（不变）
│   ├── weather/
│   ├── docx/
│   └── ...
│
└── data/                           # 📁 数据（运行时生成）
    └── skills.db
```

## 🔧 具体操作

### 步骤1：整理文档

```bash
# 创建docs目录
mkdir -p docs/reports

# 移动文档
mv ARCHITECTURE.md docs/
mv DATABASE_STORAGE_DESIGN.md docs/
mv DOCKER_DEPLOYMENT.md docs/DEPLOYMENT.md
mv TESTING_GUIDE.md docs/TESTING.md

# 移动报告（重命名带日期）
mv COMPREHENSIVE_ANALYSIS_REPORT.md docs/reports/$(date +%Y-%m-%d)-comprehensive-analysis.md
mv FIX_VERIFICATION_REPORT.md docs/reports/$(date +%Y-%m-%d)-fix-verification.md
mv OPEN_SOURCE_PREPARATION_REPORT.md docs/reports/$(date +%Y-%m-%d)-open-source-prep.md

# 删除重复的DOCUMENTATION.md（内容已整合到README）
# 或保留作为主文档
```

### 步骤2：清理根目录

```bash
# 删除空目录
rmdir docs/

# 删除测试文件
rm weather_report.js

# 删除根目录的node_modules和package文件（前端相关）
rm -rf node_modules/
rm package.json
rm package-lock.json
```

### 步骤3：整理脚本

```bash
# 创建bin目录
mkdir -p bin

# 移动可执行脚本
mv run.sh bin/
mv setup.sh bin/
mv start.sh bin/
mv stop.sh bin/
mv status.sh bin/
mv skillctl bin/

# 或者保留在根目录，但保持一致
```

### 步骤4：更新路径引用

需要更新以下文件中的路径：

1. **start.sh, stop.sh, status.sh** - 更新脚本路径
2. **README.md** - 更新文档路径
3. **.gitignore** - 确保正确配置

### 步骤5：创建目录说明文档

创建 `PROJECT_STRUCTURE.md` 说明目录结构。

## 📋 执行前检查清单

- [ ] 备份当前代码
- [ ] 确认Git状态干净
- [ ] 创建新分支进行重构
- [ ] 逐个步骤执行
- [ ] 测试每个更改
- [ ] 提交并推送

## ⚠️ 风险评估

| 风险 | 等级 | 缓解措施 |
|------|------|----------|
| 脚本路径失效 | 🟡 中 | 更新所有路径引用 |
| 导入路径失效 | 🟡 中 | 更新sys.path设置 |
| 文档链接失效 | 🟢 低 | 使用相对路径 |
| Git历史混乱 | 🟢 低 | 使用git mv |

## 💡 建议

### 选项A：最小改动（推荐）
- 只整理文档到docs/目录
- 删除无用文件
- 保持其他不变

### 选项B：中等改动
- 整理文档
- 创建bin/目录
- 删除无用文件

### 选项C：完全重构（长期）
- 按照新结构完全重组
- 将src/重命名为源代码
- 需要大量测试

## 🎯 我的推荐

**采用选项A（最小改动）**：
1. 整理文档到 `docs/` 目录
2. 删除无用文件（weather_report.js, 空docs/）
3. 删除根目录的 node_modules
4. 保持其他不变
5. 创建 `PROJECT_STRUCTURE.md` 说明结构

这样可以：
- ✅ 清理根目录
- ✅ 文档更有条理
- ✅ 风险最小
- ✅ 易于回滚
