'''工具相关 API 路由'''

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/tools", tags=["tools"])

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


@router.get("")
async def list_tools():
    '''列出所有可用工具'''
    app = get_app()
    tools = app.router.get_all_tools()
    return {"tools": tools}
