#!/usr/bin/env python3
"""测试数据库存储功能。"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from runtime import SkillRegistry, SkillMetadata, ExecutionRecord
from runtime.storage import DatabaseStorage, MemoryStorage
from datetime import datetime


async def test_database_storage():
    """测试数据库存储功能。"""
    print("=" * 60)
    print("测试数据库存储功能")
    print("=" * 60)

    # 创建测试数据库
    test_db = Path("data/test_skills.db")
    if test_db.exists():
        test_db.unlink()  # 删除旧数据库

    storage = DatabaseStorage(test_db)
    print(f"✅ 数据库存储初始化成功: {test_db}")

    # 测试 1: 保存和读取技能
    print("\n1. 测试保存和读取技能...")
    metadata = SkillMetadata(
        name="test_skill",
        version="1.0.0",
        description="Test skill",
        author="Test Author",
        enabled=True,
        loaded=False
    )
    storage.save_skill(metadata)
    print("✅ 技能保存成功")

    retrieved = storage.get_skill("test_skill")
    assert retrieved is not None, "技能应该存在"
    assert retrieved.name == "test_skill", "技能名称应该匹配"
    assert retrieved.version == "1.0.0", "版本应该匹配"
    print("✅ 技能读取成功")

    # 测试 2: 更新技能
    print("\n2. 测试更新技能...")
    metadata.enabled = False
    metadata.loaded = True
    storage.save_skill(metadata)
    updated = storage.get_skill("test_skill")
    assert updated.enabled == False, "enabled 状态应该更新"
    assert updated.loaded == True, "loaded 状态应该更新"
    print("✅ 技能更新成功")

    # 测试 3: 列出所有技能
    print("\n3. 测试列出所有技能...")
    skills = storage.list_skills()
    assert len(skills) == 1, "应该有一个技能"
    print(f"✅ 列出技能成功: {len(skills)} 个技能")

    # 测试 4: 记录执行历史
    print("\n4. 测试记录执行历史...")
    record = ExecutionRecord(
        skill_name="test_skill",
        execution_id="test-exec-1",
        started_at=datetime.utcnow().isoformat(),
        completed_at=datetime.utcnow().isoformat(),
        duration_ms=100.5,
        success=True,
        parameters={"param1": "value1"},
        result={"output": "success"}
    )
    storage.record_execution(record)
    print("✅ 执行历史记录成功")

    # 测试 5: 查询执行历史
    print("\n5. 测试查询执行历史...")
    history = storage.get_execution_history(limit=10)
    assert len(history) == 1, "应该有一条执行记录"
    assert history[0].execution_id == "test-exec-1", "执行 ID 应该匹配"
    print(f"✅ 查询执行历史成功: {len(history)} 条记录")

    # 测试 6: 分页查询
    print("\n6. 测试分页查询...")
    # 添加更多记录
    for i in range(5):
        record = ExecutionRecord(
            skill_name="test_skill",
            execution_id=f"test-exec-{i+2}",
            started_at=datetime.utcnow().isoformat(),
            success=True
        )
        storage.record_execution(record)

    history_page1 = storage.get_execution_history(limit=3, offset=0)
    history_page2 = storage.get_execution_history(limit=3, offset=3)
    assert len(history_page1) == 3, "第一页应该有 3 条记录"
    assert len(history_page2) == 3, "第二页应该有 3 条记录"
    print(f"✅ 分页查询成功: 第1页 {len(history_page1)} 条, 第2页 {len(history_page2)} 条")

    # 测试 7: 统计执行次数
    print("\n7. 测试统计执行次数...")
    count = storage.get_execution_count()
    assert count == 6, f"应该有 6 条执行记录，实际: {count}"
    print(f"✅ 统计执行次数成功: {count} 条")

    # 测试 8: 删除技能
    print("\n8. 测试删除技能...")
    deleted = storage.delete_skill("test_skill")
    assert deleted == True, "删除应该成功"
    assert storage.get_skill("test_skill") is None, "技能应该不存在"
    # 执行历史应该被级联删除（如果外键约束生效）
    print("✅ 删除技能成功")

    print("\n" + "=" * 60)
    print("✅ 所有测试通过！")
    print("=" * 60)

    # 清理
    if test_db.exists():
        test_db.unlink()
        print(f"\n🧹 清理测试数据库: {test_db}")


async def test_registry_with_database():
    """测试 SkillRegistry 与数据库存储的集成。"""
    print("\n" + "=" * 60)
    print("测试 SkillRegistry 与数据库存储集成")
    print("=" * 60)

    skills_dir = Path("skills")
    if not skills_dir.exists():
        print(f"⚠️  技能目录不存在: {skills_dir}，跳过集成测试")
        return

    # 创建测试数据库
    test_db = Path("data/test_registry.db")
    if test_db.exists():
        test_db.unlink()

    storage = DatabaseStorage(test_db)
    registry = SkillRegistry(skills_dir=skills_dir, storage=storage)

    # 初始化注册表
    print("\n1. 初始化注册表...")
    result = await registry.initialize()
    print(f"✅ 注册表初始化完成: {result}")

    # 列出技能
    print("\n2. 列出所有技能...")
    skills = registry.list_skills()
    print(f"✅ 找到 {len(skills)} 个技能")
    for skill in skills[:3]:  # 只显示前 3 个
        print(f"   - {skill.name} (v{skill.version})")

    # 测试健康状态
    print("\n3. 检查健康状态...")
    health = registry.get_health_status()
    print(f"✅ 健康状态: {health['total_skills']} 个技能, "
          f"{health['execution_records']} 条执行记录")
    print(f"   存储类型: {health['storage_type']}")
    print(f"   缓存启用: {health['cache_enabled']}")

    print("\n" + "=" * 60)
    print("✅ 集成测试通过！")
    print("=" * 60)

    # 清理
    if test_db.exists():
        test_db.unlink()
        print(f"\n🧹 清理测试数据库: {test_db}")


async def main():
    """主函数。"""
    try:
        await test_database_storage()
        await test_registry_with_database()
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
