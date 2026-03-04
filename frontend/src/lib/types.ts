export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };

export type SkillParamDef = {
  name: string;
  type: "string" | "number" | "boolean" | "array" | "object" | string;
  required?: boolean;
  description?: string;
  enum?: Array<string | number | boolean>;
  default?: Json;
};

export type SkillToolDef = {
  name: string;
  description?: string;
  parameters?: SkillParamDef[];
};

export type SkillMetadata = {
  name: string;
  version: string;
  description: string;
  author?: string | null;
  note_zh?: string | null;
  timeout: number;
  parameters: SkillParamDef[];
  tools: Array<Record<string, any>>;
  permissions: Array<Record<string, any>>;
  dependencies: string[];
  registered_at: string;
  loaded: boolean;
  enabled: boolean;
  // 运行时扩展元信息（后端可能返回）
  format?: string;
  source_type?: string | null;
  source_uri?: string | null;
  is_usable?: boolean;
  // 技能类型分级：A/B/C
  category?: string | null;
};

export type ExecutionRecord = {
  skill_name: string;
  execution_id: string;
  started_at: string;
  completed_at?: string | null;
  duration_ms?: number | null;
  success: boolean;
  error?: string | null;
  traceback?: string | null;
  parameters: Record<string, any>;
  result?: Record<string, any> | null;
};

export type ToolDefinition = {
  name: string;
  description: string;
  parameters: {
    type: "object";
    properties: Record<string, any>;
    required: string[];
  };
};

export type ProvidersResponse = {
  providers: string[];
  available: Record<string, boolean>;
  selected: string;
  model?: string | null;
};

export type HealthResponse = {
  total_skills: number;
  loaded_skills: number;
  enabled_skills: number;
  execution_records: number;
  skills: Record<
    string,
    {
      loaded: boolean;
      enabled: boolean;
      version: string;
      // 以下字段由后端在健康检查中追加，前端使用时需做好可选处理
      category?: string;
      is_usable?: boolean;
    }
  >;
  // 新增的整体统计字段（向后兼容：前端可选使用）
  usable_skills?: number;
  unusable_skills?: number;
  categories?: {
    A?: number;
    B?: number;
    C?: number;
  };
};

export type ClaudeSkillInfo = {
  name: string;
  path: string;
  has_skill_yaml: boolean;
  description?: string | null;
  author?: string | null;
  version?: string | null;
};

export type ExecuteSkillRequest = {
  skill_name: string;
  parameters: Record<string, any>;
  context?: Record<string, any> | null;
  timeout?: number | null;
  user_id?: string | null;
  session_id?: string | null;
};

export type ExecuteSkillResponse = {
  success: boolean;
  execution_id?: string;
  result?: any;
  duration_ms?: number;
  skill_name?: string;
};

export type AgentRunRequest = {
  prompt: string;
  system_prompt?: string | null;
  context?: Record<string, any> | null;
};

export type AgentRunResponse = {
  success: boolean;
  error?: string;
  conversation_id?: string;
  started_at?: string;
  completed_at?: string;
  iterations?: number;
  tool_calls_count?: number;
  response?: any;
  tool_calls?: any[];
  messages?: any[];
};

