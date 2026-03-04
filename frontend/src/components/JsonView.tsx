import * as React from "react";
import { copyToClipboard, prettyJson } from "../lib/utils";
import { Button } from "./ui";

export function JsonView(props: { value: any; collapsed?: boolean; defaultText?: string }) {
  const text = props.value == null ? props.defaultText ?? "" : prettyJson(props.value);
  const [copied, setCopied] = React.useState(false);
  return (
    <div className="field">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div className="label">JSON</div>
        <div className="row">
          <Button
            size="sm"
            variant="ghost"
            onClick={async () => {
              const ok = await copyToClipboard(text);
              setCopied(ok);
              window.setTimeout(() => setCopied(false), 900);
            }}
          >
            {copied ? "Copied" : "Copy"}
          </Button>
        </div>
      </div>
      <pre
        className="textarea"
        style={{
          whiteSpace: "pre",
          overflow: "auto",
          minHeight: props.collapsed ? 80 : 160,
          margin: 0
        }}
      >
        {text}
      </pre>
    </div>
  );
}

