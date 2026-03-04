'''路由模块 - API 路由组织'''

from fastapi import APIRouter

# 导入所有路由模块
from app.routes import skills, tools, execution


def create_routes() -> list:
    """
    创建并返回所有路由模块的列表。
    每个路由模块应包含一个 `router` 属性 (APIRouter 实例)。
    """
    return [
        skills.router,
        tools.router,
        execution.router,
    ]
