# 🏷️ 项目标签添加 - 完整操作指南

## 🎯 目标

为您的 Gitee 仓库添加项目标签，让项目更易发现、更专业。

---

## 📋 推荐添加的核心标签

| 标签 | 颜色 | 说明 |
|------|------|------|
| **Python** | 蓝色 | 主要开发语言 |
| **TypeScript** | 深蓝 | 前端语言 |
| **FastAPI** | 青色 | Web 框架 |
| **React** | 浅蓝 | 前端框架 |
| **AI** | 红色 | 人工智能 |
| **LLM** | 青绿 | 大语言模型 |
| **Claude** | 紫色 | Anthropic |
| **OpenAI** | 绿色 | GPT |
| **Agent** | 红色 | 智能代理 |
| **Automation** | 绿色 | 自动化 |
| **Docker** | 深蓝 | 容器化 |

**共 11 个核心标签**，涵盖最关键的技术和特性。

---

## 🚀 方法一：自动添加（推荐，2分钟）

### 步骤 1：获取 Gitee Token

1. **访问 Token 设置页面**
   ```
   https://gitee.com/settings/token
   ```

2. **生成新令牌**
   - 点击"生成新令牌"按钮
   - 令牌描述：填写 `skill-tool-labels`（或任意名称）
   - 权限选择：
     - ✅ `projects` - 访问项目信息
     - ✅ `repositories` - 仓库操作
   - 点击"提交"

3. **复制 Token**
   - ⚠️ **重要**：Token 只显示一次，立即复制
   - 格式类似：`a1b2c3d4e5f6g7h8i9j0`

### 步骤 2：运行自动添加脚本

**在终端中执行**：

```bash
# 1. 进入项目目录
cd /Users/lucifer/work/test/skill-tool

# 2. 设置 Token 环境变量（替换成你的 token）
export GITEE_TOKEN='你复制的token'

# 3. 运行脚本
./scripts/add-labels-quick.sh
```

### 步骤 3：验证结果

访问：https://gitee.com/cszfs/skill-tool

在仓库主页应该能看到彩色的标签：
```
[Python] [FastAPI] [AI] [LLM] [Claude] [Docker]
```

---

## 🖥️ 方法二：手动添加（10分钟）

### 步骤 1：访问标签管理页面

```
https://gitee.com/cszfs/skill-tool/settings/labels
```

### 步骤 2：逐个添加标签

点击"新建标签"，按以下格式填写：

#### 批次 1：编程语言

| 标签名称 | 颜色代码 | 操作 |
|---------|---------|------|
| Python | `#3572A5` | 新建并保存 |
| TypeScript | `#2b7489` | 新建并保存 |

#### 批次 2：框架

| 标签名称 | 颜色代码 | 操作 |
|---------|---------|------|
| FastAPI | `#009688` | 新建并保存 |
| React | `#61dafb` | 新建并保存 |

#### 批次 3：AI/ML

| 标签名称 | 颜色代码 | 操作 |
|---------|---------|------|
| AI | `#ff6b6b` | 新建并保存 |
| LLM | `#4ec9b0` | 新建并保存 |
| Claude | `#9b59b6` | 新建并保存 |
| OpenAI | `#10a37f` | 新建并保存 |

#### 批次 4：应用场景

| 标签名称 | 颜色代码 | 操作 |
|---------|---------|------|
| Agent | `#e74c3c` | 新建并保存 |
| Automation | `#2ecc71` | 新建并保存 |

#### 批次 5：工具

| 标签名称 | 颜色代码 | 操作 |
|---------|---------|------|
| Docker | `#2496ed` | 新建并保存 |

### 步骤 3：完成

返回仓库首页查看效果。

---

## 🔍 验证检查清单

添加完成后，确认：

- [ ] 仓库首页显示标签
- [ ] 标签颜色显示正常
- [ ] 至少有 10 个标签
- [ ] 标签包含：Python, FastAPI, AI, LLM

---

## ⚠️ 常见问题

### Q1: 脚本运行失败：Token 无效

**解决**：
1. 检查 Token 是否正确复制
2. Token 是否包含 `projects` 和 `repositories` 权限
3. 重新生成 Token

### Q2: 标签已存在

**正常**：说明之前添加过，无需重复添加

### Q3: 颜色显示不对

**解决**：在标签管理页面点击标签后的"编辑"按钮，修改颜色

---

## 📊 效果对比

### 添加前
```
No labels
```
看起来很空，不容易被发现

### 添加后
```
[Python] [FastAPI] [AI] [LLM] [Claude] [Docker]
```
- ✅ 专业形象
- ✅ 易于搜索
- ✅ 技术栈清晰

---

## 💡 额外建议

### 1. 定期更新标签

项目发展后，可以添加更多标签：
- `WebSocket` - 添加实时通信后
- `GraphQL` - 如果使用了
- `Kubernetes` - 如果添加了 K8s 支持

### 2. 删除无用标签

如果某个标签不再适用：
1. 访问：https://gitee.com/cszfs/skill-tool/settings/labels
2. 点击标签后的"删除"按钮

### 3. 标签颜色规范

建议使用这些颜色：
- 蓝色系：语言、框架
- 红色系：AI、核心特性
- 绿色系：工具、部署
- 紫色系：特定技术

---

## 🎯 快速命令参考

```bash
# 设置 Token
export GITEE_TOKEN='你的token'

# 运行脚本
./scripts/add-labels-quick.sh

# 或者使用完整脚本
./scripts/add-gitee-labels.sh
```

---

## 📞 需要帮助？

- 📧 Email: 948827486@qq.com
- 🌐 Gitee: https://gitee.com/cszfs/skill-tool
- 📋 Issues: [提交问题](https://gitee.com/cszfs/skill-tool/issues)

---

**最后更新**: 2026-03-04
**预计用时**: 2-10 分钟
