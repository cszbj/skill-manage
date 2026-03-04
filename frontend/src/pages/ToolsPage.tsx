import * as React from "react";
import type { ToolDefinition } from "../lib/types";
import { listTools } from "../lib/api";
import { Badge, Button, Callout, Card, Field, Input, Modal } from "../components/ui";
import { JsonView } from "../components/JsonView";

export function ToolsPage() {
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [tools, setTools] = React.useState<ToolDefinition[]>([]);
  const [q, setQ] = React.useState("");
  const [selected, setSelected] = React.useState<ToolDefinition | null>(null);

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const res = await listTools();
      setTools(res.tools);
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  }

  React.useEffect(() => {
    void refresh();
  }, []);

  const filtered = tools
    .filter((t) =>
      q.trim()
        ? t.name.toLowerCase().includes(q.toLowerCase()) || t.description.toLowerCase().includes(q.toLowerCase())
        : true
    )
    .sort((a, b) => a.name.localeCompare(b.name));

  return (
    <div className="grid" style={{ gap: 14 }}>
      <Card
        title="Tools"
        right={
          <div className="row">
            <Button variant="primary" onClick={refresh} disabled={loading}>
              {loading ? "Loading..." : "Refresh"}
            </Button>
          </div>
        }
      >
        <div className="grid grid2" style={{ gap: 12 }}>
          <Field label="Search" hint="Filter by tool name or description">
            <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="weather.get_forecast, calculator.add, ..." />
          </Field>
          <div className="row" style={{ alignItems: "flex-end" }}>
            <Badge>{filtered.length} shown</Badge>
            <Badge>{tools.length} total</Badge>
          </div>
        </div>
        {error ? <div style={{ marginTop: 12 }}><Callout tone="error">{error}</Callout></div> : null}
      </Card>

      <Card title="Results">
        {loading ? (
          <div className="muted">Loading...</div>
        ) : filtered.length === 0 ? (
          <div className="muted">No tools registered. Load skills to register tools.</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Tool</th>
                <th>Description</th>
                <th>Required</th>
                <th>Schema</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((t) => (
                <tr key={t.name}>
                  <td className="mono">{t.name}</td>
                  <td className="muted">{t.description}</td>
                  <td>
                    <Badge>{t.parameters?.required?.length ?? 0}</Badge>
                  </td>
                  <td>
                    <Button size="sm" variant="ghost" onClick={() => setSelected(t)}>
                      View
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <Modal open={!!selected} onClose={() => setSelected(null)} title={selected ? <span className="mono">{selected.name}</span> : "Tool"}>
        {selected ? (
          <div className="grid" style={{ gap: 12 }}>
            <Callout>
              <div className="muted">{selected.description}</div>
            </Callout>
            <JsonView value={selected} />
          </div>
        ) : null}
      </Modal>
    </div>
  );
}

