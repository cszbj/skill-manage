"""测试 GLM 适配器。"""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from llm import create_adapter


async def test_glm():
    """测试 GLM 适配器的基本功能。"""
    # 从环境变量读取 API 密钥，避免把密钥写进仓库
    API_KEY = os.getenv("GLM_API_KEY")
    if not API_KEY:
        raise RuntimeError("Missing GLM_API_KEY env var")

    print("创建 GLM 适配器...")
    adapter = create_adapter(
        "glm",
        api_key=API_KEY,
        model="glm-4.5-air"
    )

    print("✓ 适配器创建成功\n")

    # 测试简单生成
    print("测试 1: 简单文本生成")
    print("-" * 40)

    messages = [
        {"role": "user", "content": "你好，请用一句话介绍你自己。"}
    ]

    try:
        response = await adapter.generate(messages)
        print("响应:")
        for block in response.get("content", []):
            if block.get("type") == "text":
                print(f"  {block['text']}")

        print(f"\nToken 使用: {response['usage']}")
        print("✓ 测试 1 通过\n")
    except Exception as e:
        print(f"✗ 测试 1 失败: {e}\n")
        return

    # 测试工具调用
    print("测试 2: 工具调用")
    print("-" * 40)

    messages = [
        {"role": "user", "content": "帮我计算 123 + 456"}
    ]

    tools = [
        {
            "name": "calculator.add",
            "description": "Add two numbers",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First number"},
                    "b": {"type": "number", "description": "Second number"}
                },
                "required": ["a", "b"]
            }
        }
    ]

    try:
        response = await adapter.generate(messages, tools=tools)

        if response.get("tool_calls"):
            print("工具调用:")
            for tool_call in response.get("tool_calls", []):
                print(f"  工具: {tool_call['name']}")
                print(f"  参数: {tool_call['arguments']}")
        else:
            print("响应:")
            for block in response.get("content", []):
                if block.get("type") == "text":
                    print(f"  {block['text']}")

        print(f"\nToken 使用: {response['usage']}")
        print("✓ 测试 2 通过\n")
    except Exception as e:
        print(f"✗ 测试 2 失败: {e}\n")
        return

    print("=" * 40)
    print("所有测试通过！GLM 适配器工作正常。")
    print("=" * 40)


if __name__ == "__main__":
    asyncio.run(test_glm())
