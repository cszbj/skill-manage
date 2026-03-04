import * as React from "react";
import { runAgent } from "../lib/api";
import type { AgentRunResponse } from "../lib/types";
import { Button, Card, Field, Textarea, Callout, Badge } from "../components/ui";

type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
};

function extractTextFromResponse(resp: any): string {
  const blocks = resp?.content;
  if (Array.isArray(blocks)) {
    return blocks.filter((b) => b?.type === "text").map((b) => b?.text ?? "").join("");
  }
  if (typeof resp?.content === "string") return resp.content;
  return "";
}

export function ChatPage() {
  const [input, setInput] = React.useState("");
  const [messages, setMessages] = React.useState<ChatMessage[]>([]);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [lastResp, setLastResp] = React.useState<AgentRunResponse | null>(null);

  async function sendMessage() {
    const text = input.trim();
    if (!text || loading) return;

    const userMsg: ChatMessage = {
      id: String(Date.now()),
      role: "user",
      content: text
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const resp = await runAgent({
        prompt: text
      });
      setLastResp(resp);
      const replyText = resp?.response ? extractTextFromResponse(resp.response) : "";
      const assistantMsg: ChatMessage = {
        id: String(Date.now() + 1),
        role: "assistant",
        content: replyText || (resp.success ? "(No content returned)" : resp.error || "Agent failed.")
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendMessage();
    }
  }

  return (
    <div className="grid" style={{ gap: 14, height: "100%", gridTemplateRows: "1fr auto" }}>
      <Card title="对话" right={lastResp ? <Badge tone={lastResp.success ? "ok" : "danger"}>{lastResp.success ? "Agent 正常" : "Agent 出错"}</Badge> : null}>
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 8,
            height: "100%",
            maxHeight: "calc(100vh - 220px)",
            overflowY: "auto",
            paddingRight: 4
          }}
        >
          {messages.length === 0 ? (
            <div className="subtle">开始输入你的问题，按 Enter 发送（Shift+Enter 换行）。</div>
          ) : null}
          {messages.map((m) => (
            <div
              key={m.id}
              className="callout"
              style={{
                alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                maxWidth: "80%",
                background: m.role === "user" ? "rgba(59,130,246,0.12)" : "rgba(17,24,39,0.6)"
              }}
            >
              <div className="subtle" style={{ marginBottom: 4 }}>
                {m.role === "user" ? "我" : m.role === "assistant" ? "助手" : "系统"}
              </div>
              <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.5 }}>{m.content}</div>
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <div className="grid" style={{ gap: 8 }}>
          {error ? <Callout tone="error">{error}</Callout> : null}
          <Field label="发送消息">
            <Textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="和智能助手对话，这里隐藏了技能、工具等后台细节，只保留简单对话体验。"
              rows={3}
            />
          </Field>
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div className="subtle">Enter 发送 · Shift+Enter 换行</div>
            <Button variant="primary" onClick={sendMessage} disabled={loading || !input.trim()}>
              {loading ? "发送中..." : "发送"}
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}

