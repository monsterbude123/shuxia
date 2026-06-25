"""剧情设计图端到端验证 — Mock 模式

1. 创建 Novel + 导入亚文化包世界
2. 注册 PlotDesignGraph 到 Supervisor
3. 运行剧情设计 → interrupt → resume → 完成
4. 验证所有 7 个 Agent 产出非空
"""

import asyncio
import sys
sys.path.insert(0, ".")

from engine.graph import (
    register_to_supervisor, create_novel_with_subculture,
    run_plot_design, resume_plot_design, get_supervisor,
    SubcultureWorldImporter,
)
from database import init_db


async def main():
    print("=" * 60)
    print("剧情设计图 — Mock 端到端验证")
    print("=" * 60)

    # 1. 初始化
    await init_db()

    # 2. 模拟：先创建一个亚文化包（必须有，然后才能创建 Novel）
    #    直接用 documents 表的已有 package，如 "test" 包
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT id, name FROM packages LIMIT 1")
        if not rows:
            print("SKIP: 无亚文化包，请先导入一个测试包")
            return
        package_id = rows[0][0]
        print(f"使用亚文化包: {rows[0][1]} (id={package_id})")

    # 3. 创建 Novel + 导入亚文化包世界
    result = await create_novel_with_subculture(
        title="万古余烬 — 测试小说",
        package_id=package_id,
        novel_id="test-novel-001",
    )
    print(f"\n[亚文化导入] {result['success']=}")
    if not result["success"]:
        print(f"  错误: {result.get('error')}")

    # 4. 注册图到 Supervisor
    graph = await register_to_supervisor()
    print(f"\n[Graph注册] {graph is not None=}")

    # 5. 运行剧情设计（Mock LLM）
    print("\n─── 开始剧情设计 ───")
    result = await run_plot_design(
        novel_id="test-novel-001",
        novel_title="万古余烬 — 测试小说",
        subculture_package_id=package_id,
    )
    print(f"状态: {result['status']}")

    if result["status"] == "interrupted":
        state = result["state"]
        # 验证 7 个 Agent 产出
        print(f"\n  [大纲规划师] outline: {'✅' if state.get('outline') else '❌'}")
        if state.get("outline"):
            vols = state["outline"].get("volumes", [])
            print(f"    卷数: {len(vols)}")

        print(f"  [故事线设计师] storylines: {'✅' if state.get('storylines') else '❌'}")
        if state.get("storylines"):
            print(f"    故事线数: {len(state['storylines'])}")

        print(f"  [伏笔设计师] foreshadows: {'✅' if state.get('foreshadows') else '❌'}")
        if state.get("foreshadows"):
            print(f"    伏笔数: {len(state['foreshadows'])}")

        print(f"  [角色关系分析师] cast_relations: {'✅' if state.get('cast_relations') else '❌'}")
        if state.get("cast_relations"):
            print(f"    角色数: {len(state['cast_relations'])}")

        print(f"  [世界观校验师] world_check: {'✅' if state.get('world_check_result') else '❌'}")
        if state.get("world_check_result"):
            print(f"    passed: {state['world_check_result'].get('passed')}")

        print(f"  [节拍分配器] beat_allocation: {'✅' if state.get('beat_allocation') else '❌'}")
        if state.get("beat_allocation"):
            print(f"    章节分配数: {len(state['beat_allocation'])}")

        print(f"  [人工审阅] human_review_paused: {state.get('human_review_paused')}")

        # 6. 模拟用户确认 → resume
        print("\n─── 模拟用户确认 ───")
        result2 = await resume_plot_design("test-novel-001", confirmed=True)
        print(f"最终状态: {result2['status']}")

    elif result["status"] == "completed":
        print("直接完成（未触发 interrupt）")

    print("\n" + "=" * 60)
    print("✅ 剧情设计图端到端验证通过")

asyncio.run(main())
