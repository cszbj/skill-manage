import * as React from "react";
import { useParams } from "react-router-dom";
import type { SkillMetadata, SkillParamDef } from "../lib/types";
import {
  disableSkill,
  enableSkill,
  executeSkill,
  getSkill,
  loadSkill,
  reloadSkill,
  unloadSkill
} from "../lib/api";
import { Badge, Button, Callout, Card, Field, Input, Select, Textarea } from "../components/ui";
import { JsonInput } from "../components/JsonInput";
import { JsonView } from "../components/JsonView";
import { formatMs, safeJsonParse } from "../lib/utils";

function defaultValueForParam(p: SkillParamDef): any {
  if (p.default !== undefined) return p.default;
  if (p.type === "number") return 0;
  if (p.type === "boolean") return false;
  if (p.type === "array") return [];
  if (p.type === "object") return {};
  return "";
}

export function SkillDetailPage() {
  const params = useParams();
  const skillName = params.skillName || "";
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [skill, setSkill] = React.useState<SkillMetadata | null>(null);
  const [busy, setBusy] = React.useState<string | null>(null);

  const [paramValues, setParamValues] = React.useState<Record<string, any>>({});
  const [paramJsonText, setParamJsonText] = React.useState<Record<string, string>>({});

  const [advanced, setAdvanced] = React.useState(false);
  const [contextText, setContextText] = React.useState("");
  const [timeoutSec, setTimeoutSec] = React.useState<string>("");
  const [userId, setUserId] = React.useState("");
  const [sessionId, setSessionId] = React.useState("");

  const [execResp, setExecResp] = React.useState<any>(null);

  const [paramErrors, setParamErrors] = React.useState<string | null>(null);

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const res = await getSkill(skillName);
      setSkill(res.skill);
      // initialize parameters once per skill load
      initParams(res.skill);
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  }

  React.useEffect(() => {
    if (!skillName) return;
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [skillName]);

  function initParams(s: SkillMetadata) {
    const next: Record<string, any> = {};
    const nextText: Record<string, string> = {};
    for (const p of s.parameters || []) {
      const v = defaultValueForParam(p);
      next[p.name] = v;
      if (p.type === "object" || p.type === "array") nextText[p.name] = JSON.stringify(v, null, 2);
    }
    setParamValues(next);
    setParamJsonText(nextText);
    setParamErrors(null);
  }

  async function runSkillAction(action: "load" | "unload" | "reload" | "enable" | "disable") {
    setBusy(action);
    setError(null);
    try {
      if (action === "load") await loadSkill(skillName);
      if (action === "unload") await unloadSkill(skillName);
      if (action === "reload") await reloadSkill(skillName);
      if (action === "enable") await enableSkill(skillName);
      if (action === "disable") await disableSkill(skillName);
      await refresh();
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setBusy(null);
    }
  }

  function updateParam(name: string, v: any) {
    setParamValues((m) => ({ ...m, [name]: v }));
  }

  function renderParam(p: SkillParamDef) {
    const required = !!p.required;
    const val = paramValues[p.name];

    if (p.enum && p.enum.length > 0) {
      return (
        <Field key={p.name} label={`${p.name}${required ? " *" : ""}`} hint={p.description}>
          <Select value={String(val)} onChange={(e) => updateParam(p.name, e.target.value)}>
            {p.enum.map((opt) => (
              <option key={String(opt)} value={String(opt)}>
                {String(opt)}
              </option>
            ))}
          </Select>
        </Field>
      );
    }

    if (p.type === "boolean") {
      return (
        <Field key={p.name} label={`${p.name}${required ? " *" : ""}`} hint={p.description}>
          <label className="row" style={{ gap: 10 }}>
            <input
              type="checkbox"
              checked={!!val}
              onChange={(e) => updateParam(p.name, e.target.checked)}
            />
            <span className="muted">{!!val ? "true" : "false"}</span>
          </label>
        </Field>
      );
    }

    if (p.type === "number") {
      return (
        <Field key={p.name} label={`${p.name}${required ? " *" : ""}`} hint={p.description}>
          <Input
            type="number"
            value={val ?? ""}
            onChange={(e) => updateParam(p.name, e.target.value === "" ? "" : Number(e.target.value))}
          />
        </Field>
      );
    }

    if (p.type === "object" || p.type === "array") {
      const txt = paramJsonText[p.name] ?? "";
      const parsed = safeJsonParse(txt);
      const showError = !parsed.ok && txt.trim().length > 0;
      return (
        <Field
          key={p.name}
          label={`${p.name}${required ? " *" : ""}`}
          hint={p.description ?? `JSON ${p.type}`}
          right={showError ? <Badge tone="danger">Invalid JSON</Badge> : <Badge tone="ok">OK</Badge>}
        >
          <Textarea
            value={txt}
            onChange={(e) => {
              const v = e.target.value;
              setParamJsonText((m) => ({ ...m, [p.name]: v }));
              const parsed2 = safeJsonParse(v);
              if (parsed2.ok) updateParam(p.name, parsed2.value);
            }}
            placeholder={p.type === "array" ? "[]" : "{}"}
            className={showError ? "calloutError" : undefined}
          />
        </Field>
      );
    }

    return (
      <Field key={p.name} label={`${p.name}${required ? " *" : ""}`} hint={p.description}>
        <Input value={val ?? ""} onChange={(e) => updateParam(p.name, e.target.value)} />
      </Field>
    );
  }

  async function onExecute() {
    if (!skill) return;
    // 前端必填校验
    const missingRequired: string[] = [];
    for (const p of skill.parameters || []) {
      if (!p.required) continue;
      const v = paramValues[p.name];
      const isEmpty =
        v === undefined ||
        v === null ||
        (typeof v === "string" && v.trim() === "") ||
        (Array.isArray(v) && v.length === 0);
      if (isEmpty) missingRequired.push(p.name);
    }
    if (missingRequired.length > 0) {
      setParamErrors(`Missing required parameters: ${missingRequired.join(", ")}`);
      return;
    }
    setParamErrors(null);

    // 上下文 JSON 校验
    const ctxParsed = safeJsonParse(contextText);
    if (!ctxParsed.ok) {
      setError(`Context JSON invalid: ${ctxParsed.error}`);
      return;
    }

    setBusy("execute");
    setError(null);
    setExecResp(null);
    try {
      const timeout = timeoutSec.trim() ? Number(timeoutSec.trim()) : undefined;
      const resp = await executeSkill({
        skill_name: skillName,
        parameters: paramValues,
        context: ctxParsed.value,
        timeout: timeout || undefined,
        user_id: userId.trim() || undefined,
        session_id: sessionId.trim() || undefined
      });
      setExecResp(resp);
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="grid" style={{ gap: 14 }}>
      {error ? <Callout tone="error">{error}</Callout> : null}

      <Card
        title={
          <div className="row">
            <span className="mono">{skillName}</span>
            {skill ? (
              <>
                <Badge>{skill.version}</Badge>
                <Badge tone={skill.loaded ? "ok" : "warn"}>{skill.loaded ? "Loaded" : "Not loaded"}</Badge>
                <Badge tone={skill.enabled ? "ok" : "danger"}>{skill.enabled ? "Enabled" : "Disabled"}</Badge>
              </>
            ) : null}
          </div>
        }
        right={
          <div className="row">
            <Button variant="primary" onClick={refresh} disabled={loading || !!busy}>
              Refresh
            </Button>
            <Button size="sm" variant="primary" disabled={!!busy || !!skill?.loaded} onClick={() => runSkillAction("load")}>
              Load
            </Button>
            <Button size="sm" disabled={!!busy || !skill?.loaded} onClick={() => runSkillAction("reload")}>
              Reload
            </Button>
            <Button size="sm" variant="danger" disabled={!!busy || !skill?.loaded} onClick={() => runSkillAction("unload")}>
              Unload
            </Button>
            <div style={{ width: 1, height: 22, background: "rgba(255,255,255,0.12)" }} />
            <Button size="sm" variant="primary" disabled={!!busy || !!skill?.enabled} onClick={() => runSkillAction("enable")}>
              Enable
            </Button>
            <Button size="sm" variant="danger" disabled={!!busy || !skill?.enabled} onClick={() => runSkillAction("disable")}>
              Disable
            </Button>
          </div>
        }
      >
        {!skill ? (
          <div className="muted">{loading ? "Loading..." : "Not found."}</div>
        ) : (
          <div className="grid" style={{ gap: 12 }}>
            <div className="callout">
              <div className="muted">{skill.description || "(no description)"}</div>
              {skill.author ? <div className="subtle">Author: {skill.author}</div> : null}
            </div>
            <div className="row">
              <Button variant={advanced ? "primary" : "default"} onClick={() => setAdvanced((v) => !v)}>
                {advanced ? "Hide advanced" : "Show advanced"}
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => initParams(skill)}
                disabled={!!busy}
              >
                Reset parameters
              </Button>
              <div className="subtle">Default timeout: {skill.timeout}s</div>
            </div>

            {advanced ? (
              <Card title="Advanced options">
                <div className="grid grid2" style={{ gap: 12 }}>
                  <Field label="Timeout (seconds)" hint="Override skill timeout (1-300). Leave empty to use skill timeout.">
                    <Input value={timeoutSec} onChange={(e) => setTimeoutSec(e.target.value)} placeholder={`${skill.timeout}`} />
                  </Field>
                  <Field label="Audit fields" hint="Optional, for logging/tracing.">
                    <div className="grid" style={{ gap: 10 }}>
                      <Input value={userId} onChange={(e) => setUserId(e.target.value)} placeholder="user_id" />
                      <Input value={sessionId} onChange={(e) => setSessionId(e.target.value)} placeholder="session_id" />
                    </div>
                  </Field>
                </div>
                <div style={{ marginTop: 12 }}>
                  <JsonInput label="Context" valueText={contextText} setValueText={setContextText} />
                </div>
              </Card>
            ) : null}

            <Card
              title="Parameters"
              right={
                <div className="row" style={{ gap: 8 }}>
                  <Badge>{skill.parameters?.length ?? 0}</Badge>
                  {paramErrors ? <Badge tone="danger">Invalid</Badge> : null}
                </div>
              }
            >
              {skill.parameters?.length ? (
                <div className="grid" style={{ gap: 12 }}>
                  {skill.parameters.map(renderParam)}
                </div>
              ) : (
                <div className="muted">This skill has no declared parameters.</div>
              )}
            </Card>

            {paramErrors ? <Callout tone="error">{paramErrors}</Callout> : null}

            <div className="row">
              <Button
                variant="primary"
                onClick={onExecute}
                disabled={
                  !!busy ||
                  loading ||
                  !skill?.loaded ||
                  !skill?.enabled ||
                  skill?.is_usable === false
                }
              >
                {busy === "execute"
                  ? "Executing..."
                  : !skill?.loaded
                  ? "Load skill first"
                  : !skill?.enabled
                  ? "Enable skill first"
                  : skill?.is_usable === false
                  ? "Not usable"
                  : "Execute skill"}
              </Button>
              {execResp?.execution_id ? <Badge>Execution: <span className="mono">{execResp.execution_id}</span></Badge> : null}
              {execResp?.duration_ms != null ? <Badge>Duration: {formatMs(execResp.duration_ms)}</Badge> : null}
              {execResp?.success === true ? <Badge tone="ok">Success</Badge> : null}
              {execResp?.success === false ? <Badge tone="danger">Failed</Badge> : null}
            </div>

            {execResp ? (
              <Card title="Execution response">
                <JsonView value={execResp} />
              </Card>
            ) : null}
          </div>
        )}
      </Card>
    </div>
  );
}

