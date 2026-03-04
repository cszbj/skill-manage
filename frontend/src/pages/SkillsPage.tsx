import * as React from "react";
import { Link } from "react-router-dom";
import type { SkillMetadata, ClaudeSkillInfo } from "../lib/types";
import { createSkill, importSkill, disableSkill, enableSkill, listSkills, loadSkill, reloadSkill, unloadSkill, deleteSkill, listClaudeSkills, uploadSkill } from "../lib/api";
import { Badge, Button, Callout, Card, Field, Input, Modal, Select, Textarea } from "../components/ui";
import { cn } from "../lib/utils";

type Action = "activate" | "deactivate" | "reload" | "delete";

export function SkillsPage() {
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [skills, setSkills] = React.useState<SkillMetadata[]>([]);
  const [q, setQ] = React.useState("");
  const [loadedOnly, setLoadedOnly] = React.useState(false);
  const [enabledOnly, setEnabledOnly] = React.useState(false);
  const [busy, setBusy] = React.useState<Record<string, Action | null>>({});
  const [categoryFilter, setCategoryFilter] = React.useState<"all" | "A" | "B" | "C">("all");
  const [usableOnly, setUsableOnly] = React.useState(false);

  // 展开更多操作的菜单
  const [expandedMenu, setExpandedMenu] = React.useState<string | null>(null);

  // 创建技能相关状态
  const [createModalOpen, setCreateModalOpen] = React.useState(false);
  const [createLoading, setCreateLoading] = React.useState(false);
  const [createForm, setCreateForm] = React.useState({
    name: "",
    version: "1.0.0",
    description: "",
    author: "",
    timeout: 30,
    license: "Proprietary",
    parameters: [] as Array<{
      name: string;
      type: string;
      required: boolean;
      description: string;
      default?: string;
      enum?: string[];
    }>,
    permissions: [] as Array<{
      resource: string;
      actions: string[];
    }>,
    documentation: ""
  });

  // 导入技能相关状态
  const [importModalOpen, setImportModalOpen] = React.useState(false);
  const [importLoading, setImportLoading] = React.useState(false);
  const [importForm, setImportForm] = React.useState({
    sourcePath: "",
    newName: ""
  });
  const [claudeSkills, setClaudeSkills] = React.useState<ClaudeSkillInfo[] | null>(null);
  const [claudeRoot, setClaudeRoot] = React.useState<string | null>(null);
  const [claudeLoading, setClaudeLoading] = React.useState(false);
  const [claudeError, setClaudeError] = React.useState<string | null>(null);

  // 上传技能相关状态
  const [uploadModalOpen, setUploadModalOpen] = React.useState(false);
  const [uploadLoading, setUploadLoading] = React.useState(false);
  const [uploadFile, setUploadFile] = React.useState<File | null>(null);
  const [uploadNewName, setUploadNewName] = React.useState("");

  // 删除技能相关状态
  const [deleteModalOpen, setDeleteModalOpen] = React.useState(false);
  const [skillToDelete, setSkillToDelete] = React.useState<SkillMetadata | null>(null);

  async function loadClaudeSkills() {
    setClaudeLoading(true);
    setClaudeError(null);
    try {
      const res = await listClaudeSkills();
      setClaudeSkills(res.skills);
      setClaudeRoot(res.root);
    } catch (e: any) {
      setClaudeError(e?.message ?? String(e));
      setClaudeSkills(null);
    } finally {
      setClaudeLoading(false);
    }
  }

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const res = await listSkills({ loaded_only: loadedOnly, enabled_only: enabledOnly });
      setSkills(res.skills);
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  }

  React.useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadedOnly, enabledOnly]);

  // 点击外部关闭菜单
  React.useEffect(() => {
    const handleClick = () => setExpandedMenu(null);
    if (expandedMenu) {
      document.addEventListener('click', handleClick);
      return () => document.removeEventListener('click', handleClick);
    }
  }, [expandedMenu]);

  const filtered = skills
    .filter((s) => {
      const query = q.trim().toLowerCase();
      if (query) {
        const desc = (s.description || "").toLowerCase();
        const noteZh = (s.note_zh || "").toLowerCase();
        const hitName = s.name.toLowerCase().includes(query);
        const hitDesc = desc.includes(query) || noteZh.includes(query);
        if (!hitName && !hitDesc) return false;
      }

      // 分类过滤（A/B/C）
      const rawCat = (s.category || "").toUpperCase();
      const effectiveCat =
        rawCat === "A" || rawCat === "B" || rawCat === "C"
          ? rawCat
          : s.is_usable === false || s.format === "claude-code"
          ? "C"
          : "A";
      if (categoryFilter !== "all" && effectiveCat !== categoryFilter) return false;

      // 仅显示“可用”技能
      if (usableOnly && (s.is_usable === false || s.format === "claude-code")) return false;

      return true;
    })
    .sort((a, b) => {
      // 默认排序：Type(A/B/C) -> enabled desc -> loaded desc -> name
      const catOrder = (s: SkillMetadata) => {
        const raw = (s.category || "").toUpperCase();
        const eff =
          raw === "A" || raw === "B" || raw === "C"
            ? raw
            : s.is_usable === false || s.format === "claude-code"
            ? "C"
            : "A";
        if (eff === "A") return 0;
        if (eff === "B") return 1;
        return 2;
      };
      const ca = catOrder(a);
      const cb = catOrder(b);
      if (ca !== cb) return ca - cb;

      // 启用的排在前面
      const ea = a.enabled ? 0 : 1;
      const eb = b.enabled ? 0 : 1;
      if (ea !== eb) return ea - eb;

      // 加载的排在前面
      const la = a.loaded ? 0 : 1;
      const lb = b.loaded ? 0 : 1;
      if (la !== lb) return la - lb;

      return a.name.localeCompare(b.name);
    });

  // 按 A/B/C 分组
  const typeA: SkillMetadata[] = [];
  const typeB: SkillMetadata[] = [];
  const typeC: SkillMetadata[] = [];

  for (const s of filtered) {
    const rawCat = (s.category || "").toUpperCase();
    let cat: "A" | "B" | "C";

    if (!rawCat) {
      if (s.is_usable === false || s.format === "claude-code") {
        cat = "C";
      } else {
        cat = "A";
      }
    } else if (rawCat === "B" || rawCat === "C") {
      cat = rawCat as "B" | "C";
    } else {
      cat = "A";
    }

    if (cat === "A") typeA.push(s);
    else if (cat === "B") typeB.push(s);
    else typeC.push(s);
  }

  const allGroups: Array<{ label: string; desc: string; items: SkillMetadata[]; id: "A" | "B" | "C" }> = [
    { id: "A", label: "Type A - 可直接使用", desc: "已验证可用，Agent 可直接调用", items: typeA },
    { id: "B", label: "Type B - 需简单配置", desc: "有执行骨架，通常依赖外部环境", items: typeB },
    { id: "C", label: "Type C - 文档/占位", desc: "主要为文档或无法直接调用", items: typeC }
  ];

  // 综合状态计算
  function getSkillStatus(s: SkillMetadata) {
    const rawCat = (s.category || "").toUpperCase();
    const effectiveCat = rawCat === "A" || rawCat === "B" || rawCat === "C" ? rawCat : (s.is_usable === false || s.format === "claude-code" ? "C" : "A");

    let status: "active" | "ready" | "stopped" | "error" = "stopped";
    let statusText = "已停用";
    let statusTone: "ok" | "warn" | "danger" | "neutral" = "neutral";

    if (s.enabled && s.loaded) {
      status = "active";
      statusText = "运行中";
      statusTone = "ok";
    } else if (s.loaded && !s.enabled) {
      status = "ready";
      statusText = "已加载"; // 加载了但被禁用
      statusTone = "warn";
    } else {
      status = "stopped";
      statusText = "未启动";
      statusTone = "neutral";
    }

    if (s.is_usable === false || s.format === "claude-code") {
      status = "error";
      statusText = "不可用";
      statusTone = "danger";
    }

    return { status, statusText, statusTone, effectiveCat };
  }

  function renderSkillRow(s: SkillMetadata) {
    const { status, statusText, statusTone, effectiveCat } = getSkillStatus(s);
    const isBusy = !!busy[s.name];

    // 阻止菜单点击传播
    const handleMenuClick = (e: React.MouseEvent) => {
      e.stopPropagation();
      e.preventDefault();
      setExpandedMenu(expandedMenu === s.name ? null : s.name);
    };

    return (
      <tr key={s.name} className={isBusy ? "muted" : ""}>
        <td>
          <Link className="mono" to={`/skills/${encodeURIComponent(s.name)}`} style={{ fontWeight: 600 }}>
            {s.name}
          </Link>
          <div className="subtle mono" style={{ fontSize: 11, marginTop: 2 }}>v{s.version}</div>
        </td>
        <td className="muted">
          {s.note_zh ? (
            <>
              {s.note_zh}
              <div className="subtle" style={{ fontSize: 11, marginTop: 2 }}>
                {s.description}
              </div>
            </>
          ) : (
            s.description || <span className="muted">(无描述)</span>
          )}
        </td>
        <td>
          <div className="row" style={{ gap: 6, alignItems: "center" }}>
            {/* 状态主 badge */}
            <Badge tone={statusTone}>{statusText}</Badge>
            
            {/* 类型 badge */}
            <Badge tone={effectiveCat === "A" ? "ok" : effectiveCat === "B" ? "warn" : "danger"}>
              {effectiveCat === "A" ? "A" : effectiveCat === "B" ? "B" : "C"}
            </Badge>
          </div>
          {/* 如果有详细错误或说明，在这里展示 */}
          {status === "error" && (
            <div className="subtle" style={{ fontSize: 11, marginTop: 4 }}>
              技能无法直接调用
            </div>
          )}
        </td>
        <td>
          <div className="grid" style={{ gap: 4 }}>
             {/* 来源信息 (可选展示) */}
            {s.source_type && (
              <div className="subtle" style={{ fontSize: 11 }}>
                来源: {s.source_type}
              </div>
            )}
          </div>
        </td>
        <td>
          <div className="row" style={{ justifyContent: "flex-end", gap: 8 }}>
            {/* 主操作按钮 */}
            {status === "active" ? (
              <Button 
                size="sm" 
                variant="danger" 
                disabled={isBusy} 
                onClick={() => runAction(s, "deactivate")}
              >
                {isBusy ? "处理中..." : "停用"}
              </Button>
            ) : status === "ready" ? (
               // 对于"已加载但禁用"的状态，给一个明确的"启用"按钮
              <Button 
                size="sm" 
                variant="primary" 
                disabled={isBusy} 
                onClick={() => runAction(s, "activate")}
              >
                {isBusy ? "处理中..." : "启用"}
              </Button>
            ) : (
              <Button 
                size="sm" 
                variant="primary" 
                disabled={isBusy} 
                onClick={() => runAction(s, "activate")}
              >
                {isBusy ? "处理中..." : "启用"}
              </Button>
            )}

            {/* 更多操作菜单 */}
            <div style={{ position: "relative" }}>
              <Button 
                size="sm" 
                variant="default"
                onClick={handleMenuClick}
                disabled={isBusy}
                style={{ minWidth: 32, padding: "4px 8px" }}
              >
                ⋮
              </Button>
              
              {expandedMenu === s.name && (
                <div 
                  style={{
                    position: "absolute",
                    right: 0,
                    top: "100%",
                    marginTop: 4,
                    background: "var(--bg-card)",
                    border: "1px solid var(--border)",
                    borderRadius: 4,
                    boxShadow: "0 4px 12px rgba(0,0,0,0.15)",
                    zIndex: 50,
                    minWidth: 120,
                    overflow: "hidden"
                  }}
                  onClick={(e) => e.stopPropagation()}
                >
                  <button
                    className="dropdown-item"
                    onClick={() => { runAction(s, "reload"); setExpandedMenu(null); }}
                    disabled={isBusy}
                  >
                    重新加载
                  </button>
                  <div style={{ height: 1, background: "var(--border)", margin: "4px 0" }} />
                  <button
                    className="dropdown-item danger"
                    onClick={() => { runAction(s, "delete"); setExpandedMenu(null); }}
                    disabled={isBusy}
                  >
                    删除技能
                  </button>
                </div>
              )}
            </div>
          </div>
        </td>
      </tr>
    );
  }

  async function runAction(skill: SkillMetadata, action: Action) {
    setBusy((m) => ({ ...m, [skill.name]: action }));
    setError(null);
    try {
      if (action === "activate") {
        // 复合操作：加载并启用
        // 1. 如果未加载，先加载
        if (!skill.loaded) {
          await loadSkill(skill.name);
        }
        // 2. 确保启用
        await enableSkill(skill.name);
      } else if (action === "deactivate") {
        // 复合操作：禁用并卸载
        // 1. 先禁用
        await disableSkill(skill.name);
        // 2. 再卸载
        if (skill.loaded) {
          await unloadSkill(skill.name);
        }
      } else if (action === "reload") {
        await reloadSkill(skill.name);
      } else if (action === "delete") {
        setSkillToDelete(skill);
        setDeleteModalOpen(true);
        setBusy((m) => ({ ...m, [skill.name]: null }));
        return;
      }
      await refresh();
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      if (action !== "delete") {
        setBusy((m) => ({ ...m, [skill.name]: null }));
      }
    }
  }

  async function handleDeleteSkill() {
    if (!skillToDelete) return;

    const skillName = skillToDelete.name;
    setBusy((m) => ({ ...m, [skillName]: "delete" as Action }));
    setError(null);
    try {
      await deleteSkill(skillName);
      setDeleteModalOpen(false);
      setSkillToDelete(null);
      await refresh();
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setBusy((m) => ({ ...m, [skillName]: null }));
    }
  }

  async function handleCreateSkill() {
    if (!createForm.name.trim()) {
      setError("Skill name is required");
      return;
    }
    if (!createForm.description.trim()) {
      setError("Description is required");
      return;
    }

    setCreateLoading(true);
    setError(null);
    try {
      await createSkill(createForm);
      setCreateModalOpen(false);
      setCreateForm({
        name: "",
        version: "1.0.0",
        description: "",
        author: "",
        timeout: 30,
        license: "Proprietary",
        parameters: [],
        permissions: [],
        documentation: ""
      });
      await refresh();
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setCreateLoading(false);
    }
  }

  async function handleImportSkill() {
    if (!importForm.sourcePath.trim()) {
      setError("Source directory path or URL is required");
      return;
    }

    setImportLoading(true);
    setError(null);
    try {
      const lines = importForm.sourcePath
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter(Boolean);

      if (lines.length === 0) {
        setError("Please provide at least one source path or URL");
        return;
      }

      for (const line of lines) {
        await importSkill({
          source_path: line,
          new_name: lines.length === 1 ? importForm.newName.trim() || undefined : undefined
        });
      }
      setImportModalOpen(false);
      setImportForm({
        sourcePath: "",
        newName: ""
      });
      await refresh();
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setImportLoading(false);
    }
  }

  async function handleUploadSkill() {
    if (!uploadFile) {
      setError("Please select a ZIP file to upload");
      return;
    }

    setUploadLoading(true);
    setError(null);
    try {
      await uploadSkill(uploadFile, uploadNewName.trim() || undefined);
      setUploadModalOpen(false);
      setUploadFile(null);
      setUploadNewName("");
      await refresh();
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setUploadLoading(false);
    }
  }

  return (
    <div className="grid" style={{ gap: 14 }}>
      <style>{`
        .dropdown-item {
          display: block;
          width: 100%;
          padding: 8px 12px;
          text-align: left;
          background: none;
          border: none;
          color: var(--fg-default);
          cursor: pointer;
          font-size: 13px;
        }
        .dropdown-item:hover:not(:disabled) {
          background: var(--bg-hover);
        }
        .dropdown-item:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }
        .dropdown-item.danger {
          color: var(--color-danger);
        }
        .dropdown-item.danger:hover:not(:disabled) {
          background: rgba(255, 0, 0, 0.1);
        }
      `}</style>

      <Card
        title="技能管理"
        right={
          <div className="row">
            <Button variant="default" onClick={() => setUploadModalOpen(true)}>
              上传 ZIP
            </Button>
            <Button variant="default" onClick={() => setImportModalOpen(true)}>
              导入技能
            </Button>
            <Button variant="primary" onClick={() => setCreateModalOpen(true)}>
              + 新建技能
            </Button>
            <div style={{ width: 1, background: "var(--border)", margin: "0 8px" }} />
            <Button variant="ghost" onClick={refresh} disabled={loading}>
              {loading ? "刷新中..." : "↻"}
            </Button>
          </div>
        }
      >
        <div className="grid" style={{ gap: 12 }}>
          <div className="grid grid2" style={{ gap: 12 }}>
            <Field label="搜索" hint="按名称或描述过滤">
              <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="搜索技能..." />
            </Field>
            <div className="grid" style={{ gap: 10 }}>
              <div className="row">
                <Button variant={loadedOnly ? "primary" : "default"} size="sm" onClick={() => setLoadedOnly((v) => !v)}>
                  已加载
                </Button>
                <Button variant={enabledOnly ? "primary" : "default"} size="sm" onClick={() => setEnabledOnly((v) => !v)}>
                  已启用
                </Button>
                <Button variant={usableOnly ? "primary" : "default"} size="sm" onClick={() => setUsableOnly((v) => !v)}>
                  可用
                </Button>
              </div>
              <div className="row">
                <Select
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value as any)}
                  style={{ maxWidth: 200 }}
                >
                  <option value="all">所有类型</option>
                  <option value="A">Type A</option>
                  <option value="B">Type B</option>
                  <option value="C">Type C</option>
                </Select>
                <div className="subtle" style={{ alignSelf: "center", fontSize: 12 }}>
                  显示 {filtered.length} / 总计 {skills.length}
                </div>
              </div>
            </div>
          </div>
          {error ? <Callout tone="error">{error}</Callout> : null}
        </div>
      </Card>

      <Card title="技能列表">
        {loading ? (
          <div className="muted p-4">加载中...</div>
        ) : filtered.length === 0 ? (
          <div className="muted p-4">暂无技能</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th style={{ width: 180 }}>技能名称</th>
                <th>描述</th>
                <th style={{ width: 160 }}>状态</th>
                <th style={{ width: 120 }}>来源</th>
                <th style={{ width: 140, textAlign: "right" }}>操作</th>
              </tr>
            </thead>
            <tbody>
              {allGroups.map((group) =>
                group.items.length === 0 ? null : (
                  <React.Fragment key={group.id}>
                    <tr>
                      <td colSpan={5}>
                        <div className="row" style={{ justifyContent: "space-between", alignItems: "baseline", padding: "8px 0" }}>
                          <div>
                            <strong>{group.label}</strong>
                            <span className="subtle" style={{ fontSize: 11, marginLeft: 8 }}>
                              ({group.items.length})
                            </span>
                          </div>
                          <div className="subtle" style={{ fontSize: 11 }}>
                            {group.desc}
                          </div>
                        </div>
                      </td>
                    </tr>
                    {group.items.map((s) => renderSkillRow(s))}
                  </React.Fragment>
                )
              )}
            </tbody>
          </table>
        )}
      </Card>

      {/* 创建技能模态框 */}
      <Modal
        open={createModalOpen}
        onClose={() => setCreateModalOpen(false)}
        title="创建新技能 (SKILL.md 格式)"
        right={
          <Button
            variant="primary"
            size="sm"
            onClick={handleCreateSkill}
            disabled={createLoading || !createForm.name.trim() || !createForm.description.trim()}
          >
            {createLoading ? "创建中..." : "创建"}
          </Button>
        }
      >
        <div className="grid" style={{ gap: 16, maxHeight: "70vh", overflowY: "auto" }}>
          {/* 基础信息 */}
          <div style={{ borderBottom: "1px solid var(--border)", paddingBottom: 12 }}>
            <div style={{ fontWeight: 600, marginBottom: 8 }}>基础信息</div>
            <Field label="技能名称 *">
              <Input
                value={createForm.name}
                onChange={(e) => setCreateForm({ ...createForm, name: e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, "_") })}
                placeholder="my_new_skill"
              />
            </Field>
            <div className="grid grid2" style={{ gap: 12 }}>
              <Field label="版本">
                <Input
                  value={createForm.version}
                  onChange={(e) => setCreateForm({ ...createForm, version: e.target.value })}
                  placeholder="1.0.0"
                />
              </Field>
              <Field label="许可证">
                <Input
                  value={createForm.license}
                  onChange={(e) => setCreateForm({ ...createForm, license: e.target.value })}
                  placeholder="Proprietary"
                />
              </Field>
            </div>
            <Field label="描述 *">
              <Textarea
                value={createForm.description}
                onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })}
                placeholder="这个技能做什么？（一句话说明）"
                rows={2}
              />
            </Field>
            <div className="grid grid2" style={{ gap: 12 }}>
              <Field label="作者">
                <Input
                  value={createForm.author}
                  onChange={(e) => setCreateForm({ ...createForm, author: e.target.value })}
                  placeholder="Your Name"
                />
              </Field>
              <Field label="超时(秒)">
                <Input
                  type="number"
                  value={createForm.timeout}
                  onChange={(e) => setCreateForm({ ...createForm, timeout: parseInt(e.target.value) || 30 })}
                  placeholder="30"
                />
              </Field>
            </div>
          </div>

          {/* 参数定义 */}
          <div style={{ borderBottom: "1px solid var(--border)", paddingBottom: 12 }}>
            <div className="row" style={{ justifyContent: "space-between", marginBottom: 8 }}>
              <div style={{ fontWeight: 600 }}>参数定义</div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setCreateForm({
                  ...createForm,
                  parameters: [...createForm.parameters, { name: "", type: "string", required: false, description: "" }]
                })}
              >
                + 添加参数
              </Button>
            </div>
            {createForm.parameters.length === 0 ? (
              <div className="subtle" style={{ fontSize: 12, padding: "8px 0" }}>暂无参数定义</div>
            ) : (
              <div className="grid" style={{ gap: 8 }}>
                {createForm.parameters.map((param, idx) => (
                  <div key={idx} className="row" style={{ gap: 8, alignItems: "flex-start", background: "var(--bg-hover)", padding: 8, borderRadius: 4 }}>
                    <div style={{ flex: 1 }}>
                      <Input
                        value={param.name}
                        onChange={(e) => {
                          const newParams = [...createForm.parameters];
                          newParams[idx].name = e.target.value;
                          setCreateForm({ ...createForm, parameters: newParams });
                        }}
                        placeholder="参数名"
                        style={{ fontSize: 12 }}
                      />
                    </div>
                    <div style={{ width: 80 }}>
                      <Select
                        value={param.type}
                        onChange={(e) => {
                          const newParams = [...createForm.parameters];
                          newParams[idx].type = e.target.value;
                          setCreateForm({ ...createForm, parameters: newParams });
                        }}
                        style={{ fontSize: 12 }}
                      >
                        <option value="string">string</option>
                        <option value="number">number</option>
                        <option value="boolean">boolean</option>
                        <option value="array">array</option>
                        <option value="object">object</option>
                      </Select>
                    </div>
                    <label className="row" style={{ gap: 4, fontSize: 12, whiteSpace: "nowrap" }}>
                      <input
                        type="checkbox"
                        checked={param.required}
                        onChange={(e) => {
                          const newParams = [...createForm.parameters];
                          newParams[idx].required = e.target.checked;
                          setCreateForm({ ...createForm, parameters: newParams });
                        }}
                      />
                      必填
                    </label>
                    <div style={{ flex: 2 }}>
                      <Input
                        value={param.description}
                        onChange={(e) => {
                          const newParams = [...createForm.parameters];
                          newParams[idx].description = e.target.value;
                          setCreateForm({ ...createForm, parameters: newParams });
                        }}
                        placeholder="参数说明"
                        style={{ fontSize: 12 }}
                      />
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        const newParams = createForm.parameters.filter((_, i) => i !== idx);
                        setCreateForm({ ...createForm, parameters: newParams });
                      }}
                      style={{ color: "var(--color-danger)" }}
                    >
                      ×
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* 权限定义 */}
          <div style={{ borderBottom: "1px solid var(--border)", paddingBottom: 12 }}>
            <div className="row" style={{ justifyContent: "space-between", marginBottom: 8 }}>
              <div style={{ fontWeight: 600 }}>权限定义</div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setCreateForm({
                  ...createForm,
                  permissions: [...createForm.permissions, { resource: "", actions: [] }]
                })}
              >
                + 添加权限
              </Button>
            </div>
            {createForm.permissions.length === 0 ? (
              <div className="subtle" style={{ fontSize: 12, padding: "8px 0" }}>暂无权限定义</div>
            ) : (
              <div className="grid" style={{ gap: 8 }}>
                {createForm.permissions.map((perm, idx) => (
                  <div key={idx} className="row" style={{ gap: 8, alignItems: "flex-start", background: "var(--bg-hover)", padding: 8, borderRadius: 4 }}>
                    <div style={{ flex: 1 }}>
                      <Input
                        value={perm.resource}
                        onChange={(e) => {
                          const newPerms = [...createForm.permissions];
                          newPerms[idx].resource = e.target.value;
                          setCreateForm({ ...createForm, permissions: newPerms });
                        }}
                        placeholder="资源 (如: network, filesystem)"
                        style={{ fontSize: 12 }}
                      />
                    </div>
                    <div style={{ flex: 2 }}>
                      <Input
                        value={perm.actions.join(", ")}
                        onChange={(e) => {
                          const newPerms = [...createForm.permissions];
                          newPerms[idx].actions = e.target.value.split(",").map(s => s.trim()).filter(Boolean);
                          setCreateForm({ ...createForm, permissions: newPerms });
                        }}
                        placeholder="操作 (如: read, write)"
                        style={{ fontSize: 12 }}
                      />
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        const newPerms = createForm.permissions.filter((_, i) => i !== idx);
                        setCreateForm({ ...createForm, permissions: newPerms });
                      }}
                      style={{ color: "var(--color-danger)" }}
                    >
                      ×
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* 文档内容 */}
          <div>
            <div style={{ fontWeight: 600, marginBottom: 8 }}>文档内容</div>
            <Field label="" hint="SKILL.md 的 Markdown 正文部分（可选，用于描述技能的工作流、使用方法等）">
              <Textarea
                value={createForm.documentation}
                onChange={(e) => setCreateForm({ ...createForm, documentation: e.target.value })}
                placeholder={`## Overview

Describe what this skill does...

## Usage

Explain how to use this skill...

## Examples

Provide some usage examples...`}
                rows={8}
                className="mono"
                style={{ fontSize: 12 }}
              />
            </Field>
          </div>
        </div>
      </Modal>

      {/* 导入技能模态框 (简化版保留，供参考) */}
      <Modal
        open={importModalOpen}
        onClose={() => setImportModalOpen(false)}
        title="导入技能"
        right={
          <Button
            variant="primary"
            size="sm"
            onClick={handleImportSkill}
            disabled={importLoading || !importForm.sourcePath.trim()}
          >
            {importLoading ? "导入中..." : "导入"}
          </Button>
        }
      >
        <div className="grid" style={{ gap: 12 }}>
          <Field label="来源路径或 URL *">
            <Textarea
              value={importForm.sourcePath}
              onChange={(e) => setImportForm({ ...importForm, sourcePath: e.target.value })}
              placeholder={"~/.claude/skills/my_skill\nhttps://example.com/my_skill.zip"}
              className="mono"
              rows={4}
            />
          </Field>
          <Field label="新名称 (可选)">
            <Input
              value={importForm.newName}
              onChange={(e) => setImportForm({ ...importForm, newName: e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, "_") })}
              placeholder="my_imported_skill"
            />
          </Field>
        </div>
      </Modal>

      {/* 上传技能模态框 */}
      <Modal
        open={uploadModalOpen}
        onClose={() => setUploadModalOpen(false)}
        title="上传技能包 (ZIP)"
        right={
          <Button
            variant="primary"
            size="sm"
            onClick={handleUploadSkill}
            disabled={uploadLoading || !uploadFile}
          >
            {uploadLoading ? "上传中..." : "上传"}
          </Button>
        }
      >
        <div className="grid" style={{ gap: 12 }}>
          <Field label="技能包 (ZIP) *">
            <input
              type="file"
              accept=".zip"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) {
                  setUploadFile(file);
                  if (!uploadNewName) {
                    const base = file.name.replace(/\.zip$/i, "").replace(/[^a-z0-9_]/gi, "_").toLowerCase();
                    setUploadNewName(base);
                  }
                }
              }}
              style={{ width: "100%", padding: "8px", background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 4 }}
            />
          </Field>
          {uploadFile && (
            <div className="subtle">
              已选择: <span className="mono">{uploadFile.name}</span> ({(uploadFile.size / 1024).toFixed(1)} KB)
            </div>
          )}
          <Field label="新名称 (可选)">
            <Input
              value={uploadNewName}
              onChange={(e) => setUploadNewName(e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, "_"))}
              placeholder="my_uploaded_skill"
            />
          </Field>
        </div>
      </Modal>

      {/* 删除确认 */}
      <Modal
        open={deleteModalOpen}
        onClose={() => { setDeleteModalOpen(false); setSkillToDelete(null); }}
        title="确认删除"
        right={
          <div className="row">
            <Button variant="default" size="sm" onClick={() => { setDeleteModalOpen(false); setSkillToDelete(null); }}>
              取消
            </Button>
            <Button variant="danger" size="sm" onClick={handleDeleteSkill} disabled={busy[skillToDelete?.name || ""] === "delete"}>
              {busy[skillToDelete?.name || ""] === "delete" ? "删除中..." : "确认删除"}
            </Button>
          </div>
        }
      >
        <div className="grid" style={{ gap: 12 }}>
          <div className="callout" style={{ background: "rgba(255, 50, 50, 0.1)" }}>
            <div className="subtle">
              <strong>警告：此操作不可恢复！</strong>
            </div>
          </div>
          <div>
            确定要删除技能 <span className="mono">{skillToDelete?.name}</span> 吗？
          </div>
          <div className="subtle">
            这将永久删除 <span className="mono">skills/{skillToDelete?.name}/</span> 目录下的所有文件。
          </div>
        </div>
      </Modal>
    </div>
  );
}
