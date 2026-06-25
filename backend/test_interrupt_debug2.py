"""Debug: check aget_state after interrupt_before"""
import asyncio, sys
sys.path.insert(0, ".")

from engine.graph import register_to_supervisor, create_novel_with_subculture
from engine.graph.states import PlotDesignState
from engine.graph.checkpoint import thread_config
from database import init_db
import aiosqlite
from database import get_db
async def main():
    await init_db()
    async with get_db() as db:
        rows = await db.execute_fetchall("SELECT id FROM packages LIMIT 1")
        package_id = rows[0][0]

    await create_novel_with_subculture("test", package_id, "test-novel-debug2")
    graph = await register_to_supervisor()

    state: PlotDesignState = {
        "novel_id": "test-novel-debug2",
        "novel_title": "test",
        "subculture_package_id": package_id,
        "genre_pack_id": "",
        "outline": None, "storylines": None, "foreshadows": None,
        "cast_relations": None, "world_check_result": None,
        "beat_allocation": None, "human_review_paused": False,
        "human_confirmed": False, "error": None,
    }
    config = thread_config("test-novel-debug2")

    print("Streaming...")
    last = None
    async for event in graph.astream(state, config, stream_mode="values"):
        last = event
        print(f"  Node output keys: {list(event.keys())[:6]}")
    print("Stream ended.")

    # Check state
    cs = await graph.aget_state(config)
    print(f"aget_state: {cs}")
    if cs:
        print(f"  interrupts: {cs.interrupts}")
        print(f"  next: {cs.next}")
        print(f"  has values: {cs.values is not None}")
        if cs.values:
            print(f"  beat_allocation: {'present' if cs.values.get('beat_allocation') else 'missing'}")
            print(f"  human_review_paused: {cs.values.get('human_review_paused')}")

asyncio.run(main())
