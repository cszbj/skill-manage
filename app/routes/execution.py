'''执行相关 API 路由'''

from typing import Optional
from fastapi import APIRouter, HTTPException

from app.models import AgentRunRequest, ExecuteSkillRequest

router = APIRouter(prefix="/api", tags=["execution"])

# 全局应用实例引用
_app_instance = None


def set_app_instance(app):
    """设置全局应用实例引用"""
    global _app_instance
    _app_instance = app


def get_app():
    """获取全局应用实例"""
    if not _app_instance:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return _app_instance


@router.post("/skills/execute")
async def execute_skill(req: ExecuteSkillRequest):
    '''执行技能'''
    app = get_app()

    try:
        result = await app.executor.execute(
            req.skill_name,
            req.parameters,
            req.context,
            timeout=req.timeout
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agent/run")
async def run_agent(req: AgentRunRequest):
    '''运行代理'''
    app = get_app()

    try:
        result = await app.orchestrator.run(
            req.prompt,
            req.context,
            req.system_prompt
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/executions")
async def get_executions(
    skill_name: Optional[str] = None,
    limit: Optional[int] = 100,
    offset: int = 0
):
    '''获取执行历史'''
    app = get_app()

    records = app.registry.get_execution_history(
        skill_name=skill_name,
        limit=limit,
        offset=offset
    )

    total_count = app.registry.storage.get_execution_count(skill_name=skill_name)

    return {
        "records": [
            {
                "skill_name": r.skill_name,
                "execution_id": r.execution_id,
                "started_at": r.started_at,
                "completed_at": r.completed_at,
                "duration_ms": r.duration_ms,
                "success": r.success,
                "error": r.error,
                "traceback": r.traceback,
                "parameters": r.parameters,
                "result": r.result,
            }
            for r in records
        ],
        "total": total_count,
        "limit": limit,
        "offset": offset
    }
