import * as React from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { Button, Field, Input, Modal } from "./ui";
import { getApiBaseUrl, setApiBaseUrl } from "../lib/api";
import { cn } from "../lib/utils";

const NAV = [
  { to: "/", label: "Dashboard" },
  { to: "/chat", label: "Chat" },
  { to: "/agent", label: "Agent" },
  { to: "/skills", label: "Skills" },
  { to: "/tools", label: "Tools" },
  { to: "/history", label: "History" }
];

function usePageTitle(): string {
  const loc = useLocation();
  if (loc.pathname === "/") return "Dashboard";
  if (loc.pathname.startsWith("/skills/")) return "Skill";
  const match = NAV.find((n) => n.to !== "/" && loc.pathname.startsWith(n.to));
  return match?.label ?? "Skill Runtime UI";
}

export function Layout() {
  const title = usePageTitle();
  const [settingsOpen, setSettingsOpen] = React.useState(false);
  const [apiBase, setApiBase] = React.useState(getApiBaseUrl());

  return (
    <div className="appShell">
      <aside className="sidebar">
        <div className="brand">
          <div style={{ width: 32, height: 32, borderRadius: 10, background: "rgba(255,255,255,0.10)", border: "1px solid rgba(255,255,255,0.16)" }} />
          <div>
            <div className="brandTitle">Skill Runtime</div>
            <div className="brandSub">UI for FastAPI runtime</div>
          </div>
        </div>
        <nav className="nav">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              className={({ isActive }) => cn("navItem", isActive && "navItemActive")}
              end={n.to === "/"}
            >
              <span>{n.label}</span>
            </NavLink>
          ))}
        </nav>
        <div style={{ marginTop: 14 }} className="callout">
          <div className="subtle">API Base</div>
          <div className="mono" style={{ fontSize: 12, marginTop: 4, wordBreak: "break-all" }}>
            {getApiBaseUrl()}
          </div>
          <div className="row" style={{ marginTop: 10 }}>
            <Button size="sm" variant="ghost" onClick={() => setSettingsOpen(true)}>
              Change
            </Button>
          </div>
        </div>
      </aside>

      <main className="content">
        <div className="topbar">
          <div>
            <div className="h1">{title}</div>
            <div className="subtle">Backend: {getApiBaseUrl()}</div>
          </div>
          <div className="row">
            <Button variant="ghost" onClick={() => setSettingsOpen(true)}>
              API Settings
            </Button>
          </div>
        </div>
        <Outlet />
      </main>

      <Modal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        title="API Settings"
        right={
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              setApiBaseUrl(apiBase);
              setSettingsOpen(false);
              window.location.reload();
            }}
          >
            Save & Reload
          </Button>
        }
      >
        <div className="grid" style={{ gap: 12 }}>
          <Field label="API Base URL" hint="Example: http://localhost:8000">
            <Input value={apiBase} onChange={(e) => setApiBase(e.target.value)} placeholder="http://localhost:8000" />
          </Field>
          <div className="callout">
            <div className="subtle">
              Env default: <span className="mono">VITE_API_BASE_URL</span> (see <span className="mono">frontend/env.example</span>)
            </div>
          </div>
        </div>
      </Modal>
    </div>
  );
}

