import * as React from "react";
import { runAgent } from "../lib/api";
import type { AgentRunResponse } from "../lib/types";
import { Button, Callout, Card, Field, Input, Textarea, Badge } from "../components/ui";
import { JsonInput } from "../components/JsonInput";
import { JsonView } from "../components/JsonView";
import { safeJsonParse } from "../lib/utils";

function extractTextFromResponse(resp: any): string {
  const blocks = resp?.content;
  if (Array.isArray(blocks)) {
    return blocks.filter((b) => b?.type === "text").map((b) => b?.text ?? "").join("");
  }
  if (typeof resp?.content === "string") return resp.content;
  return "";
}

export function AgentPage() {
  const [prompt, setPrompt] = React.useState("");
  const [systemPrompt, setSystemPrompt] = React.useState("");
  const [contextText, setContextText] = React.useState("");
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [resp, setResp] = React.useState<AgentRunResponse | null>(null);
  const [showRaw, setShowRaw] = React.useState(false);

  async function onRun() {
    setLoading(true);
    setError(null);
    setResp(null);
    try {
      if (!prompt.trim()) throw new Error("Prompt is required.");
      const ctxParsed = safeJsonParse(contextText);
      if (!ctxParsed.ok) throw new Error(`Context JSON invalid: ${ctxParsed.error}`);
      const r = await runAgent({
        prompt,
        system_prompt: systemPrompt.trim() ? systemPrompt : undefined,
        context: ctxParsed.value
      });
      setResp(r);
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  }

  const finalText = resp?.response ? extractTextFromResponse(resp.response) : "";

  return (
    <div className="grid" style={{ gap: 14 }}>
      {error ? <Callout tone="error">{error}</Callout> : null}

      <Card title="Run agent" right={<Button variant="primary" onClick={onRun} disabled={loading}>{loading ? "Running..." : "Run"}</Button>}>
        <div className="grid" style={{ gap: 12 }}>
          <Field label="Prompt" hint="User message to the agent. The agent may call tools based on loaded skills.">
            <Textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="What's the weather in Tokyo? Then translate to Chinese." />
          </Field>
          <Field label="System prompt (optional)" hint="Override orchestrator default system prompt.">
            <Textarea value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} placeholder="You are a helpful tool-calling assistant..." />
          </Field>
          <JsonInput label="Context (optional)" valueText={contextText} setValueText={setContextText} />
        </div>
      </Card>

      {resp ? (
        <Card
          title="Result"
          right={
            <div className="row">
              {resp.success ? <Badge tone="ok">Success</Badge> : <Badge tone="danger">Failed</Badge>}
              {resp.iterations != null ? <Badge>Iterations: {resp.iterations}</Badge> : null}
              {resp.tool_calls_count != null ? <Badge>Tool calls: {resp.tool_calls_count}</Badge> : null}
              <Button size="sm" variant={showRaw ? "primary" : "default"} onClick={() => setShowRaw((v) => !v)}>
                {showRaw ? "Hide raw" : "Show raw"}
              </Button>
            </div>
          }
        >
          <div className="grid" style={{ gap: 12 }}>
            {resp.error ? <Callout tone="error">{resp.error}</Callout> : null}
            {finalText ? (
              <Card title="Final answer">
                <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.5 }}>{finalText}</div>
              </Card>
            ) : null}

            {Array.isArray(resp.tool_calls) && resp.tool_calls.length ? (
              <Card title="Tool calls">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Iteration</th>
                      <th>Tool</th>
                      <th>Arguments</th>
                      <th>Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {resp.tool_calls.map((tc: any, idx: number) => (
                      <tr key={idx}>
                        <td className="mono">{tc.iteration}</td>
                        <td className="mono">{tc.tool}</td>
                        <td className="mono" style={{ maxWidth: 360, overflow: "hidden", textOverflow: "ellipsis" }}>
                          {JSON.stringify(tc.arguments)}
                        </td>
                        <td className="mono" style={{ maxWidth: 360, overflow: "hidden", textOverflow: "ellipsis" }}>
                          {JSON.stringify(tc.result)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Card>
            ) : (
              <Callout>Tip: if you see no tools, make sure skills are loaded (Skills → Load) so tools get registered.</Callout>
            )}

            {showRaw ? <JsonView value={resp} /> : null}
          </div>
        </Card>
      ) : null}
    </div>
  );
}

