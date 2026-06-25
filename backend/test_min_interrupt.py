"""Minimum test: verify interrupt_before works"""
import asyncio, sys
sys.path.insert(0, ".")

from engine.graph.plot_design_graph import build_plot_design_graph, create_checkpointer
from engine.graph.states import PlotDesignState
from engine.graph.checkpoint import thread_config

async def main():
    builder = build_plot_design_graph()
    checkpointer = await create_checkpointer()
    graph = builder.compile(
        checkpointer=checkpointer,
        interrupt_before=["人工审阅"],
    )

    state: PlotDesignState = {
        "novel_id": "min-test",
        "novel_title": "test",
        "subculture_package_id": "p1",
        "genre_pack_id": "",
        "outline": None, "storylines": None, "foreshadows": None,
        "cast_relations": None, "world_check_result": None,
        "beat_allocation": None, "human_review_paused": False,
        "human_confirmed": False, "error": None,
    }
    config = thread_config("min-test")

    last = None
    async for event in graph.astream(state, config, stream_mode="values"):
        last = event

    cs = await graph.aget_state(config)
    print(f"next: {cs.next}")
    print(f"interrupts: {cs.interrupts}")
    print(f"beat_allocation present: {cs.values.get('beat_allocation') is not None if cs.values else False}")

    if cs.next == ("人工审阅",):
        print("✅ INTERRUPT DETECTED before 人工审阅")

        # Test resume
        from langgraph.types import Command
        async for event in graph.astream(Command(resume=None), config, stream_mode="values"):
            print(f"  resumed: human_review_paused={event.get('human_review_paused')}, human_confirmed={event.get('human_confirmed')}")

        cs2 = await graph.aget_state(config)
        print(f"final next: {cs2.next}")
        print("✅ Resume successful")
    else:
        print(f"❌ NOT interrupted, next={cs.next}")

asyncio.run(main())
