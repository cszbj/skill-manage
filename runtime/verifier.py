"""
Skill 验证器 - 自动验证 skill 是否可以被模型调用并返回正确结果

验证策略：
1. 测试 action=info（确认 skill 可响应）
2. 对每个非 info 的 action，尝试调用并检查返回结果
3. 区分"占位符错误"和"真正业务错误"
4. 根据验证结果分类：A(全部通过) / B(部分通过/有外部依赖) / C(全部失败)
"""

import asyncio
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
import logging

from .executor import SkillExecutor

logger = logging.getLogger(__name__)


class SkillVerifier:
    """
    验证 skill 是否真正可用
    
    分类标准：
    - A: 所有 action 都能成功调用并返回正确结果（不是占位符）
    - B: 部分 action 成功，或需要外部依赖（网络/数据库等）
    - C: 所有 action 都失败，或只有占位符实现
    """

    # 占位符错误关键词（用于识别未实现的 action）
    PLACEHOLDER_ERRORS = [
        "not yet implemented",
        "please refer",
        "todo:",
        "not implemented",
        "unknown action",
    ]

    def __init__(self, executor: SkillExecutor):
        self.executor = executor

    async def verify_skill(
        self,
        skill_name: str,
        timeout: int = 10,
    ) -> Dict[str, Any]:
        """
        验证 skill 是否可以被模型调用并返回正确结果
        
        Args:
            skill_name: 要验证的 skill 名称
            timeout: 每次 action 调用的超时时间（秒）
            
        Returns:
            {
                "success": bool,  # 验证是否通过（至少有一个 action 成功且非占位符）
                "category": "A" | "B" | "C",
                "tested_actions": [...],  # 测试过的 action 列表
                "results": {
                    "action_name": {
                        "success": bool,
                        "error": "...",
                        "is_placeholder": bool,  # 是否是占位符实现
                        "has_result": bool,  # 是否有实际返回结果
                    }
                },
                "summary": "..."  # 验证摘要
            }
        """
        # 获取 skill 元数据
        metadata = self.executor.registry.get_skill(skill_name)
        if not metadata:
            return {
                "success": False,
                "category": "C",
                "tested_actions": [],
                "results": {},
                "summary": f"Skill '{skill_name}' not found in registry",
            }

        # 确保 handler 已加载
        if not metadata.loaded:
            loaded = await self.executor.registry.load_skill(skill_name)
            if not loaded:
                return {
                    "success": False,
                    "category": "C",
                    "tested_actions": [],
                    "results": {},
                    "summary": f"Failed to load handler for '{skill_name}'",
                }

        # 提取可用的 actions
        available_actions = self._extract_available_actions(metadata)

        if not available_actions:
            return {
                "success": False,
                "category": "C",
                "tested_actions": [],
                "results": {},
                "summary": "No available actions found in skill",
            }

        # 测试每个 action
        results: Dict[str, Any] = {}
        passed_count = 0
        placeholder_count = 0
        failed_count = 0

        for action in available_actions:
            result = await self._test_action(skill_name, action, timeout)
            results[action] = result

            if result.get("success") and not result.get("is_placeholder"):
                passed_count += 1
            elif result.get("is_placeholder"):
                placeholder_count += 1
            else:
                failed_count += 1

        # 根据测试结果分类
        category = self._determine_category(
            passed_count=passed_count,
            placeholder_count=placeholder_count,
            failed_count=failed_count,
            total_actions=len(available_actions),
        )

        # 判断验证是否通过（至少一个非占位符成功）
        success = passed_count > 0

        # 生成摘要
        summary = self._generate_summary(
            skill_name=skill_name,
            passed_count=passed_count,
            placeholder_count=placeholder_count,
            failed_count=failed_count,
            total_actions=len(available_actions),
            category=category,
        )

        return {
            "success": success,
            "category": category,
            "tested_actions": available_actions,
            "results": results,
            "summary": summary,
        }

    def _extract_available_actions(self, metadata) -> List[str]:
        """从 metadata 中提取可用的 actions 列表"""
        # 优先从 parameters 中的 action 枚举获取
        parameters = getattr(metadata, "parameters", []) or []
        for param in parameters:
            if isinstance(param, dict) and param.get("name") == "action":
                enum_vals = param.get("enum")
                if isinstance(enum_vals, list) and enum_vals:
                    return enum_vals

        # 回退：检查 skill.yaml 中的 tools 定义
        tools = getattr(metadata, "tools", []) or []
        if tools:
            return [t.get("name") for t in tools if isinstance(t, dict) and t.get("name")]

        # 最保守：只有 info
        return ["info"]

    async def _test_action(
        self,
        skill_name: str,
        action: str,
        timeout: int,
    ) -> Dict[str, Any]:
        """
        测试单个 action
        
        Returns:
            {
                "success": bool,
                "error": "...",
                "is_placeholder": bool,  # True if returned placeholder error
                "has_result": bool,       # True if returned real result
                "response": {...}        # 原始响应
            }
        """
        # 构造测试参数
        test_params = {"action": action}

        try:
            response = await self.executor.execute(
                skill_name,
                test_params,
                context={"_mode": "verification", "_action": action},
                timeout=timeout,
                user_id="__verifier__",
                session_id="__skill_verify__",
            )
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "is_placeholder": False,
                "has_result": False,
                "response": None,
            }

        # 检查响应
        if not isinstance(response, dict):
            return {
                "success": False,
                "error": f"Invalid response type: {type(response)}",
                "is_placeholder": False,
                "has_result": False,
                "response": response,
            }

        # 判断是否成功
        is_success = response.get("success", False)

        # 判断是否是占位符错误
        error_msg = response.get("error", "") or ""
        is_placeholder = any(
            keyword in error_msg.lower()
            for keyword in self.PLACEHOLDER_ERRORS
        )

        # 判断是否有实际结果（不是简单返回 info）
        has_result = False
        if is_success:
            # 如果返回了 message 字段且不是默认的 info 提示就算有结果
            msg = response.get("message", "")
            if msg and "skill" in msg.lower():
                has_result = True

        return {
            "success": is_success,
            "error": error_msg if not is_success else None,
            "is_placeholder": is_placeholder,
            "has_result": has_result,
            "response": response,
        }

    def _determine_category(
        self,
        passed_count: int,
        placeholder_count: int,
        failed_count: int,
        total_actions: int,
    ) -> str:
        """
        根据测试结果确定分类
        
        - A: 全部通过（非占位符）或者大部分通过
        - B: 部分通过（有占位符或失败，但至少有一些能跑）
        - C: 全部失败（且不是“仅占位符骨架”）
        """
        if passed_count > 0 and placeholder_count == 0 and failed_count == 0:
            # 全部成功，无占位符
            return "A"
        
        if passed_count > 0:
            # 至少有一些成功
            return "B"
        
        if placeholder_count > 0 and failed_count == 0:
            # 只有占位符骨架：有结构但未实现，属于 B（待完善）
            return "B"
        
        if failed_count > 0:
            # 全部失败
            return "C"
        
        return "C"

    def _generate_summary(
        self,
        skill_name: str,
        passed_count: int,
        placeholder_count: int,
        failed_count: int,
        total_actions: int,
        category: str,
    ) -> str:
        """生成验证摘要"""
        parts = []
        parts.append(f"Category: {category}")
        
        if passed_count > 0:
            parts.append(f"{passed_count}/{total_actions} passed")
        
        if placeholder_count > 0:
            parts.append(f"{placeholder_count} placeholder(s)")
        
        if failed_count > 0:
            parts.append(f"{failed_count} failed")
        
        return f"[{skill_name}] {'; '.join(parts)}"


async def verify_skill_quick(skill_name: str, executor: SkillExecutor) -> Tuple[bool, str]:
    """
    快速验证 skill（只测试 info action）
    
    Returns:
        (success, category)
    """
    verifier = SkillVerifier(executor)
    result = await verifier.verify_skill(skill_name, timeout=5)
    return result.get("success", False), result.get("category", "C")
