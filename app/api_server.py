"""
HTTP API server for Enterprise Skill Runtime.

This wraps the existing CLI-oriented SkillRuntimeApp with a thin FastAPI layer,
so a web frontend can:
- list skills/tools
- execute a skill
- run the agent (tool-calling)
- inspect health and execution history
"""

from __future__ import annotations

import os
import asyncio
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Optional .env support
try:
    from dotenv import load_dotenv  # type: ignore

    load_dotenv()
except Exception:
    pass

from runtime import SkillRegistry, SkillExecutor
from agent import ToolRouter, AgentOrchestrator, OrchestratorConfig, bash_tool
from llm import create_adapter, list_providers, is_available


class SkillExecuteRequest(BaseModel):
    skill_name: str = Field(..., description="Skill name (directory name under /skills)")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    context: Optional[Dict[str, Any]] = None
    timeout: Optional[int] = Field(default=None, ge=1, le=300)
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class AgentRunRequest(BaseModel):
    prompt: str
    system_prompt: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class SkillRuntimeService:
    """
    Lazily-initialized runtime singleton for the API process.
    """

    def __init__(
        self,
        skills_dir: Optional[Path] = None,
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
    ):
        self.skills_dir = Path(skills_dir or Path(__file__).parent.parent / "skills")
        self.llm_provider = (llm_provider or os.getenv("SKLL_LLM_PROVIDER") or "anthropic").lower()
        self.llm_model = llm_model or os.getenv("SKLL_LLM_MODEL")

        self._lock = asyncio.Lock()
        self._initialized = False

        # Construct core runtime pieces
        if not is_available(self.llm_provider):
            available = [p for p in list_providers() if is_available(p)]
            raise ValueError(
                f"LLM provider '{self.llm_provider}' is not available. "
                f"Available providers: {', '.join(available)}"
            )

        llm_config: Dict[str, Any] = {}
        if self.llm_model:
            llm_config["model"] = self.llm_model

        self.llm = create_adapter(self.llm_provider, **llm_config)
        self.registry = SkillRegistry(self.skills_dir)
        self.executor = SkillExecutor(self.registry, default_timeout=30, enable_audit_log=True)
        self.router = ToolRouter(self.executor)

        # Register built-in tools (bash, etc.)
        bash = bash_tool.get_bash_tool()
        self.router.register_builtin_tool(
            name="bash",
            description="Execute shell commands. Use this when you need to run commands like curl, python, grep, etc. Be careful with destructive commands.",
            handler=bash.execute,
            parameters={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute"
                    },
                    "timeout": {
                        "type": "number",
                        "description": "Optional timeout in seconds (default: 30)"
                    }
                },
                "required": ["command"]
            }
        )

        self.orchestrator = AgentOrchestrator(
            self.llm,
            self.router,
            OrchestratorConfig(
                max_iterations=10,
                max_tool_calls_per_iteration=5,
                stop_on_first_error=False,
            ),
        )

    async def initialize(self) -> None:
        async with self._lock:
            if self._initialized:
                return

            await self.registry.initialize()
            for skill in self.registry.list_skills():
                loaded = await self.registry.load_skill(skill.name)
                if loaded:
                    self.router.register_tools_from_skill(skill.name)
            self._initialized = True


def create_app() -> FastAPI:
    app = FastAPI(title="Enterprise Skill Runtime API", version="0.1.0")

    # CORS for local dev frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("SKLL_CORS_ORIGINS", "http://localhost:5173").split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    service = SkillRuntimeService()

    @app.on_event("startup")
    async def _startup() -> None:
        await service.initialize()

    @app.get("/api/providers")
    async def get_providers() -> Dict[str, Any]:
        providers = list_providers()
        return {
            "providers": providers,
            "available": {p: is_available(p) for p in providers},
            "selected": service.llm_provider,
            "model": service.llm_model,
        }

    @app.get("/api/health")
    async def get_health() -> Dict[str, Any]:
        return service.registry.get_health_status()

    @app.get("/api/skills")
    async def list_skills(
        loaded_only: bool = Query(False),
        enabled_only: bool = Query(False),
    ) -> Dict[str, Any]:
        skills = service.registry.list_skills(loaded_only=loaded_only, enabled_only=enabled_only)
        return {"skills": [asdict(s) for s in skills]}

    @app.get("/api/skills/{skill_name}")
    async def get_skill(skill_name: str) -> Dict[str, Any]:
        skill = service.registry.get_skill(skill_name)
        if not skill:
            raise HTTPException(status_code=404, detail=f"Skill '{skill_name}' not found")
        return {"skill": asdict(skill)}

    @app.post("/api/skills/{skill_name}/load")
    async def load_skill(skill_name: str) -> Dict[str, Any]:
        ok = await service.registry.load_skill(skill_name)
        if ok:
            service.router.register_tools_from_skill(skill_name)
        return {"success": ok}

    @app.post("/api/skills/{skill_name}/unload")
    async def unload_skill(skill_name: str) -> Dict[str, Any]:
        ok = await service.registry.unload_skill(skill_name)
        if ok:
            service.router.unregister_tools_from_skill(skill_name)
        return {"success": ok}

    @app.post("/api/skills/{skill_name}/reload")
    async def reload_skill(skill_name: str) -> Dict[str, Any]:
        ok = await service.registry.reload_skill(skill_name)
        if ok:
            service.router.unregister_tools_from_skill(skill_name)
            service.router.register_tools_from_skill(skill_name)
        return {"success": ok}

    @app.post("/api/skills/{skill_name}/enable")
    async def enable_skill(skill_name: str) -> Dict[str, Any]:
        ok = service.registry.enable_skill(skill_name)
        return {"success": ok}

    @app.post("/api/skills/{skill_name}/disable")
    async def disable_skill(skill_name: str) -> Dict[str, Any]:
        ok = service.registry.disable_skill(skill_name)
        return {"success": ok}

    @app.get("/api/tools")
    async def list_tools() -> Dict[str, Any]:
        return {"tools": service.router.get_all_tools()}

    @app.post("/api/skills/execute")
    async def execute_skill(req: SkillExecuteRequest) -> Dict[str, Any]:
        try:
            return await service.executor.execute(
                req.skill_name,
                req.parameters,
                context=req.context,
                timeout=req.timeout,
                user_id=req.user_id,
                session_id=req.session_id,
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.post("/api/agent/run")
    async def run_agent(req: AgentRunRequest) -> Dict[str, Any]:
        try:
            return await service.orchestrator.run(
                prompt=req.prompt,
                context=req.context,
                system_prompt=req.system_prompt,
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.get("/api/executions")
    async def get_executions(
        skill_name: Optional[str] = None,
        limit: int = Query(100, ge=1, le=1000),
    ) -> Dict[str, Any]:
        records = service.registry.get_execution_history(skill_name=skill_name, limit=limit)
        return {"records": [asdict(r) for r in records]}

    return app


app = create_app()

