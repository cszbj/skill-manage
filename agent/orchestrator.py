"""多步骤代理编排器 - 用于工具调用工作流。"""

import uuid
import json
from typing import Any, Dict, List, Optional, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class OrchestratorConfig:
    """代理编排器的配置。"""

    def __init__(
        self,
        max_iterations: int = 10,
        max_tool_calls_per_iteration: int = 5,
        thinking_budget: Optional[int] = None,
        require_confirmation: bool = False,
        stop_on_first_error: bool = False
    ):
        """
        初始化编排器配置。

        Args:
            max_iterations: 最大推理迭代次数
            max_tool_calls_per_iteration: 每次迭代的最大工具调用次数
            thinking_budget: 可选的思考 token 预算
            require_confirmation: 需要用户确认工具调用
            stop_on_first_error: 在第一个错误时停止
        """
        self.max_iterations = max_iterations
        self.max_tool_calls_per_iteration = max_tool_calls_per_iteration
        self.thinking_budget = thinking_budget
        self.require_confirmation = require_confirmation
        self.stop_on_first_error = stop_on_first_error


class AgentOrchestrator:
    """
    编排具有工具调用的多步骤代理工作流。

    编排器：
    1. 将提示和可用工具发送给 LLM
    2. 处理 LLM 返回的工具调用
    3. 将工具结果发送回 LLM
    4. 重复直到 LLM 提供最终答案
    5. 返回最终响应
    """

    def __init__(
        self,
        llm_adapter,
        router,
        config: OrchestratorConfig = None
    ):
        """
        初始化编排器。

        Args:
            llm_adapter: 要使用的 LLM 适配器
            router: 用于路由工具调用的 ToolRouter
            config: 可选的编排器配置
        """
        self.llm = llm_adapter
        self.router = router
        self.config = config or OrchestratorConfig()

        self._conversation_history: List[Dict[str, Any]] = []
        self._tool_calls_made: List[Dict[str, Any]] = []
        self._confirm_callback: Optional[Callable] = None

    def set_confirmation_callback(self, callback: Callable) -> None:
        """
        设置工具调用确认的回调。

        Args:
            callback: 异步回调，接收 (tool_name, arguments)
                      并返回 True 继续，False 取消
        """
        self._confirm_callback = callback

    async def run(
        self,
        prompt: str,
        context: Dict[str, Any] = None,
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        运行代理编排器。

        Args:
            prompt: 要处理的用户提示
            context: 可选的执行上下文
            system_prompt: 可选的系统提示
            tools: 可用的工具列表

        Returns:
            包含 content、tool_calls 等的最终响应字典
        """
        conversation_id = str(uuid.uuid4())
        started_at = datetime.utcnow().isoformat()

        logger.info(f"开始编排 {conversation_id}")

        # 重置状态
        self._conversation_history = []
        self._tool_calls_made = []

        # 如果没有提供 system_prompt，使用默认的
        if system_prompt is None:
            # 获取可用工具列表用于提示词
            available_tools_list = tools or self.router.get_all_tools()
            tools_summary = "\n".join([f"- {t['name']}: {t.get('description', '')[:60]}" for t in available_tools_list[:10]])
            if len(available_tools_list) > 10:
                tools_summary += f"\n... 还有 {len(available_tools_list) - 10} 个工具可用"
            
            system_prompt = f"""你是一个智能助手，可以使用提供的工具来帮助用户完成任务。

**可用工具**：
{tools_summary}

**重要规则**：
1. **优先使用工具**：当用户请求需要工具才能完成时，必须调用相应的工具
2. **工具调用时机**：在以下情况必须调用工具：
   - 用户询问需要外部数据的问题（如天气、时间、计算等）
   - 用户要求执行操作（如创建文件、搜索、转换等）
   - 用户的问题需要实时信息或动态计算
3. **调用方式**：使用 tool_use 格式调用工具，提供正确的参数
4. **结果处理**：获得工具结果后，用简洁清晰的语言总结并回答用户
5. **避免重复**：不要重复调用相同的工具（除非参数不同）
6. **效率优先**：每次迭代最多调用 2-3 个相关工具，避免不必要的调用

**重要：工作目录和文件路径规则**
- 执行技能相关命令时，必须先 cd 到对应的技能目录：`cd skills/<skill_name>/`
- 所有输出文件必须保存到技能目录下的 output/ 子目录：`skills/<skill_name>/output/`
- 在回复中必须明确显示生成的文件完整路径

例如：
- ✅ 文档已创建：skills/docx/output/test.docx
- ✅ 图片已保存：skills/art/output/ocean_wave.png

**Claude Code 格式技能的特殊处理：**
当你调用一个 Claude Code 格式技能（如 weather、docx 等）时，它会返回 SKILL.md 文档内容。
这是该技能的使用说明，而不是执行结果。你需要：

1. 仔细阅读 SKILL.md 中的说明
2. **关键**：先进入技能目录 `cd skills/<skill_name>/`
3. 按照说明执行命令，确保输出文件保存到 output/ 目录
4. 向用户明确汇报结果和文件路径

执行命令的正确方式：
```bash
cd skills/docx
mkdir -p output
python -c "from docx import Document; doc = Document(); doc.add_paragraph('Hello'); doc.save('output/test.docx')"
```

当你获得工具的结果后，如果仍缺少完成任务的信息，可以继续调用必要的工具；当信息已足够时再给出最终答案。"""

        # 获取可用工具（在构建 system_prompt 之前）
        available_tools = tools or self.router.get_all_tools()
        
        logger.info(f"可用工具数量: {len(available_tools)}")
        logger.debug(f"可用工具列表: {[t['name'] for t in available_tools]}")
        
        # 详细记录每个工具的信息（仅在调试模式下）
        if logger.isEnabledFor(logging.DEBUG):
            for tool in available_tools:
                logger.debug(f"工具 '{tool['name']}': {tool.get('description', '')[:50]}...")

        # 构建消息列表
        messages = [
            {"role": "user", "content": prompt}
        ]

        iteration = 0
        final_response = None
        last_llm_response: Optional[Dict[str, Any]] = None

        # 使用适配器自身的默认超时时间（如果有），避免写死 120 秒
        llm_timeout = getattr(self.llm, "default_timeout", 120)

        while iteration < self.config.max_iterations:
            iteration += 1
            logger.info(f"编排迭代 {iteration}/{self.config.max_iterations}")

            try:
                # 从 LLM 生成响应
                response = await self.llm.generate(
                    messages=messages,
                    tools=available_tools if available_tools else None,
                    system=system_prompt,
                    timeout=llm_timeout,
                )

                # 记录最近一次 LLM 响应
                last_llm_response = response

                # 将助手响应添加到历史记录
                assistant_message = self._format_assistant_message(response)
                messages.append(assistant_message)

                # 检查是否有工具调用
                tool_calls = response.get("tool_calls", [])

                if not tool_calls:
                    # 没有工具调用，这是最终答案
                    final_response = response
                    logger.info("没有工具调用 - 收到最终答案")
                    break

                logger.info(f"处理 {len(tool_calls)} 个工具调用")

                # 处理工具调用
                tool_results = []

                for i, tool_call in enumerate(tool_calls[:self.config.max_tool_calls_per_iteration]):
                    tool_name = tool_call["name"]
                    tool_id = tool_call.get("id", str(uuid.uuid4()))

                    try:
                        # 如果参数是字符串，则解析
                        arguments = tool_call["arguments"]
                        if isinstance(arguments, str):
                            arguments = json.loads(arguments)

                        logger.info(f"工具调用 {i+1}: {tool_name} 参数 {arguments}")

                        # 检查是否需要确认
                        if self.config.require_confirmation and self._confirm_callback:
                            confirmed = await self._confirm_callback(tool_name, arguments)
                            if not confirmed:
                                logger.info(f"工具调用 {tool_name} 被用户拒绝")
                                error_content = json.dumps({"error": "用户拒绝了工具调用"}, ensure_ascii=False)
                                if hasattr(self.llm, 'format_tool_response'):
                                    tool_results.append(self.llm.format_tool_response(tool_id, tool_name, error_content))
                                else:
                                    tool_results.append({
                                        "tool_call_id": tool_id,
                                        "role": "tool",
                                        "name": tool_name,
                                        "content": error_content
                                    })
                                continue

                        # 执行工具
                        result = await self.router.execute_tool_call(
                            tool_name,
                            arguments,
                            context
                        )

                        # 记录工具调用
                        self._tool_calls_made.append({
                            "iteration": iteration,
                            "tool": tool_name,
                            "arguments": arguments,
                            "result": result
                        })

                        # 为 LLM 格式化结果
                        if isinstance(result, dict):
                            # Claude Code (SKILL.md) skills: pass markdown through as plain text (not JSON-escaped)
                            md = None
                            if isinstance(result.get("skill_md_content"), str):
                                md = result.get("skill_md_content")
                            elif isinstance(result.get("result"), dict) and isinstance(result["result"].get("skill_md_content"), str):
                                md = result["result"].get("skill_md_content")
                            result_content = md if md is not None else json.dumps(result, ensure_ascii=False)
                        else:
                            result_content = str(result)

                        # 检查适配器是否有特定的格式化方法
                        if hasattr(self.llm, 'format_tool_response'):
                            tool_result_msg = self.llm.format_tool_response(tool_id, tool_name, result_content)
                        else:
                            # Default: OpenAI-compatible tool result message
                            tool_result_msg = {"role": "tool", "tool_call_id": tool_id, "content": result_content}

                        tool_results.append(tool_result_msg)

                        # 检查错误并配置为停止
                        if not result.get("success", True) and self.config.stop_on_first_error:
                            logger.warning(f"工具调用 {tool_name} 失败且 stop_on_first_error 为 True")
                            # 添加所有结果并中断
                            messages.extend(tool_results)
                            break

                    except Exception as e:
                        logger.error(f"执行工具 {tool_name} 时出错: {e}")
                        error_content = json.dumps({"error": str(e)}, ensure_ascii=False)
                        if hasattr(self.llm, 'format_tool_response'):
                            tool_results.append(self.llm.format_tool_response(tool_id, tool_name, error_content))
                        else:
                            tool_results.append({
                                "tool_call_id": tool_id,
                                "role": "tool",
                                "content": error_content
                            })

                        if self.config.stop_on_first_error:
                            messages.extend(tool_results)
                            break

                # 将工具结果添加到消息
                if tool_results:
                    messages.extend(tool_results)

            except Exception as e:
                logger.error(f"迭代 {iteration} 出错: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "conversation_id": conversation_id
                }

        # 构建最终响应
        completed_at = datetime.utcnow().isoformat()

        if not final_response:
            # 达到最大迭代次数但仍未得到最终答案，进行一次“收束调用”：
            # 禁用工具，仅让模型基于现有消息给出总结性回答。
            try:
                logger.warning("达到最大迭代次数，尝试进行一次不带工具的收束调用以生成最终答案")
                fallback_system_prompt = (
                    system_prompt
                    + "\n\n重要补充：你已经多次调用过工具。现在禁止再调用任何工具，"
                    "请仅根据以上对话和工具结果，用清晰的中文给出最终答案。"
                )
                fallback_response = await self.llm.generate(
                    messages=messages,
                    tools=None,
                    system=fallback_system_prompt,
                    timeout=llm_timeout,
                )
                final_response = fallback_response
                last_llm_response = fallback_response
                logger.info("收束调用成功，已获得最终答案")
            except Exception as e:
                logger.error(f"收束调用失败: {e}")

        if final_response:
            return {
                "success": True,
                "conversation_id": conversation_id,
                "started_at": started_at,
                "completed_at": completed_at,
                "iterations": iteration,
                "tool_calls_count": len(self._tool_calls_made),
                "response": final_response,
                "tool_calls": self._tool_calls_made,
                "messages": messages,
                "stop_reason": (last_llm_response or {}).get("stop_reason"),
            }

        # 既没有正常结束，也未能通过收束调用生成答案，返回错误信息
        return {
            "success": False,
            "conversation_id": conversation_id,
            "started_at": started_at,
            "completed_at": completed_at,
            "error": "达到最大迭代次数而没有最终答案",
            "iterations": iteration,
            "tool_calls_count": len(self._tool_calls_made),
            "tool_calls": self._tool_calls_made,
            "stop_reason": (last_llm_response or {}).get("stop_reason"),
        }

    def _format_assistant_message(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """将 LLM 响应格式化为助手消息。"""
        # Allow adapter/provider-specific formatting (Anthropic requires content blocks; OpenAI requires tool_calls wrapper)
        if hasattr(self.llm, "format_assistant_message"):
            return self.llm.format_assistant_message(response)

        message: Dict[str, Any] = {"role": "assistant"}

        # 添加内容块
        content_blocks = response.get("content", [])
        if content_blocks:
            # 连接文本块
            text_parts = [b.get("text", "") for b in content_blocks if b.get("type") == "text"]
            if text_parts:
                message["content"] = "".join(text_parts)

        # 添加工具调用
        tool_calls = response.get("tool_calls", [])
        if tool_calls:
            if hasattr(self.llm, "format_tool_calls"):
                message["tool_calls"] = self.llm.format_tool_calls(tool_calls)
            else:
                message["tool_calls"] = self._format_openai_tool_calls(tool_calls)

        return message

    def _format_openai_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Format tool calls to OpenAI-compatible chat.completions request schema.

        Our internal/standard tool call format is:
        {"id": "...", "name": "...", "arguments": dict|str}
        """
        formatted: List[Dict[str, Any]] = []
        for tc in tool_calls:
            tc_id = tc.get("id") or str(uuid.uuid4())
            args = tc.get("arguments", {})
            if isinstance(args, str):
                args_str = args
            else:
                args_str = json.dumps(args, ensure_ascii=False)

            formatted.append({
                "id": tc_id,
                "type": "function",
                "function": {"name": tc.get("name", ""), "arguments": args_str},
            })
        return formatted

    async def run_stream(
        self,
        prompt: str,
        context: Dict[str, Any] = None,
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None
    ):
        """
        运行具有流式输出的编排器。

        在响应到达时产生响应块。

        Args:
            prompt: 要处理的用户提示
            context: 可选的执行上下文
            system_prompt: 可选的系统提示
            tools: 可用的工具列表

        Yields:
            响应块
        """
        # 目前，这是一个简化版本
        # 完整的实现将通过工具调用处理流
        result = await self.run(prompt, context, system_prompt, tools)
        yield {"type": "final", "data": result}
