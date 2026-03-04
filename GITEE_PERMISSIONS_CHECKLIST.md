# Gitee 仓库设置清单

## 📋 发布前设置清单

### 1. 仓库基本设置 ⚙️

#### 访问路径
登录 Gitee → 进入您的仓库 → **设置** → **仓库管理**

#### 推荐设置

| 设置项 | 推荐值 | 说明 |
|--------|--------|------|
| **仓库介绍** | 使用下面的"简短介绍" | 300 字以内，突出核心价值 |
| **仓库语言** | Python | 帮助用户快速识别 |
| **开发分支** | dev-1.0 | 设置为默认分支 |
| **可见性** | 公开 | 如果要开源，选择公开 |

**简短介绍**（复制到仓库介绍）：
```
企业级技能运行时系统 - 基于大语言模型（LLM）的工具调用代理框架，提供技能管理、执行编排、多LLM支持等完整能力，快速构建智能AI应用。
```

---

### 2. 分支保护设置 🔒

#### 访问路径
**设置** → **分支管理** → **保护分支**

#### 保护 dev-1.0 分支

**强烈建议设置分支保护规则**：

```yaml
保护分支: dev-1.0
├── 推送规则:
│   ├── ✓ 只有白名单用户可以推送
│   ├── ✓ 禁止强制推送
│   └── ✓ 要求代码审查
│
├── 合并规则:
│   ├── ✓ 要求 Pull Request 审查
│   ├── ✓ 至少 1 人审查批准
│   ├── ✓ 自动删除合并后的分支
│   └── ✓ 要求通过状态检查（如果有 CI）
│
└── 白名单用户:
    └── cszfs（您自己）
```

**设置步骤**：
1. 点击"添加保护分支"
2. 选择分支：`dev-1.0`
3. 勾选：
   - ✅ 禁止强制推送
   - ✅ 需要Pull Request审查
   - ✅ 需要审查通过才能合并
4. 保存

---

### 3. 权限管理 👥

#### 访问路径
**设置** → **仓库成员** / **开发者**

#### 默认权限配置

| 用户类型 | 默认权限 | 说明 |
|---------|---------|------|
| **访客** | 只读 | 可以查看、克隆代码 |
| **开发者** | 读/写 | 可以推送代码（谨慎添加） |
| **管理员** | 完全控制 | 您自己 |

#### ⚠️ 重要提醒

**不要随意添加协作者！**

- ✅ **推荐做法**：让用户 Fork + Pull Request
- ⚠️ **谨慎操作**：添加为仓库协作者
- 🔴 **避免**：给陌生人写入权限

**Pull Request 模式**（推荐）：
```
用户 → Fork 仓库 → 修改代码 → 发起 Pull Request → 您审查 → 合并
```

---

### 4. Webhook 设置 🔔（可选）

#### 访问路径
**设置** → **WebHooks** → **添加 WebHook**

#### 用途
- CI/CD 自动构建
- 代码质量检查
- 自动通知

#### 示例配置（如果有 CI）

```yaml
URL: https://your-ci-server.com/webhook
Content Type: application/json
Secret: your-webhook-secret
Events:
  - Push events
  - Pull Request events
```

**注意**：刚开始可以不设置，等需要时再添加。

---

### 5. 标签管理 🏷️

#### 访问路径
仓库首页 → **标签**

#### 推荐添加的标签

```
编程语言：
- Python
- TypeScript
- JavaScript

框架和工具：
- FastAPI
- React
- Docker
- LLM
- AI

应用场景：
- Agent
- ChatBot
- Automation
- Enterprise
```

---

### 6. README 徽章 🎖️

#### 在 README.md 顶部添加

```markdown
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Gitee stars](https://gitee.com/cszfs/skill-tool/badge/star.svg)](https://gitee.com/cszfs/skill-tool/stargazers)
[![Gitee forks](https://gitee.com/cszfs/skill-tool/badge/fork.svg)](https://gitee.com/cszfs/skill-tool/members)
```

---

### 7. Issue 模板（可选）📝

#### 访问路径
**设置** → **Issue 模板**

#### 创建 Bug Report 模板

```markdown
### Bug 描述
简要描述遇到的问题

### 复现步骤
1. 步骤 1
2. 步骤 2
3. 步骤 3

### 预期行为
您期望发生什么

### 实际行为
实际发生了什么

### 环境信息
- Python 版本：
- 操作系统：
- 项目版本：

### 日志或截图
<!-- 请粘贴相关日志或截图 -->
```

---

### 8. 安全设置 🔐

#### 访问路径
**设置** → **安全设置**

#### 推荐配置

| 设置项 | 推荐值 | 说明 |
|--------|--------|------|
| **提交签名验证** | 启用 | 验证提交者身份 |
| **密钥扫描** | 启用 | 自动检测泄露的密钥 |
| **依赖检查** | 启用 | 检查依赖漏洞 |

---

### 9. 可见性设置 👁️

#### 公开 vs 私有

| 特性 | 公开仓库 | 私有仓库 |
|------|---------|---------|
| **访问权限** | 所有人可访问 | 只有授权用户 |
| **代码可见** | ✅ | ❌ 仅成员 |
| **Issue/PR** | 所有人可提交 | 仅成员 |
| **Star/Fork** | ✅ | ❌ |
| **SEO** | ✅ 可被搜索 | ❌ 不可搜索 |
| **适用场景** | 开源项目 | 私有项目 |

**当前建议**：如果要开源，选择**公开仓库**。

---

### 10. 许可证确认 📜

#### 检查 LICENSE 文件

确认仓库根目录有 `LICENSE` 文件：
- ✅ 已添加 MIT License
- ✅ 文件内容完整
- ✅ 年份正确（2026）

---

## ✅ 最终检查清单

发布前最后检查：

- [ ] 仓库介绍已填写
- [ ] 开发分支设置为 dev-1.0
- [ ] 分支保护规则已设置
- [ ] 默认权限为"访客"（只读）
- [ ] LICENSE 文件存在且正确
- [ ] README.md 有项目徽章
- [ ] 安全文档齐全（SECURITY.md 等）
- [ ] 没有敏感信息（.env、密钥等）
- [ ] 分支历史干净（无敏感提交）
- [ ] 贡献指南完善

---

## 🚀 发布步骤

### 1. 最后检查

```bash
# 确认当前分支
git branch

# 确认无未提交更改
git status

# 确认远程同步
git fetch origin
git status
```

### 2. 设置默认分支（重要！）

**方法1：Gitee 网页设置**
1. 访问：https://gitee.com/cszfs/skill-tool/settings/branches
2. 找到"默认分支"
3. 改为 `dev-1.0`
4. 保存

**方法2：通过 API**（如果有权限）
```bash
# Gitee API 设置默认分支
curl -X PUT "https://gitee.com/api/v5/repos/cszfs/skill-tool" \
  -d "default_branch=dev-1.0" \
  -H "Authorization: token YOUR_TOKEN"
```

### 3. 测试公开访问

1. 使用隐私模式/无痕浏览器
2. 访问：https://gitee.com/cszfs/skill-tool
3. 确认：
   - ✅ 可以查看代码
   - ✅ 可以克隆仓库
   - ✅ README 显示正常
   - ✅ 没有 .env 或敏感文件

### 4. 分享项目

准备好分享文案：

```
🚀 开源项目：Enterprise Skill Runtime

基于 LLM 的企业级技能运行时系统，快速构建智能 AI 应用！

✨ 核心特性：
- 🧩 智能技能管理和自动发现
- ⚙️ 强大的执行引擎和错误处理
- 🤖 支持 Claude、OpenAI、DeepSeek 等
- 🎯 智能编排和多步工具调用
- 💾 数据持久化和统计分析

🔗 项目地址：https://gitee.com/cszfs/skill-tool

欢迎 Star、Fork 和贡献！🎉
```

---

## 📞 发布后监控

发布后的前几天注意：

### 监控指标

- 📊 Star 数量增长
- 🔀 Fork 数量
- 📝 Issue 数量和质量
- 🔀 Pull Request 提交
- 👥 访问者统计

### 及时响应

- ⏰ Issue 回复时间：48 小时内
- ⏰ PR 审查时间：7 天内
- ⏰ 安全漏洞：立即处理

---

## 🎯 总结

### 当前状态

| 项目 | 状态 |
|------|------|
| **代码安全** | ✅ 已审计 |
| **文档完善** | ✅ 完整 |
| **开源协议** | ✅ MIT |
| **社区指南** | ✅ 完善 |
| **发布准备** | ✅ 就绪 |

### 可以安全发布！ 🎉

您的项目已经完全准备好发布到公网了！

**记住**：
- ✅ 代码不会被随意修改（Git 保护）
- ✅ 您有完全控制权（审批机制）
- ✅ 敏感信息已移除（安全审计）
- ✅ 有完整的社区文档

**现在就可以发布了！** 🚀

---

**最后更新**: 2026-03-04
**版本**: 1.0
