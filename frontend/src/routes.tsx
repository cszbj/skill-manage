import * as React from "react";
import { createBrowserRouter } from "react-router-dom";
import { Layout } from "./components/Layout";
import { DashboardPage } from "./pages/DashboardPage";
import { SkillsPage } from "./pages/SkillsPage";
import { SkillDetailPage } from "./pages/SkillDetailPage";
import { ToolsPage } from "./pages/ToolsPage";
import { AgentPage } from "./pages/AgentPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ChatPage } from "./pages/ChatPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <Layout />,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: "skills", element: <SkillsPage /> },
      { path: "skills/:skillName", element: <SkillDetailPage /> },
      { path: "tools", element: <ToolsPage /> },
      { path: "agent", element: <AgentPage /> },
      { path: "chat", element: <ChatPage /> },
      { path: "history", element: <HistoryPage /> },
      { path: "*", element: <div className="card"><div className="cardBd">Not found.</div></div> }
    ]
  }
]);

