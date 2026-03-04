import { httpJson } from "./http";
import type {
  AgentRunRequest,
  AgentRunResponse,
  ExecuteSkillRequest,
  ExecuteSkillResponse,
  HealthResponse,
  ProvidersResponse,
  SkillMetadata,
  ToolDefinition,
  ExecutionRecord,
  ClaudeSkillInfo
} from "./types";

const LS_API_BASE = "skll.apiBaseUrl";

export function getDefaultApiBaseUrl(): string {
  return (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
}

export function getApiBaseUrl(): string {
  const fromLs = localStorage.getItem(LS_API_BASE);
  return (fromLs || getDefaultApiBaseUrl()).replace(/\/$/, "");
}

export function setApiBaseUrl(url: string): void {
  localStorage.setItem(LS_API_BASE, url.replace(/\/$/, ""));
}

function apiUrl(path: string): string {
  return `${getApiBaseUrl()}${path.startsWith("/") ? path : `/${path}`}`;
}

export async function getProviders(): Promise<ProvidersResponse> {
  return await httpJson(apiUrl("/api/providers"));
}

export async function getHealth(): Promise<HealthResponse> {
  return await httpJson(apiUrl("/api/health"));
}

export async function listSkills(params?: {
  loaded_only?: boolean;
  enabled_only?: boolean;
}): Promise<{ skills: SkillMetadata[] }> {
  const q = new URLSearchParams();
  if (params?.loaded_only) q.set("loaded_only", "true");
  if (params?.enabled_only) q.set("enabled_only", "true");
  const suffix = q.toString() ? `?${q.toString()}` : "";
  return await httpJson(apiUrl(`/api/skills${suffix}`));
}

export async function getSkill(skillName: string): Promise<{ skill: SkillMetadata }> {
  return await httpJson(apiUrl(`/api/skills/${encodeURIComponent(skillName)}`));
}

export async function loadSkill(skillName: string): Promise<{ success: boolean }> {
  return await httpJson(apiUrl(`/api/skills/${encodeURIComponent(skillName)}/load`), {
    method: "POST",
    body: "{}"
  });
}

export async function unloadSkill(skillName: string): Promise<{ success: boolean }> {
  return await httpJson(apiUrl(`/api/skills/${encodeURIComponent(skillName)}/unload`), {
    method: "POST",
    body: "{}"
  });
}

export async function reloadSkill(skillName: string): Promise<{ success: boolean }> {
  return await httpJson(apiUrl(`/api/skills/${encodeURIComponent(skillName)}/reload`), {
    method: "POST",
    body: "{}"
  });
}

export async function enableSkill(skillName: string): Promise<{ success: boolean }> {
  return await httpJson(apiUrl(`/api/skills/${encodeURIComponent(skillName)}/enable`), {
    method: "POST",
    body: "{}"
  });
}

export async function disableSkill(skillName: string): Promise<{ success: boolean }> {
  return await httpJson(apiUrl(`/api/skills/${encodeURIComponent(skillName)}/disable`), {
    method: "POST",
    body: "{}"
  });
}

export async function deleteSkill(skillName: string): Promise<{ success: boolean; message: string }> {
  return await httpJson(apiUrl(`/api/skills/${encodeURIComponent(skillName)}`), {
    method: "DELETE"
  });
}

export async function createSkill(req: {
  name: string;
  version?: string;
  description: string;
  author?: string;
  timeout?: number;
  tools?: Array<Record<string, any>>;
  parameters?: Array<{
    name: string;
    type?: string;
    required?: boolean;
    description?: string;
    default?: string;
    enum?: string[];
  }>;
  permissions?: Array<{
    resource: string;
    actions: string[];
  }>;
  license?: string;
  documentation?: string;
}): Promise<{ success: boolean; skill_name: string; message: string }> {
  return await httpJson(apiUrl("/api/skills"), {
    method: "POST",
    body: JSON.stringify(req)
  });
}

export async function importSkill(req: {
  source_path: string;
  new_name?: string;
}): Promise<{ success: boolean; skill_name: string; message: string; files_count: number; description: string; tools: any[] }> {
  return await httpJson(apiUrl("/api/skills/import"), {
    method: "POST",
    body: JSON.stringify(req)
  });
}

export async function uploadSkill(file: File, newName?: string): Promise<{ success: boolean; skill_name: string; message: string; files_count: number; description: string; tools: any[] }> {
  const formData = new FormData();
  formData.append("file", file);
  if (newName) {
    formData.append("new_name", newName);
  }

  const response = await fetch(apiUrl("/api/skills/import/upload"), {
    method: "POST",
    body: formData,
    // 注意：浏览器会自动设置 Content-Type 为 multipart/form-data，并正确生成 boundary
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Upload failed with status ${response.status}`);
  }

  return await response.json();
}

export async function listClaudeSkills(): Promise<{ root: string; skills: ClaudeSkillInfo[] }> {
  return await httpJson(apiUrl("/api/skills/claude"));
}

export async function listTools(): Promise<{ tools: ToolDefinition[] }> {
  return await httpJson(apiUrl("/api/tools"));
}

export async function executeSkill(req: ExecuteSkillRequest): Promise<ExecuteSkillResponse> {
  return await httpJson(apiUrl("/api/skills/execute"), {
    method: "POST",
    body: JSON.stringify(req),
    timeoutMs: (req.timeout ?? 0) ? (req.timeout as number) * 1000 + 2000 : 35_000
  });
}

export async function runAgent(req: AgentRunRequest): Promise<AgentRunResponse> {
  return await httpJson(apiUrl("/api/agent/run"), {
    method: "POST",
    body: JSON.stringify(req),
    timeoutMs: 125_000
  });
}

export async function getExecutions(params?: {
  skill_name?: string;
  limit?: number;
}): Promise<{ records: ExecutionRecord[] }> {
  const q = new URLSearchParams();
  if (params?.skill_name) q.set("skill_name", params.skill_name);
  if (params?.limit != null) q.set("limit", String(params.limit));
  const suffix = q.toString() ? `?${q.toString()}` : "";
  return await httpJson(apiUrl(`/api/executions${suffix}`));
}

