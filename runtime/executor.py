"""技能执行模块 - 支持超时、错误处理和审计日志。"""

import asyncio
import uuid
import time
import traceback
from typing import Any, Dict, List, Optional, Callable
from datetime import datetime
from dataclasses import asdict
import logging

from .registry import SkillRegistry
from .models import ExecutionRecord

logger = logging.getLogger(__name__)


class ExecutionTimeoutError(Exception):
    """当技能执行超时时抛出。"""
    pass


class ExecutionError(Exception):
    """当技能执行失败时抛出。"""
    pass


class PermissionDeniedError(Exception):
    """当由于权限而拒绝技能执行时抛出。"""
    pass


class SkillExecutor:
    """
    执行具有适当错误处理、超时和审计的技能。

    特性：
    - 超时强制执行
    - 错误处理和恢复
    - 审计日志
    - 权限检查
    - 参数验证
    - 结果转换
    """

    def __init__(
        self,
        registry: SkillRegistry,
        default_timeout: int = 30,
        enable_audit_log: bool = True
    ):
        """
        初始化技能执行器。

        Args:
            registry: 技能注册表实例
            default_timeout: 技能执行的默认超时时间（秒）
            enable_audit_log: 是否启用审计日志
        """
        self.registry = registry
        self.default_timeout = default_timeout
        self.enable_audit_log = enable_audit_log
        self._audit_log: List[Dict[str, Any]] = []
        self._hooks: Dict[str, List[Callable]] = {
            "before": [],
            "after": [],
            "error": []
        }

    def register_hook(
        self,
        event: str,
        callback: Callable
    ) -> None:
        """
        注册执行事件的钩子。

        Args:
            event: 事件类型（'before'、'after'、'error'）
            callback: 异步回调函数
        """
        if event in self._hooks:
            self._hooks[event].append(callback)
        else:
            raise ValueError(f"无效的钩子事件: {event}")

    async def _execute_hooks(self, event: str, context: Dict[str, Any]) -> None:
        """执行事件的所有注册钩子。"""
        for hook in self._hooks.get(event, []):
            try:
                if asyncio.iscoroutinefunction(hook):
                    await hook(context)
                else:
                    hook(context)
            except Exception as e:
                logger.error(f"钩子 '{event}' 失败: {e}")

    async def execute(
        self,
        skill_name: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any] = None,
        timeout: Optional[int] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        使用给定参数执行技能。

        Args:
            skill_name: 要执行的技能名称
            parameters: 技能的输入参数
            context: 可选的执行上下文
            timeout: 覆盖超时时间（秒）
            user_id: 用于审计的可选用户 ID
            session_id: 用于跟踪的可选会话 ID

        Returns:
            执行结果字典

        Raises:
            ExecutionError: 如果技能不存在或未加载
            PermissionDeniedError: 如果不允许执行
            ExecutionTimeoutError: 如果执行超时
        """
        execution_id = str(uuid.uuid4())
        started_at = time.time()
        started_at_iso = datetime.utcnow().isoformat()

        context = context or {}
        execution_context = {
            "skill_name": skill_name,
            "parameters": parameters,
            "context": context,
            "user_id": user_id,
            "session_id": session_id,
            "execution_id": execution_id
        }

        # 检查技能是否存在且已加载
        skill_metadata = self.registry.get_skill(skill_name)
        if not skill_metadata:
            raise ExecutionError(f"技能 '{skill_name}' 未注册")

        if not skill_metadata.loaded:
            # 尝试加载它
            await self.registry.load_skill(skill_name)
            if not skill_metadata.loaded:
                raise ExecutionError(f"技能 '{skill_name}' 未加载且无法加载")

        if not skill_metadata.enabled:
            raise PermissionDeniedError(f"技能 '{skill_name}' 已禁用")

        # 检查权限
        if not self._check_permissions(skill_metadata, user_id, context):
            raise PermissionDeniedError(f"技能 '{skill_name}' 权限被拒绝")

        # 验证参数
        validation_errors = self._validate_parameters(skill_metadata, parameters)
        if validation_errors:
            raise ExecutionError(
                f"参数验证失败: {'; '.join(validation_errors)}"
            )

        # 确定超时时间
        exec_timeout = timeout or skill_metadata.timeout or self.default_timeout

        # 执行前置钩子
        await self._execute_hooks("before", execution_context)

        try:
            # 获取处理程序（如有需要则尝试懒加载一次，以修复“loaded 标记与实际实例不同步”的情况）
            handler = self.registry.get_handler(skill_name)
            if handler is None:
                # 某些情况下数据库中的 loaded 标记可能为 True，
                # 但当前进程尚未真正加载 handler 实例，这里做一次兜底加载。
                await self.registry.load_skill(skill_name)
                handler = self.registry.get_handler(skill_name)
                if handler is None:
                    raise ExecutionError(f"技能 '{skill_name}' 的处理程序不可用")

            # 执行并设置超时
            result = await asyncio.wait_for(
                self._run_handler(handler, parameters, context),
                timeout=exec_timeout
            )

            completed_at = time.time()
            duration_ms = (completed_at - started_at) * 1000

            # 创建执行记录
            record = ExecutionRecord(
                skill_name=skill_name,
                execution_id=execution_id,
                started_at=started_at_iso,
                completed_at=datetime.utcnow().isoformat(),
                duration_ms=duration_ms,
                success=True,
                parameters=parameters,
                result=result
            )
            self.registry.record_execution(record)

            # 执行后置钩子
            execution_context["result"] = result
            execution_context["duration_ms"] = duration_ms
            await self._execute_hooks("after", execution_context)

            # 审计日志
            if self.enable_audit_log:
                self._add_audit_log({
                    "execution_id": execution_id,
                    "skill_name": skill_name,
                    "user_id": user_id,
                    "session_id": session_id,
                    "started_at": started_at_iso,
                    "completed_at": datetime.utcnow().isoformat(),
                    "duration_ms": duration_ms,
                    "success": True,
                    "parameters": self._sanitize_parameters(parameters)
                })

            logger.info(
                f"执行技能 '{skill_name}' 耗时 {duration_ms:.2f}ms "
                f"(执行ID: {execution_id})"
            )

            return {
                "success": True,
                "execution_id": execution_id,
                "result": result,
                "duration_ms": duration_ms,
                "skill_name": skill_name
            }

        except asyncio.TimeoutError:
            duration_ms = (time.time() - started_at) * 1000
            error_msg = f"技能 '{skill_name}' 在 {exec_timeout}s 后执行超时"

            record = ExecutionRecord(
                skill_name=skill_name,
                execution_id=execution_id,
                started_at=started_at_iso,
                completed_at=datetime.utcnow().isoformat(),
                duration_ms=duration_ms,
                success=False,
                error=error_msg,
                parameters=parameters
            )
            self.registry.record_execution(record)

            execution_context["error"] = error_msg
            execution_context["duration_ms"] = duration_ms
            await self._execute_hooks("error", execution_context)

            logger.error(f"{error_msg} (执行ID: {execution_id})")
            raise ExecutionTimeoutError(error_msg)

        except Exception as e:
            duration_ms = (time.time() - started_at) * 1000
            error_msg = f"技能 '{skill_name}' 执行失败: {str(e)}"

            record = ExecutionRecord(
                skill_name=skill_name,
                execution_id=execution_id,
                started_at=started_at_iso,
                completed_at=datetime.utcnow().isoformat(),
                duration_ms=duration_ms,
                success=False,
                error=error_msg,
                parameters=parameters,
                traceback=traceback.format_exc()
            )
            self.registry.record_execution(record)

            execution_context["error"] = error_msg
            execution_context["exception"] = e
            execution_context["duration_ms"] = duration_ms
            await self._execute_hooks("error", execution_context)

            logger.error(f"{error_msg} (执行ID: {execution_id})")
            raise ExecutionError(error_msg) from e

    async def _run_handler(
        self,
        handler: Any,
        parameters: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """运行处理程序的 execute 方法。"""
        if hasattr(handler, 'execute'):
            method = handler.execute
        else:
            raise ExecutionError("处理程序没有 'execute' 方法")

        if asyncio.iscoroutinefunction(method):
            return await method(parameters, context)
        else:
            # 在线程池中运行同步方法
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None,
                lambda: method(parameters, context)
            )

    def _check_permissions(
        self,
        skill_metadata,
        user_id: Optional[str],
        context: Dict[str, Any]
    ) -> bool:
        """检查用户是否有权限执行此技能。"""
        # 目前，始终允许。在生产环境中，实现实际的权限检查。
        # 这可以与 IAM 系统集成或检查用户角色。
        return True

    def _validate_parameters(
        self,
        skill_metadata,
        parameters: Dict[str, Any]
    ) -> List[str]:
        """根据技能架构验证参数。"""
        errors = []

        for param_def in skill_metadata.parameters:
            param_name = param_def["name"]
            param_type = param_def["type"]
            is_required = param_def.get("required", False)

            if is_required and param_name not in parameters:
                errors.append(f"缺少必需参数 '{param_name}'")
                continue

            if param_name in parameters:
                value = parameters[param_name]
                if not self._check_type(value, param_type):
                    errors.append(
                        f"参数 '{param_name}' 必须是 '{param_type}' 类型"
                    )

                # 检查枚举值
                if "enum" in param_def and value not in param_def["enum"]:
                    errors.append(
                        f"参数 '{param_name}' 必须是以下之一: {param_def['enum']}"
                    )

        return errors

    def _check_type(self, value: Any, expected_type: str) -> bool:
        """检查值是否匹配预期类型。"""
        type_checks = {
            "string": lambda v: isinstance(v, str),
            "number": lambda v: isinstance(v, (int, float)),
            "boolean": lambda v: isinstance(v, bool),
            "array": lambda v: isinstance(v, list),
            "object": lambda v: isinstance(v, dict)
        }
        return type_checks.get(expected_type, lambda v: True)(value)

    def _dummy_value_for_type(self, expected_type: str) -> Any:
        """
        为给定的 schema 类型生成一个占位测试值。

        用于 smoke test，以尽量不依赖真实业务参数就能跑通一次 handler.execute。
        """
        mapping = {
            "string": "test",
            "number": 0,
            "boolean": False,
            "array": [],
            "object": {},
        }
        return mapping.get(expected_type, None)

    def _sanitize_parameters(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """清理参数以进行审计日志（删除敏感数据）。"""
        sensitive_keys = {"password", "token", "secret", "api_key", "apikey"}
        sanitized = {}

        for key, value in parameters.items():
            if key.lower() in sensitive_keys:
                sanitized[key] = "***已编辑***"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_parameters(value)
            else:
                sanitized[key] = value

        return sanitized

    def _add_audit_log(self, entry: Dict[str, Any]) -> None:
        """向审计日志添加条目。"""
        self._audit_log.append(entry)

    def get_audit_log(
        self,
        limit: int = 100,
        user_id: Optional[str] = None,
        skill_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """获取带有可选过滤的审计日志条目。"""
        log = self._audit_log

        if user_id:
            log = [e for e in log if e.get("user_id") == user_id]

        if skill_name:
            log = [e for e in log if e.get("skill_name") == skill_name]

        return log[-limit:]

    def clear_audit_log(self) -> None:
        """清除审计日志。"""
        self._audit_log.clear()

    async def smoke_test(
        self,
        skill_name: str,
        timeout: Optional[int] = 5,
    ) -> Dict[str, Any]:
        """
        对指定技能执行一次轻量级的测试调用（smoke test）。

        特性：
        - 使用 schema 中定义的参数，自动构造占位参数值
        - 使用较小超时时间，避免长时间阻塞
        - 不抛出异常，而是返回 {success: bool, error: Optional[str]}

        注意：这不会覆盖真实业务侧的集成测试，只用于在导入/初始化阶段
        提前发现明显的 handler 级错误（如 import 失败、参数类型不匹配等）。
        """
        # 获取元数据
        skill_metadata = self.registry.get_skill(skill_name)
        if not skill_metadata:
            return {
                "success": False,
                "error": f"技能 '{skill_name}' 未注册，无法执行 smoke test",
            }

        # 确保已加载 handler
        if not skill_metadata.loaded:
            loaded = await self.registry.load_skill(skill_name)
            if not loaded:
                return {
                    "success": False,
                    "error": f"技能 '{skill_name}' 未能成功加载，无法执行 smoke test",
                }

        # 基于 schema 构造占位参数
        dummy_params: Dict[str, Any] = {}
        for param_def in getattr(skill_metadata, "parameters", []) or []:
            if not isinstance(param_def, dict):
                continue

            name = param_def.get("name")
            if not name:
                continue

            param_type = str(param_def.get("type", "string"))
            enum_values = param_def.get("enum")

            if isinstance(enum_values, list) and enum_values:
                # 如果有枚举约束，优先取第一个枚举值，避免因占位值不在枚举内导致失败
                value = enum_values[0]
            else:
                value = self._dummy_value_for_type(param_type)

            dummy_params[name] = value

        # 运行一次 execute，使用较短超时时间和系统用户标识
        try:
            await self.execute(
                skill_name,
                dummy_params,
                context={"_mode": "smoke_test"},
                timeout=timeout or 5,
                user_id="__system__",
                session_id="__smoke_test__",
            )
            return {
                "success": True,
                "error": None,
            }
        except ExecutionTimeoutError as e:
            return {
                "success": False,
                "error": str(e),
            }
        except PermissionDeniedError as e:
            return {
                "success": False,
                "error": str(e),
            }
        except ExecutionError as e:
            return {
                "success": False,
                "error": str(e),
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"未知错误: {e}",
            }
