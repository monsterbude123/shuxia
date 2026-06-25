"""Quick debug: check if interrupt() is working"""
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
        if not rows:
            print("no package")
            return
        package_id = rows[0][0]

    await create_novel_with_subculture("test", package_id, "test-novel-debug")
    graph = await register_to_supervisor()

    state: PlotDesignState = {
        "novel_id": "test-novel-debug",
        "novel_title": "test",
        "subculture_package_id": package_id,
        "genre_pack_id": "",
        "outline": None, "storylines": None, "foreshadows": None,
        "cast_relations": None, "world_check_result": None,
        "beat_allocation": None, "human_review_paused": False,
        "human_confirmed": False, "error": None,
    }
    config = thread_config("test-novel-debug")

    print("Starting stream...")
    count = 0
    last_event = None
    async for event in graph.astream(state, config, stream_mode="values"):
        count += 1
        last_event = event
        if isinstance(event, dict):
            keys = list(event.keys())
            print(f"  event {count}: keys={keys[:5]}... paused={event.get('human_review_paused')}")

    print(f"\nStream ended after {count} events")

    # Check actual graph state
    current = graph.get_state(config)
    print(f"State: {current}")
    if current:
        print(f"  interrupts: {current.interrupts}")
        print(f"  next: {current.next}")
        print(f"  values keys: {list(current.values.keys()) if current.values else 'None'}")

asyncio.run(main())
