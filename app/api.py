'''Web API 服务器 - 为前端提供 REST API'''

import asyncio
import os
import sys
import logging
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from runtime import SkillRegistry, SkillExecutor
from agent import ToolRouter, AgentOrchestrator, OrchestratorConfig, bash_tool
from llm import create_adapter, list_providers, is_available

# 导入拆分后的模块
from app.models import AgentRunRequest, ExecuteSkillRequest
from app import routes

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 全局应用实例
app_instance: Optional["SkillRuntimeApp"] = None


class SkillRuntimeApp:
    '''运行时应用单例'''

    def __init__(self):
        self.skills_dir = Path(__file__).parent.parent / 'skills'
        self.provider = os.getenv('LLM_PROVIDER', 'glm')
        self.api_key = os.getenv('GLM_API_KEY') or os.getenv('OPENAI_API_KEY') or os.getenv('ANTHROPIC_API_KEY')

        if not self.api_key:
            raise ValueError('未设置 LLM API 密钥')

        self.llm = create_adapter(self.provider, api_key=self.api_key)

        self.registry = SkillRegistry(self.skills_dir)
        self.executor = SkillExecutor(self.registry, default_timeout=30, enable_audit_log=True)
        self.router = ToolRouter(self.executor)

        bash = bash_tool.get_bash_tool()
        self.router.register_builtin_tool(
            name='bash',
            description='Execute shell commands. Use this when you need to run commands like curl, python, grep, etc. Be careful with destructive commands.',
            handler=bash.execute,
            parameters={
                'type': 'object',
                'properties': {
                    'command': {
                        'type': 'string',
                        'description': 'The shell command to execute'
                    },
                    'timeout': {
                        'type': 'number',
                        'description': 'Optional timeout in seconds (default: 30)'
                    }
                },
                'required': ['command']
            }
        )

        self.orchestrator = AgentOrchestrator(
            self.llm,
            self.router,
            OrchestratorConfig(
                max_iterations=10,
                max_tool_calls_per_iteration=5,
                stop_on_first_error=False
            )
        )

        self._initialized = False

    async def initialize(self):
        '''初始化应用'''
        if self._initialized:
            return

        await self.registry.initialize()

        for skill in self.registry.list_skills():
            try:
                await self.registry.load_skill(skill.name)
                self.router.register_tools_from_skill(skill.name)
            except Exception as e:
                logger.warning(f'加载技能 {skill.name} 失败: {e}')

        for skill in self.registry.list_skills():
            if not skill.enabled:
                continue

            try:
                smoke = await self.executor.smoke_test(skill.name)
                if isinstance(smoke, dict) and "success" in smoke:
                    self.registry.update_skill_metadata(
                        skill.name,
                        is_usable=bool(smoke.get("success")),
                    )
            except Exception as e:
                logger.warning(f"Smoke test for skill '{skill.name}' failed during startup: {e}")

        self._initialized = True

    def is_initialized(self) -> bool:
        return self._initialized


def get_app() -> FastAPI:
    '''获取 FastAPI 应用实例'''
    global app_instance

    app = FastAPI(
        title='Enterprise Skill Runtime API',
        version='1.0.0',
        description='企业级技能运行时 API'
    )

    # 添加请求 ID 中间件
    @app.middleware("http")
    async def add_request_id(request, call_next):
        """为每个请求添加 request_id，便于日志追踪"""
        import uuid
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=['*'],
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )

    # API-Key 校验中间件（可选配置）
    _api_key = os.getenv("API_KEY")
    if _api_key:
        @app.middleware("http")
        async def check_api_key(request, call_next):
            """简单的 API-Key 校验，保护高危接口"""
            if request.url.path in {"/", "/docs", "/openapi.json", "/redoc"}:
                return await call_next(request)

            protected_paths = {"/api/skills/import", "/api/skills/import/", "/api/skills/execute", "/api/agent/run"}
            needs_auth = any(request.url.path.startswith(p) for p in protected_paths)

            if needs_auth:
                provided_key = request.headers.get("X-API-Key")
                if provided_key != _api_key:
                    return JSONResponse(
                        status_code=401,
                        content={"detail": "Invalid or missing API key"}
                    )

            return await call_next(request)

    # 初始化应用
    @app.on_event('startup')
    async def startup_event():
        global app_instance
        app_instance = SkillRuntimeApp()
        await app_instance.initialize()

        # 设置各路由模块的应用实例引用
        routes.skills.set_app_instance(app_instance)
        routes.tools.set_app_instance(app_instance)
        routes.execution.set_app_instance(app_instance)

    @app.on_event('shutdown')
    async def shutdown_event():
        global app_instance
        if app_instance:
            await app_instance.registry.shutdown()

    # ========== 系统级 API ==========

    @app.get('/api/providers')
    async def get_providers():
        '''获取可用的 LLM 提供商'''
        if not app_instance:
            raise HTTPException(status_code=503, detail='Service not initialized')

        providers = list_providers()
        current_model = getattr(app_instance.llm, 'model', None)

        return {
            'providers': providers,
            'available': {p: is_available(p) for p in providers},
            'selected': app_instance.provider,
            'model': current_model
        }

    @app.get('/api/health')
    async def get_health():
        '''健康检查'''
        if not app_instance or not app_instance.is_initialized():
            raise HTTPException(status_code=503, detail='Service not initialized')

        health = app_instance.registry.get_health_status()

        skills_meta = app_instance.registry.list_skills()
        usable_count = sum(1 for s in skills_meta if getattr(s, "is_usable", False))
        unusable_count = sum(1 for s in skills_meta if getattr(s, "is_usable", None) is False)
        by_category = {"A": 0, "B": 0, "C": 0}
        for s in skills_meta:
            cat = (getattr(s, "category", None) or "").upper()
            if cat in by_category:
                by_category[cat] += 1

        return {
            'status': 'healthy',
            'provider': app_instance.provider,
            **health,
            'usable_skills': usable_count,
            'unusable_skills': unusable_count,
            'categories': by_category,
        }

    # 注册拆分后的路由
    for router in routes.create_routes():
        app.include_router(router)

    return app


# 创建应用实例
api_app = get_app()


def start_server(host: str = '0.0.0.0', port: int = 8000):
    '''启动 API 服务器'''
    uvicorn.run(
        'app.api:api_app',
        host=host,
        port=port,
        log_level='info'
    )


if __name__ == '__main__':
    start_server()
