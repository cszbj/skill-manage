import * as React from "react";
import { cn } from "../lib/utils";

export function Button(props: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "default" | "primary" | "danger" | "ghost"; size?: "default" | "sm" }) {
  const { className, variant = "default", size = "default", ...rest } = props;
  return (
    <button
      className={cn(
        "btn",
        variant === "primary" && "btnPrimary",
        variant === "danger" && "btnDanger",
        variant === "ghost" && "btnGhost",
        size === "sm" && "btnSmall",
        className
      )}
      {...rest}
    />
  );
}

export function Card(props: { title?: React.ReactNode; right?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <div className={cn("card", props.className)}>
      {(props.title || props.right) && (
        <div className="cardHd">
          <div className="cardTitle">{props.title}</div>
          <div>{props.right}</div>
        </div>
      )}
      <div className="cardBd">{props.children}</div>
    </div>
  );
}

export function Field(props: { label: React.ReactNode; hint?: React.ReactNode; children: React.ReactNode; right?: React.ReactNode }) {
  return (
    <div className="field">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div className="label">{props.label}</div>
        {props.right}
      </div>
      {props.children}
      {props.hint ? <div className="hint">{props.hint}</div> : null}
    </div>
  );
}

export function Input(props: React.InputHTMLAttributes<HTMLInputElement>) {
  const { className, ...rest } = props;
  return <input className={cn("input", className)} {...rest} />;
}

export function Textarea(props: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const { className, ...rest } = props;
  return <textarea className={cn("textarea", className)} {...rest} />;
}

export function Select(props: React.SelectHTMLAttributes<HTMLSelectElement>) {
  const { className, ...rest } = props;
  return <select className={cn("select", className)} {...rest} />;
}

export function Badge(props: { children: React.ReactNode; tone?: "default" | "ok" | "warn" | "danger" | "neutral"; className?: string }) {
  return (
    <span
      className={cn(
        "badge",
        props.tone === "ok" && "badgeOk",
        props.tone === "warn" && "badgeWarn",
        props.tone === "danger" && "badgeDanger",
        props.tone === "neutral" && "badgeNeutral",
        props.className
      )}
    >
      {props.children}
    </span>
  );
}

export function Callout(props: { children: React.ReactNode; tone?: "default" | "ok" | "error" }) {
  return (
    <div className={cn("callout", props.tone === "error" && "calloutError", props.tone === "ok" && "calloutOk")}>
      {props.children}
    </div>
  );
}

export function Modal(props: { open: boolean; title: React.ReactNode; children: React.ReactNode; onClose: () => void; right?: React.ReactNode }) {
  React.useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") props.onClose();
    }
    if (props.open) window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [props.open, props.onClose]);

  if (!props.open) return null;
  return (
    <div className="modalBackdrop" onMouseDown={props.onClose}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="cardHd">
          <div className="cardTitle">{props.title}</div>
          <div className="row">
            {props.right}
            <Button variant="ghost" size="sm" onClick={props.onClose}>
              Close
            </Button>
          </div>
        </div>
        <div className="cardBd">{props.children}</div>
      </div>
    </div>
  );
}

