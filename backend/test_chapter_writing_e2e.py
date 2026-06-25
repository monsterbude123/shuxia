"""章级写作图端到端验证 — Mock 模式（自包含）

1. 创建 Novel + 导入亚文化包
2. 运行 ChapterWritingGraph → 全流程通过
3. 验证 DB 写入
"""

import asyncio
import sys
sys.path.insert(0, ".")

from engine.graph import (
    register_chapter_writing, run_chapter_writing, create_novel_with_subculture,
)
from database import init_db


async def main():
    print("=" * 60)
    print("章级写作图 — Mock 端到端验证")
    print("=" * 60)

    await init_db()

    # 1. 获取亚文化包
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT id, name FROM packages LIMIT 1")
        if not rows:
            print("SKIP: 无亚文化包，请先导入测试包")
            return
        package_id = rows[0][0]
        print(f"亚文化包: {rows[0][1]} (id={package_id})")

    # 2. 创建 Novel（自包含）
    result = await create_novel_with_subculture(
        title="章级写作测试",
        package_id=package_id,
        novel_id="test-chapter-novel",
    )
    print(f"\n[亚文化导入] {result['success']=}")
    novel_id = "test-chapter-novel"
    package_id_novel = result.get("package_id", package_id)

    # 3. 注册图
    graph = await register_chapter_writing()
    print(f"[Graph注册] {graph is not None=}")

    # 4. 运行章级写作
    print("\n─── 开始章级写作 (第1章) ───")
    result = await run_chapter_writing(
        novel_id=novel_id,
        chapter_number=1,
        scene_description="工厂区管道网络，陆之一利用绝灵之体躲避严峰神识追猎",
        characters_in_scene=["陆之一", "严峰"],
        chapter_title="追猎",
        subculture_package_id=package_id_novel,
    )

    print(f"状态: {result['status']}")

    if result["status"] == "gate_failed":
        print(f"  门禁未通过: {result.get('error')}")
        return

    state = result.get("state") or {}

    # 验证各阶段产出
    gate = state.get("doc_gate_result") or {}
    print(f"  [文档门禁] passed: {gate.get('passed', '?')}")

    print(f"  [上下文构建器] layers: {'✅' if state.get('context_layers') else '❌'}")
    ctx = state.get("context_layers") or {}
    print(f"    T0: {len(ctx.get('t0_hard', []))} 条约")

    print(f"  [文风分析师] voice_profile: {'✅' if state.get('voice_profile') else '❌'}")
    vp = state.get("voice_profile") or {}
    print(f"    style: {vp.get('style', '?')}")

    beats = (state.get("beat_plan") or {}).get("beats", [])
    print(f"  [节拍规划师] beat_plan: {'✅' if beats else '❌'} ({len(beats)} beats)")

    fbs = state.get("foreshadows_to_push") or []
    print(f"  [伏笔推进器] foreshadows: {len(fbs)} 条")

    draft = state.get("draft") or ""
    print(f"  [正文生成器] draft: {'✅' if draft else '❌'} ({len(draft)} chars)")

    review = state.get("review_result") or {}
    print(f"  [审查员] passed: {review.get('passed', '?')}, score: {review.get('overall_score', '?')}")

    final = state.get("final_draft") or ""
    print(f"  [状态同步器] final_draft: {'✅' if final else '❌'} ({len(final)} chars)")

    # DB 验证
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id FROM chapters WHERE novel_id = ? AND number = 1", (novel_id,))
        print(f"\n[DB验证] chapters: {'✅' if rows else '❌'}")

        rows = await db.execute_fetchall(
            "SELECT id FROM chapter_drafts WHERE chapter_id = ?",
            (f"ch-{novel_id}-1",))
        print(f"[DB验证] chapter_drafts: {'✅' if rows else '❌'}")

        rows = await db.execute_fetchall(
            "SELECT id FROM chapter_reviews WHERE chapter_id = ?",
            (f"ch-{novel_id}-1",))
        print(f"[DB验证] chapter_reviews: {'✅' if rows else '❌'}")

    print("\n" + "=" * 60)
    if result["status"] == "completed":
        print("✅ 章级写作图端到端验证通过")
    else:
        print(f"⚠ 状态: {result['status']}")

asyncio.run(main())
