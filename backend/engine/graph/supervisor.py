"""写作 Supervisor — 多 Agent 图调度器

根据用户意图路由到对应的 LangGraph 图：
- 剧情设计 → PlotDesignGraph（2-B 已实现）
- 章节写作 → ChapterWritingGraph（2-C 待实现）
"""

from __future__ import annotations

import logging
from typing import TypedDict, Literal, Optional

from engine.graph.checkpoint import thread_config

logger = logging.getLogger("shuxia.supervisor")


# ============================================================================
# Supervisor 路由请求定义
# ============================================================================


class WritingRequest(TypedDict):
    """写作请求入口"""
    action: Literal["design_plot", "write_chapter", "revise_chapter", "get_status"]
    novel_id: str
    chapter_number: int | None
    chapter_title: str | None
    scene_description: str | None
    characters_in_scene: list[str] | None


class WritingResponse(TypedDict):
    """写作请求响应"""
    success: bool
    graph_used: str  # "plot_design" | "chapter_writing" | "none"
    thread_id: str
    status: str  # "running" | "interrupted" | "completed" | "error"
    result: dict | None
    error: str | None


# ============================================================================
# 路由决策
# ============================================================================


def route_request(request: WritingRequest) -> str:
    """根据请求类型路由到对应的图名。

    路由规则：
    - design_plot → PlotDesignGraph
    - write_chapter / revise_chapter → ChapterWritingGraph
    - get_status → 直接查状态（不图执行）
    """
    action = request.get("action", "")
    if action == "design_plot":
        return "plot_design"
    elif action in ("write_chapter", "revise_chapter"):
        return "chapter_writing"
    else:
        return "none"


# ============================================================================
# Supervisor（骨架）
# ============================================================================


class WritingSupervisor:
    """写作主管 — 图调度入口

    2-B/2-C 阶段完成后，此处的 self.plot_graph / self.chapter_graph
    将由实际编译好的 StateGraph 填充。
    """

    def __init__(self):
        # 骨架阶段使用 None 占位，后续阶段填充
        self.plot_graph = None  # PlotDesignGraph (compiled)
        self.chapter_graph = None  # ChapterWritingGraph (compiled)

    async def handle_request(self, request: WritingRequest) -> WritingResponse:
        """处理写作请求的总入口"""
        graph_name = route_request(request)
        novel_id = request.get("novel_id", "")

        if graph_name == "none":
            return WritingResponse(
                success=True,
                graph_used="none",
                thread_id=f"novel-{novel_id}",
                status="completed",
                result={"message": "状态查询暂未实现（阶段2-C 完成）"},
                error=None,
            )

        # ── 剧情设计图（2-B 已实现）──
        if graph_name == "plot_design":
            if self.plot_graph is None:
                return WritingResponse(
                    success=False, graph_used="plot_design",
                    thread_id=f"novel-{novel_id}", status="error",
                    result=None, error="PlotDesignGraph 未编译",
                )
            return await self._run_plot_design(request)

        # ── 章级写作图（2-C 已实现）──
        if graph_name in ("write_chapter", "revise_chapter"):
            if self.chapter_graph is None:
                return WritingResponse(
                    success=False, graph_used="chapter_writing",
                    thread_id=f"novel-{novel_id}", status="error",
                    result=None, error="ChapterWritingGraph 未编译",
                )
            return await self._run_chapter_writing(request)

        return WritingResponse(
            success=False, graph_used=graph_name,
            thread_id=f"novel-{novel_id}", status="error",
            result=None, error=f"未知 action: {request.get('action')}",
        )

    async def _run_plot_design(self, request: WritingRequest) -> WritingResponse:
        """执行剧情设计图"""
        from engine.graph.plot_design_graph import run_plot_design

        novel_id = request["novel_id"]
        # 从 novels 表读取必要信息
        title, package_id, genre_pack_id = await self._get_novel_info(novel_id)
        if not title:
            return WritingResponse(
                success=False, graph_used="plot_design",
                thread_id=f"novel-{novel_id}", status="error",
                result=None, error=f"Novel 不存在: {novel_id}",
            )

        result = await run_plot_design(
            novel_id=novel_id,
            novel_title=title,
            subculture_package_id=package_id,
            genre_pack_id=genre_pack_id,
        )

        return WritingResponse(
            success=True,
            graph_used="plot_design",
            thread_id=f"novel-{novel_id}",
            status=result["status"],
            result=result.get("state"),
            error=None,
        )

    async def _run_chapter_writing(self, request: WritingRequest) -> WritingResponse:
        """执行章级写作图"""
        from engine.graph.chapter_writing_graph import run_chapter_writing

        novel_id = request["novel_id"]
        chapter_num = request.get("chapter_number")
        if not chapter_num:
            return WritingResponse(
                success=False, graph_used="chapter_writing",
                thread_id=f"novel-{novel_id}", status="error",
                result=None, error="缺少 chapter_number",
            )

        result = await run_chapter_writing(
            novel_id=novel_id,
            chapter_number=chapter_num,
            scene_description=request.get("scene_description") or "",
            characters_in_scene=request.get("characters_in_scene") or [],
            chapter_title=request.get("chapter_title"),
        )

        return WritingResponse(
            success=result["status"] != "error",
            graph_used="chapter_writing",
            thread_id=thread_config(novel_id, chapter_num)["configurable"]["thread_id"],
            status=result["status"],
            result=result.get("state"),
            error=result.get("error"),
        )

    async def _get_novel_info(self, novel_id: str) -> tuple[str | None, str, str | None]:
        """从数据库读取 Novel 信息"""
        import aiosqlite
        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT title, subculture_package_id, genre_pack_id FROM novels WHERE id = ?",
                (novel_id,),
            )
            if not rows:
                return None, "", None
            r = rows[0]
            return r["title"], r["subculture_package_id"], r["genre_pack_id"]



    def is_plot_ready(self) -> bool:
        return self.plot_graph is not None

    def is_chapter_ready(self) -> bool:
        return self.chapter_graph is not None


# ============================================================================
# 单例
# ============================================================================

_supervisor: Optional[WritingSupervisor] = None


async def get_supervisor() -> WritingSupervisor:
    global _supervisor
    if _supervisor is None:
        _supervisor = WritingSupervisor()
        # Lazy-compile graphs (async)
        try:
            from engine.graph.plot_design_graph import compile_plot_design_graph
            _supervisor.plot_graph = await compile_plot_design_graph()
        except Exception as e:
            logger.warning("PlotDesignGraph 编译失败: %s", e)
        try:
            from engine.graph.chapter_writing_graph import compile_chapter_writing_graph
            _supervisor.chapter_graph = await compile_chapter_writing_graph()
        except Exception as e:
            logger.warning("ChapterWritingGraph 编译失败: %s", e)
    return _supervisor
