import * as React from "react";
import { getHealth, getProviders } from "../lib/api";
import type { HealthResponse, ProvidersResponse } from "../lib/types";
import { Button, Card, Callout, Badge } from "../components/ui";

export function DashboardPage() {
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [health, setHealth] = React.useState<HealthResponse | null>(null);
  const [providers, setProviders] = React.useState<ProvidersResponse | null>(null);
  const [lastRefreshedAt, setLastRefreshedAt] = React.useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = React.useState(false);

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const [h, p] = await Promise.all([getHealth(), getProviders()]);
      setHealth(h);
      setProviders(p);
      setLastRefreshedAt(new Date().toISOString());
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  }

  React.useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  React.useEffect(() => {
    if (!autoRefresh) return;
    const id = setInterval(() => {
      void refresh();
    }, 15000);
    return () => clearInterval(id);
  }, [autoRefresh]);

  const skillRows =
    health && health.skills
      ? Object.entries(health.skills)
          .map(([name, s]) => {
            const rawCat = (s.category || "").toUpperCase();
            const effectiveCat =
              rawCat === "A" || rawCat === "B" || rawCat === "C"
                ? rawCat
                : s.is_usable === false
                ? "C"
                : "A";
            return { name, ...s, effectiveCat };
          })
          .sort((a, b) => {
            const order = (x: string) => (x === "A" ? 0 : x === "B" ? 1 : 2);
            const ca = order(a.effectiveCat);
            const cb = order(b.effectiveCat);
            if (ca !== cb) return ca - cb;
            return a.name.localeCompare(b.name);
          })
      : [];

  return (
    <div className="grid" style={{ gap: 14 }}>
      <div className="row">
        <Button variant="primary" onClick={refresh} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh"}
        </Button>
        <Button
          variant={autoRefresh ? "primary" : "default"}
          onClick={() => setAutoRefresh((v) => !v)}
          disabled={loading}
        >
          {autoRefresh ? "Auto refresh: ON" : "Auto refresh: OFF"}
        </Button>
        <div className="spacer" />
        {providers ? (
          <Badge tone="ok">
            Provider: <span className="mono">{providers.selected}</span>
            {providers.model ? <> / <span className="mono">{providers.model}</span></> : null}
          </Badge>
        ) : null}
      </div>

      {error ? <Callout tone="error">{error}</Callout> : null}

      <div className="grid grid2">
        <Card
          title="Health"
          right={
            lastRefreshedAt ? (
              <div className="subtle">
                Last refreshed: <span className="mono">{new Date(lastRefreshedAt).toLocaleTimeString()}</span>
              </div>
            ) : null
          }
        >
          {!health ? (
            <div className="muted">{loading ? "Loading..." : "No data"}</div>
          ) : (
            <div className="grid grid2" style={{ gap: 12 }}>
              <div className="kpi">
                <div className="kpiNum">{health.total_skills}</div>
                <div className="kpiLabel">Total skills</div>
              </div>
              <div className="kpi">
                <div className="kpiNum">{health.loaded_skills}</div>
                <div className="kpiLabel">Loaded</div>
              </div>
              <div className="kpi">
                <div className="kpiNum">{health.enabled_skills}</div>
                <div className="kpiLabel">Enabled</div>
              </div>
              <div className="kpi">
                <div className="kpiNum">{health.execution_records}</div>
                <div className="kpiLabel">Execution records</div>
              </div>
              {typeof health.usable_skills === "number" ? (
                <div className="kpi">
                  <div className="kpiNum">{health.usable_skills}</div>
                  <div className="kpiLabel">Usable (smoke OK)</div>
                </div>
              ) : null}
              {health.categories ? (
                <div className="kpi">
                  <div className="kpiNum">
                    A:{health.categories.A ?? 0} / B:{health.categories.B ?? 0} / C:{health.categories.C ?? 0}
                  </div>
                  <div className="kpiLabel">By type (A/B/C)</div>
                </div>
              ) : null}
            </div>
          )}
        </Card>

        <Card title="LLM Providers">
          {!providers ? (
            <div className="muted">{loading ? "Loading..." : "No data"}</div>
          ) : (
            <div className="grid" style={{ gap: 10 }}>
              <div className="row">
                <Badge tone="ok">
                  Selected: <span className="mono">{providers.selected}</span>
                </Badge>
                {providers.model ? (
                  <Badge>
                    Model: <span className="mono">{providers.model}</span>
                  </Badge>
                ) : null}
              </div>
              <table className="table">
                <thead>
                  <tr>
                    <th>Provider</th>
                    <th>Available</th>
                  </tr>
                </thead>
                <tbody>
                  {providers.providers.map((p) => (
                    <tr key={p}>
                      <td className="mono">{p}</td>
                      <td>
                        {providers.available[p] ? <Badge tone="ok">Yes</Badge> : <Badge tone="danger">No</Badge>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      <Card
        title="Skills status"
        right={<div className="subtle">{skillRows.length ? `${skillRows.length} skills` : ""}</div>}
      >
        {!health ? (
          <div className="muted">{loading ? "Loading..." : "No data"}</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Skill</th>
                <th>Version</th>
                <th>Type</th>
                <th>Loaded</th>
                <th>Enabled</th>
                <th>Usable</th>
              </tr>
            </thead>
            <tbody>
              {skillRows.map((s) => (
                <tr key={s.name}>
                  <td className="mono">{s.name}</td>
                  <td className="mono">{s.version}</td>
                  <td>
                    <Badge tone={s.effectiveCat === "A" ? "ok" : s.effectiveCat === "B" ? "warn" : "danger"}>
                      {s.effectiveCat}
                    </Badge>
                  </td>
                  <td>{s.loaded ? <Badge tone="ok">Loaded</Badge> : <Badge tone="warn">Not loaded</Badge>}</td>
                  <td>{s.enabled ? <Badge tone="ok">Enabled</Badge> : <Badge tone="danger">Disabled</Badge>}</td>
                  <td>
                    {s.is_usable === false ? (
                      <Badge tone="warn">Not usable</Badge>
                    ) : (
                      <Badge tone="ok">Usable</Badge>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}

