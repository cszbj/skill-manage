import * as React from "react";
import { safeJsonParse } from "../lib/utils";
import { Field, Textarea, Callout } from "./ui";

export function JsonInput(props: {
  label: string;
  valueText: string;
  setValueText: (v: string) => void;
  placeholder?: string;
  hint?: React.ReactNode;
  allowEmpty?: boolean;
}) {
  const parsed = safeJsonParse(props.valueText);
  const showError = !parsed.ok && props.valueText.trim().length > 0;
  return (
    <Field
      label={props.label}
      hint={
        props.hint ?? (
          <>
            JSON object. Leave empty for none.{" "}
            <span className="mono" style={{ color: "rgba(255,255,255,0.55)" }}>
              {"{ \"foo\": \"bar\" }"}
            </span>
          </>
        )
      }
    >
      <Textarea
        value={props.valueText}
        onChange={(e) => props.setValueText(e.target.value)}
        placeholder={props.placeholder ?? "{\n  \n}"}
        className={showError ? "calloutError" : undefined}
      />
      {showError ? <Callout tone="error">Invalid JSON: {parsed.error}</Callout> : null}
    </Field>
  );
}

