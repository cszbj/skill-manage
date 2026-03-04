#!/usr/bin/env python3
"""诊断工具：检查技能是否正确加载和注册为工具"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from runtime import SkillRegistry, SkillExecutor
from agent import ToolRouter
from llm import create_adapter, list_providers, is_available


async def diagnose():
    """诊断技能加载和工具注册状态"""
    print("=" * 60)
    print("技能运行时诊断工具")
    print("=" * 60)
    
    # 初始化组件
    skills_dir = Path(__file__).parent.parent / "skills"
    registry = SkillRegistry(skills_dir)
    executor = SkillExecutor(registry)
    router = ToolRouter(executor)
    
    # 注册 bash 工具
    from agent import bash_tool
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
    
    print("\n1. 初始化技能注册表...")
    summary = await registry.initialize()
    print(f"   ✓ 发现 {summary.get('registered', 0)} 个技能")
    print(f"   ✓ 已验证 {summary.get('validated', 0)} 个技能")
    
    print("\n2. 检查技能列表...")
    skills = registry.list_skills()
    print(f"   总共 {len(skills)} 个技能:")
    for skill in skills:
        status = "✓ 已加载" if skill.loaded else "✗ 未加载"
        enabled = "启用" if skill.enabled else "禁用"
        print(f"   - {skill.name} (v{skill.version}) [{status}] [{enabled}]")
        print(f"     描述: {skill.description[:60]}...")
        if skill.tools:
            print(f"     工具数: {len(skill.tools)}")
            for tool in skill.tools:
                print(f"       • {tool.get('name', 'unknown')}")
    
    print("\n3. 加载所有技能...")
    loaded_count = 0
    for skill in skills:
        if skill.enabled:
            success = await registry.load_skill(skill.name)
            if success:
                loaded_count += 1
                print(f"   ✓ 已加载: {skill.name}")
            else:
                print(f"   ✗ 加载失败: {skill.name}")
    
    print(f"\n   成功加载 {loaded_count}/{len(skills)} 个技能")
    
    print("\n4. 注册工具到路由器...")
    registered_count = 0
    for skill in skills:
        if skill.loaded:
            count = router.register_tools_from_skill(skill.name)
            if count > 0:
                registered_count += count
                print(f"   ✓ {skill.name}: 注册了 {count} 个工具")
            else:
                print(f"   ⚠ {skill.name}: 没有注册任何工具")
    
    print(f"\n   总共注册了 {registered_count} 个工具")
    
    print("\n5. 检查所有可用工具...")
    all_tools = router.get_all_tools()
    print(f"   总共 {len(all_tools)} 个可用工具:")
    for tool in all_tools:
        tool_name = tool.get('name', 'unknown')
        desc = tool.get('description', '')[:50]
        params = tool.get('parameters', {})
        param_count = len(params.get('properties', {}))
        print(f"   - {tool_name}")
        print(f"     描述: {desc}...")
        print(f"     参数数: {param_count}")
        if param_count > 0:
            props = params.get('properties', {})
            for param_name, param_def in list(props.items())[:3]:
                param_type = param_def.get('type', 'unknown')
                print(f"       • {param_name}: {param_type}")
            if len(props) > 3:
                print(f"       ... 还有 {len(props) - 3} 个参数")
    
    print("\n6. 检查 LLM 适配器...")
    providers = list_providers()
    print(f"   可用提供商: {', '.join(providers)}")
    for provider in providers:
        available = is_available(provider)
        status = "✓ 可用" if available else "✗ 不可用"
        print(f"   - {provider}: {status}")
        if available:
            try:
                adapter = create_adapter(provider)
                supports_tools = getattr(adapter, 'supports_tools', lambda: False)()
                print(f"     支持工具调用: {'是' if supports_tools else '否'}")
            except Exception as e:
                print(f"     错误: {e}")
    
    print("\n7. 工具格式验证...")
    print("   检查工具定义是否符合 LLM 要求...")
    issues = []
    for tool in all_tools:
        tool_name = tool.get('name')
        if not tool_name:
            issues.append(f"工具缺少 'name' 字段")
        if 'description' not in tool:
            issues.append(f"{tool_name}: 缺少 'description' 字段")
        if 'parameters' not in tool:
            issues.append(f"{tool_name}: 缺少 'parameters' 字段")
        else:
            params = tool['parameters']
            if not isinstance(params, dict):
                issues.append(f"{tool_name}: 'parameters' 必须是字典")
            elif 'type' not in params:
                issues.append(f"{tool_name}: 'parameters' 缺少 'type' 字段")
            elif params.get('type') != 'object':
                issues.append(f"{tool_name}: 'parameters.type' 应该是 'object'")
    
    if issues:
        print("   ⚠ 发现以下问题:")
        for issue in issues:
            print(f"      - {issue}")
    else:
        print("   ✓ 所有工具格式正确")
    
    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)
    
    # 返回摘要
    return {
        "skills_total": len(skills),
        "skills_loaded": loaded_count,
        "tools_registered": registered_count,
        "tools_total": len(all_tools),
        "issues": len(issues)
    }


if __name__ == "__main__":
    result = asyncio.run(diagnose())
    sys.exit(0 if result["issues"] == 0 else 1)
