# Gitee 项目标签添加指南

## 📋 推荐的项目标签

| 分类 | 标签 | 说明 | 颜色 |
|------|------|------|------|
| **编程语言** | Python | 主要开发语言 | 蓝色 |
| | TypeScript | 前端语言 | 深蓝 |
| | JavaScript | 前端脚本 | 黄色 |
| **框架** | FastAPI | Web 框架 | 青色 |
| | React | 前端框架 | 浅蓝 |
| | Vite | 构建工具 | 紫色 |
| **AI/ML** | AI | 人工智能 | 红色 |
| | LLM | 大语言模型 | 青绿 |
| | Claude | Anthropic | 紫色 |
| | OpenAI | GPT | 绿色 |
| | DeepSeek | 深度求索 | 青绿 |
| **应用场景** | Agent | 智能代理 | 红色 |
| | ChatBot | 聊天机器人 | 蓝色 |
| | Automation | 自动化 | 绿色 |
| | Enterprise | 企业应用 | 深灰 |
| **工具** | Docker | 容器化 | 深蓝 |
| | REST-API | API 接口 | 橙色 |
| | WebSocket | 实时通信 | 深青 |
| | SQLite | 数据库 | 深蓝 |

---

## 🚀 方法一：使用自动脚本（推荐）

### 步骤 1：获取 Gitee Access Token

1. 访问：https://gitee.com/settings/token
2. 点击"生成新令牌"
3. 勾选权限：
   - ✅ `projects` - 访问项目信息
   - ✅ `repositories` - 仓库操作
4. 点击"提交"
5. **重要**：复制生成的 token（只显示一次）

### 步骤 2：运行脚本

```bash
# 设置 Token 环境变量
export GITEE_TOKEN='你刚才复制的token'

# 运行脚本
./scripts/add-gitee-labels.sh
```

脚本会自动添加所有推荐标签。

### 步骤 3：验证

访问：https://gitee.com/cszfs/skill-tool/labels

确认所有标签都已添加。

---

## 🖥️ 方法二：手动添加（无需脚本）

### 步骤 1：访问标签管理页面

访问：https://gitee.com/cszfs/skill-tool/settings/labels

### 步骤 2：逐个添加标签

点击"新建标签"，填写以下信息：

#### 编程语言类

| 标签名称 | 颜色代码 |
|---------|---------|
| Python | `#3572A5` |
| TypeScript | `#2b7489` |
| JavaScript | `#f1e05a` |

#### 框架类

| 标签名称 | 颜色代码 |
|---------|---------|
| FastAPI | `#009688` |
| React | `#61dafb` |
| Vite | `#646cff` |

#### AI/ML 类

| 标签名称 | 颜色代码 |
|---------|---------|
| AI | `#ff6b6b` |
| LLM | `#4ec9b0` |
| Claude | `#9b59b6` |
| OpenAI | `#10a37f` |
| DeepSeek | `#00d4aa` |

#### 应用场景类

| 标签名称 | 颜色代码 |
|---------|---------|
| Agent | `#e74c3c` |
| ChatBot | `#3498db` |
| Automation | `#2ecc71` |
| Enterprise | `#34495e` |

#### 工具类

| 标签名称 | 颜色代码 |
|---------|---------|
| Docker | `#2496ed` |
| REST-API | `#27ae60` |
| WebSocket | `#01a9d4` |
| SQLite | `#003b57` |

### 步骤 3：保存

每个标签填写完后，点击"确定"保存。

---

## ✅ 添加完成后的效果

### 1. 仓库页面会显示标签

在仓库首页，标签会显示在项目描述下方：

```
企业级技能运行时系统 - 基于大语言模型的工具调用代理框架

[Python] [FastAPI] [AI] [LLM] [Claude] [Docker]
```

### 2. 更容易被搜索到

用户搜索这些标签时，您的仓库会出现在结果中：
- 搜索 "Python + AI"
- 搜索 "LLM + FastAPI"
- 搜索 "Claude + Agent"

### 3. 更专业的形象

清晰的标签让项目看起来更专业、更规范。

---

## 🎯 推荐添加顺序

如果时间有限，建议优先添加这些核心标签：

```
第一批（必需）：
✅ Python
✅ FastAPI
✅ AI
✅ LLM
✅ Agent

第二批（推荐）：
✅ React
✅ TypeScript
✅ Docker
✅ Claude
✅ OpenAI

第三批（可选）：
✅ WebSocket
✅ SQLite
✅ ChatBot
✅ Automation
✅ Enterprise
```

---

## 🔧 常见问题

### Q1: Token 失效了怎么办？

重新生成一个新的 Token：
1. 访问：https://gitee.com/settings/token
2. 删除旧的 token
3. 生成新的 token
4. 更新环境变量

### Q2: 脚本运行失败怎么办？

检查：
1. Token 是否正确设置：`echo $GITEE_TOKEN`
2. 网络连接是否正常
3. 是否有足够的权限（projects, repositories）

或者使用手动添加方法。

### Q3: 标签可以修改或删除吗？

可以：
- **修改**：访问标签管理页面，点击标签后面的编辑按钮
- **删除**：访问标签管理页面，点击标签后面的删除按钮

### Q4: 可以添加自定义标签吗？

可以！根据您的项目特点添加任何相关标签。

---

## 📞 需要帮助？

如果遇到问题：
- 📧 Email: 948827486@qq.com
- 🌐 Gitee: https://gitee.com/cszfs/skill-tool
- 📋 Issues: [提交问题](https://gitee.com/cszfs/skill-tool/issues)

---

**最后更新**: 2026-03-04
