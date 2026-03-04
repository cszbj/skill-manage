import * as React from "react";
import type { ExecutionRecord } from "../lib/types";
import { getExecutions, listSkills } from "../lib/api";
import { Badge, Button, Callout, Card, Field, Input, Modal, Select } from "../components/ui";
import { JsonView } from "../components/JsonView";
import { formatMs } from "../lib/utils";

export function HistoryPage() {
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [records, setRecords] = React.useState<ExecutionRecord[]>([]);
  const [skillNames, setSkillNames] = React.useState<string[]>([]);
  const [skillFilter, setSkillFilter] = React.useState<string>("");
  const [limit, setLimit] = React.useState<number>(100);
  const [selected, setSelected] = React.useState<ExecutionRecord | null>(null);
  const [q, setQ] = React.useState("");

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const [hist, skills] = await Promise.all([
        getExecutions({ skill_name: skillFilter || undefined, limit }),
        listSkills()
      ]);
      setRecords(hist.records ?? []);
      setSkillNames((skills.skills ?? []).map((s) => s.name).sort((a, b) => a.localeCompare(b)));
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  }

  React.useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [skillFilter, limit]);

  const filtered = records
    .filter((r) =>
      q.trim()
        ? r.skill_name.toLowerCase().includes(q.toLowerCase()) ||
          r.execution_id.toLowerCase().includes(q.toLowerCase()) ||
          (r.error || "").toLowerCase().includes(q.toLowerCase())
        : true
    )
    .slice()
    .reverse();

  return (
    <div className="grid" style={{ gap: 14 }}>
      {error ? <Callout tone="error">{error}</Callout> : null}

      <Card
        title="Execution history"
        right={
          <div className="row">
            <Button variant="primary" onClick={refresh} disabled={loading}>
              {loading ? "Loading..." : "Refresh"}
            </Button>
          </div>
        }
      >
        <div className="grid grid2" style={{ gap: 12 }}>
          <Field label="Skill filter">
            <Select value={skillFilter} onChange={(e) => setSkillFilter(e.target.value)}>
              <option value="">(all skills)</option>
              {skillNames.map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </Select>
          </Field>
          <div className="grid" style={{ gap: 10 }}>
            <Field label="Limit">
              <Select value={String(limit)} onChange={(e) => setLimit(Number(e.target.value))}>
                <option value="50">50</option>
                <option value="100">100</option>
                <option value="200">200</option>
                <option value="500">500</option>
              </Select>
            </Field>
          </div>
        </div>
        <div style={{ marginTop: 12 }}>
          <Field label="Search" hint="Filter by skill, execution id, or error">
            <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="execution_id / error ..." />
          </Field>
        </div>
        <div className="row" style={{ marginTop: 10 }}>
          <Badge>{filtered.length} shown</Badge>
          <Badge>{records.length} loaded</Badge>
        </div>
      </Card>

      <Card title="Records">
        {loading ? (
          <div className="muted">Loading...</div>
        ) : filtered.length === 0 ? (
          <div className="muted">No execution records yet.</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Skill</th>
                <th>Execution ID</th>
                <th>Status</th>
                <th>Duration</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => (
                <tr key={r.execution_id}>
                  <td className="mono">{r.started_at}</td>
                  <td className="mono">{r.skill_name}</td>
                  <td className="mono">{r.execution_id}</td>
                  <td>{r.success ? <Badge tone="ok">Success</Badge> : <Badge tone="danger">Failed</Badge>}</td>
                  <td className="mono">{formatMs(r.duration_ms)}</td>
                  <td>
                    <Button size="sm" variant="ghost" onClick={() => setSelected(r)}>
                      View
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title={selected ? <span className="mono">{selected.execution_id}</span> : "Record"}
        right={selected ? <Badge tone={selected.success ? "ok" : "danger"}>{selected.success ? "Success" : "Failed"}</Badge> : undefined}
      >
        {selected ? (
          <div className="grid" style={{ gap: 12 }}>
            {selected.error ? <Callout tone="error">{selected.error}</Callout> : null}
            <Card title="Summary">
              <div className="grid grid2" style={{ gap: 12 }}>
                <div>
                  <div className="subtle">Skill</div>
                  <div className="mono">{selected.skill_name}</div>
                </div>
                <div>
                  <div className="subtle">Duration</div>
                  <div className="mono">{formatMs(selected.duration_ms)}</div>
                </div>
                <div>
                  <div className="subtle">Started</div>
                  <div className="mono">{selected.started_at}</div>
                </div>
                <div>
                  <div className="subtle">Completed</div>
                  <div className="mono">{selected.completed_at ?? "-"}</div>
                </div>
              </div>
            </Card>
            <Card title="Parameters">
              <JsonView value={selected.parameters} />
            </Card>
            <Card title="Result">
              <JsonView value={selected.result} defaultText="(no result)" />
            </Card>
            {selected.traceback ? (
              <Card title="Traceback">
                <pre className="textarea" style={{ whiteSpace: "pre-wrap", margin: 0 }}>
                  {selected.traceback}
                </pre>
              </Card>
            ) : null}
          </div>
        ) : null}
      </Modal>
    </div>
  );
}

