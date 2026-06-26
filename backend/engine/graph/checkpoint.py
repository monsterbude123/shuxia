"""Checkpoint 适配

提供 Checkpointer：
- AsyncSqliteSaver：SQLite 持久化 + async 支持，进程重启后状态保留

测试隔离：
- 尊重 SHUXIA_DATA_DIR 环境变量（conftest temp_data_dir 已设置）
- 允许显式传入 db_path 参数
"""

import os

import aiosqlite
from pathlib import Path

try:
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
except ModuleNotFoundError:
    # langgraph >=1.0 移除了 sqlite checkpoint；降级用 InMemorySaver
    from langgraph.checkpoint.memory import InMemorySaver as AsyncSqliteSaver  # type: ignore[assignment]


async def create_checkpointer(db_path: str | Path | None = None) -> AsyncSqliteSaver:
    """创建 SQLite Checkpointer — 进程重启后状态持久化。

    db_path 优先级：
    1. 显式传入 db_path 参数
    2. SHUXIA_DATA_DIR 环境变量（测试隔离用）
    3. 默认路径：backend/data/langgraph_checkpoints.db
    """
    # langgraph >=1.0 降级为 InMemorySaver
    if AsyncSqliteSaver.__name__ == "InMemorySaver":
        return AsyncSqliteSaver()

    if db_path is None:
        data_dir = os.environ.get("SHUXIA_DATA_DIR")
        if data_dir:
            db_path = Path(data_dir) / "langgraph_checkpoints.db"
        else:
            db_path = Path(__file__).parent.parent.parent / "data" / "langgraph_checkpoints.db"
    else:
        db_path = Path(db_path)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = await aiosqlite.connect(str(db_path))
    return AsyncSqliteSaver(conn)


def thread_config(novel_id: str, chapter_number: int | None = None) -> dict:
    """生成 LangGraph config 中的 thread_id。

    thread_id 格式：
    - novel-{id} → 剧情设计图（小说级）
    - novel-{id}-ch{number} → 章级写作图（章节级）
    """
    if chapter_number is not None:
        return {"configurable": {"thread_id": f"novel-{novel_id}-ch{chapter_number}"}}
    return {"configurable": {"thread_id": f"novel-{novel_id}"}}