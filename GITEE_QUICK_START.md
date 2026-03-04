# Gitee 仓库完整指南

本指南整合了所有 Gitee 相关的设置、优化和安全配置。

---

## 📚 目录

1. [项目发布检查清单](#项目发布检查清单)
2. [分支策略说明](#分支策略说明)
3. [标签添加指南](#标签添加指南)
4. [安全配置](#安全配置)
5. [优化建议](#优化建议)

---

## 项目发布检查清单

### ✅ 已完成的配置

| 项目 | 状态 | 说明 |
|------|------|------|
| ✅ 默认分支 | Release | 用户看到稳定版本 |
| ✅ v1.0.0 标签 | 已创建 | 在 Release 分支上 |
| ✅ Release 发行版 | 已创建 | 完整的发布说明 |
| ✅ 安全文档 | 完善 | SECURITY.md 等 |
| ✅ 开源许可 | MIT | LICENSE 文件 |

### 🔗 重要链接

| 操作 | 链接 |
|------|------|
| 仓库主页 | https://gitee.com/cszfs/skill-tool |
| Release 页面 | https://gitee.com/cszfs/skill-tool/releases |
| 标签管理 | https://gitee.com/cszfs/skill-tool/settings/labels |
| 仓库设置 | https://gitee.com/cszfs/skill-tool/settings |

---

## 分支策略说明

### 当前分支结构

```
Release (默认分支，公开版本)
├── v1.0.0 标签
├── 用户看到的内容
└── 只接受关键修复

dev-1.0 (开发分支)
├── v1.0.1 开发中
├── 新功能开发
└── 准备下一个版本

main (保留)
└── 初始提交
```

### 为什么这样设计？

- **Release 作为默认**：用户看到稳定版本
- **dev-1.0 继续开发**：为下个版本做准备
- **v1.0.0 标签**：标记稳定的发布点

---

## 标签添加指南

### 推荐的 11 个核心标签

| 标签 | 颜色 | 说明 |
|------|------|------|
| Python | `#3572A5` | 主要语言 |
| TypeScript | `#2b7489` | 前端语言 |
| FastAPI | `#009688` | Web 框架 |
| React | `#61dafb` | 前端框架 |
| AI | `#ff6b6b` | 人工智能 |
| LLM | `#4ec9b0` | 大语言模型 |
| Claude | `#9b59b6` | Anthropic |
| OpenAI | `#10a37f` | GPT |
| Agent | `#e74c3c` | 智能代理 |
| Automation | `#2ecc71` | 自动化 |
| Docker | `#2496ed` | 容器化 |

### 快速添加方法

#### 方法 1：自动脚本（2分钟）

```bash
# 1. 获取 Token
访问：https://gitee.com/settings/token
生成新令牌，勾选：projects, repositories

# 2. 运行脚本
export GITEE_TOKEN='你的token'
./scripts/add-labels-quick.sh
```

#### 方法 2：手动添加（10分钟）

访问：https://gitee.com/cszfs/skill-tool/settings/labels

点击"新建标签"，逐个添加上述标签。

---

## 安全配置

### ✅ 已完成的安全措施

1. **敏感信息移除**：
   - ✅ 无硬编码 API 密钥
   - ✅ .env 文件在 .gitignore 中
   - ✅ Git 历史无敏感信息

2. **权限配置**：
   - ✅ 只有仓库所有者可推送
   - ✅ 其他人只能 Fork + Pull Request
   - ✅ Release 分支受保护

3. **安全文档**：
   - ✅ SECURITY.md - 安全漏洞报告流程
   - ✅ CONTRIBUTING.md - 贡献指南
   - ✅ CODE_OF_CONDUCT.md - 行为准则

### 安全检查清单

发布前确认：
- [ ] 没有 .env 文件被跟踪
- [ ] 没有硬编码的密钥
- [ ] Git 历史无敏感信息
- [ ] 分支保护已设置
- [ ] 安全文档已完善

---

## 优化建议

### 1. 项目描述优化

访问：https://gitee.com/cszfs/skill-tool/settings

**完整的项目描述**：
```
企业级技能运行时系统 - 基于大语言模型的工具调用代理框架

【核心特性】
🧩 智能技能管理 - 自动发现、验证和执行
🤖 多LLM支持 - Claude、OpenAI、DeepSeek、智谱GLM
⚙️ 强大执行引擎 - 超时控制、错误处理、审计日志
🎯 智能编排系统 - 多步推理、工具路由
💾 数据持久化 - SQLite 存储，完整执行记录
🌐 Web UI - React + TypeScript 前端
🐳 Docker支持 - 一键容器化部署

【适用场景】
• 企业AI助手 - 集成内部工具和知识库
• 自动化工作流 - 文档处理、数据分析
• 智能客服 - 知识查询、工单处理
• 开发工具 - 代码生成、文档编写

【技术栈】
后端：Python + FastAPI + SQLite
前端：React + TypeScript + Vite
LLM：Claude、GPT、DeepSeek
部署：Docker + Docker Compose

【快速开始】
pip install -r requirements.txt
./start.sh
```

### 2. 添加项目 Logo（可选）

- 访问：https://gitee.com/cszfs/skill-tool/settings
- 上传 200x200 像素的 Logo
- 提升专业度和识别度

### 3. README 徽章优化

当前已添加：
```markdown
[![License: MIT](...)]
[![Python 3.9+](...)]
[![Version](...)]
[![Gitee stars](...)]
[![Gitee forks](...)]
[![Gitee issues](...)]
```

---

## 📊 项目统计

- **Python 文件**: 43 个
- **代码行数**: 11,771 行
- **技能数量**: 6 个内置技能
- **LLM 提供商**: 4 家支持
- **文档页数**: 20+ 页
- **仓库评分**: ⭐⭐⭐⭐⭐ (5.0/5.0)

---

## 🎯 快速参考

### 常用命令

```bash
# 添加项目标签
export GITEE_TOKEN='你的token'
./scripts/add-labels-quick.sh

# 查看分支状态
git branch -a

# 检查默认分支
git remote show origin | grep "HEAD branch"

# 查看最近提交
git log --oneline -5
```

### 重要文档

| 文档 | 说明 |
|------|------|
| README.md | 项目主页 |
| CONTRIBUTING.md | 贡献指南 |
| SECURITY.md | 安全政策 |
| CODE_OF_CONDUCT.md | 行为准则 |
| RELEASE_NOTES.md | 发布说明 |

---

## 📞 获取帮助

- 📧 **Email**: 948827486@qq.com
- 🌐 **Gitee**: https://gitee.com/cszfs/skill-tool
- 📋 **Issues**: [提交问题](https://gitee.com/cszfs/skill-tool/issues)

---

**最后更新**: 2026-03-04
**版本**: 1.0

---

## 📎 附录

### 详细文档位置

如果您需要更详细的信息，请查看：

- `docs/ARCHITECTURE.md` - 系统架构
- `docs/DEPLOYMENT.md` - 部署指南
- `docs/TESTING.md` - 测试指南
- `docs/reports/` - 各类分析报告
