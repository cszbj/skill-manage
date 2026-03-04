#!/usr/bin/env python3
"""测试脚本：验证模型能否正确调用技能"""

import asyncio
import sys
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from runtime import SkillRegistry, SkillExecutor
from agent import ToolRouter, AgentOrchestrator, OrchestratorConfig
from agent import bash_tool
from llm import create_adapter, list_providers, is_available


async def test_skill_execution():
    """测试技能执行流程"""
    print("=" * 60)
    print("技能执行测试")
    print("=" * 60)
    
    # 初始化组件
    skills_dir = Path(__file__).parent.parent / "skills"
    registry = SkillRegistry(skills_dir)
    executor = SkillExecutor(registry)
    router = ToolRouter(executor)
    
    # 注册 bash 工具
    bash = bash_tool.get_bash_tool()
    router.register_builtin_tool(
        name="bash",
        description="Execute shell commands",
        handler=bash.execute,
        parameters={
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Shell command"}
            },
            "required": ["command"]
        }
    )
    
    print("\n1. 初始化...")
    await registry.initialize()
    
    # 加载所有技能
    for skill in registry.list_skills():
        if skill.enabled:
            await registry.load_skill(skill.name)
            router.register_tools_from_skill(skill.name)
    
    # 检查可用 LLM
    print("\n2. 检查 LLM 提供商...")
    available_providers = [p for p in list_providers() if is_available(p)]
    if not available_providers:
        print("   ✗ 没有可用的 LLM 提供商")
        print("   请设置环境变量：ANTHROPIC_API_KEY, OPENAI_API_KEY, 或 DEEPSEEK_API_KEY")
        return
    
    provider = available_providers[0]
    print(f"   使用提供商: {provider}")
    
    try:
        llm = create_adapter(provider)
    except Exception as e:
        print(f"   ✗ 无法创建 LLM 适配器: {e}")
        return
    
    # 创建编排器
    orchestrator = AgentOrchestrator(
        llm,
        router,
        OrchestratorConfig(
            max_iterations=5,
            max_tool_calls_per_iteration=3,
            stop_on_first_error=False
        )
    )
    
    # 获取所有工具
    all_tools = router.get_all_tools()
    print(f"\n3. 可用工具 ({len(all_tools)} 个):")
    for tool in all_tools[:10]:  # 只显示前10个
        print(f"   - {tool['name']}: {tool.get('description', '')[:50]}...")
    if len(all_tools) > 10:
        print(f"   ... 还有 {len(all_tools) - 10} 个工具")
    
    # 测试提示词
    test_prompts = [
        "列出所有可用的技能",
        "查询北京的天气",
        "帮我创建一个测试文档",
    ]
    
    print("\n4. 测试模型调用...")
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n   测试 {i}: {prompt}")
        print("   " + "-" * 50)
        
        try:
            result = await orchestrator.run(
                prompt,
                system_prompt="你是一个智能助手，可以使用提供的工具来帮助用户。"
            )
            
            if result.get("success"):
                response = result.get("response", {})
                content = response.get("content", [])
                
                print("   ✓ 执行成功")
                print(f"   迭代次数: {result.get('iterations', 0)}")
                print(f"   工具调用次数: {result.get('tool_calls_count', 0)}")
                
                # 显示响应内容
                text_parts = []
                for block in content:
                    if block.get("type") == "text":
                        text_parts.append(block.get("text", ""))
                
                if text_parts:
                    response_text = "".join(text_parts)
                    print(f"\n   响应:\n   {response_text[:200]}...")
                
                # 显示工具调用
                tool_calls = result.get("tool_calls", [])
                if tool_calls:
                    print(f"\n   工具调用:")
                    for tc in tool_calls:
                        print(f"     - {tc.get('tool')}: {tc.get('arguments')}")
            else:
                print(f"   ✗ 执行失败: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"   ✗ 错误: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_skill_execution())
