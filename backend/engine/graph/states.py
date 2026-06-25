"""LangGraph 写作管线状态定义

State-first 策略：先定义 Agent 流转什么数据，再根据 State 字段反推 SQL DDL。
两个 State 分别对应两个图：
- WriterState → 章级写作图（ChapterWritingGraph）
- PlotDesignState → 剧情设计图（PlotDesignGraph）
"""

from __future__ import annotations

from typing import TypedDict


# ============================================================================
# WriterState — 章级写作图
# ============================================================================


class DocGateResult(TypedDict):
    """门禁Agent 返回"""
    passed: bool
    missing_items: list[str]  # 未通过项清单


class ContextLayers(TypedDict):
    """上下文构建器 四层上下文结果"""
    t0_hard: list[str]       # 第0层：硬约束（taboos/角色锚点/宪法公理）
    t1_triggered: list[str]  # 第1层：load_triggers 匹配文档
    t2_categorical: list[str]  # 第2层：分类门控语义搜索结果
    t3_dynamic: list[str]    # 第3层：动态填充（前文摘要/历史伏笔）


class ReviewResult(TypedDict):
    """审查员 返回"""
    passed: bool
    overall_score: float  # 0-100
    dimensions: dict[str, float]  # {维度名: 得分}
    failed_dimensions: list[str]  # 违规维度
    critique: str  # 修改建议


class WriterState(TypedDict):
    """章级写作图共享状态"""
    # ---- 输入 ----
    novel_id: str
    subculture_package_id: str
    chapter_number: int
    chapter_title: str | None
    scene_description: str  # 当前章场景描述
    characters_in_scene: list[str]  # 场景出场角色 → 触发第0层角色锚点加载

    # ---- 各 Node 产出 ----
    doc_gate_result: DocGateResult | None
    context_layers: ContextLayers | None
    beat_plan: dict | None  # {"beats": [{...}]} — 由节拍Agent产出
    foreshadows_to_push: list[dict] | None  # [{id, description, action}]
    voice_profile: dict | None  # {style, tone, pov, ...}

    # ---- 生成与审查 ----
    draft: str | None  # 正文初稿
    review_result: ReviewResult | None
    revision_count: int  # 修正轮次，上限 5
    final_draft: str | None  # 通过审查的终稿

    # ---- 异常 ----
    error: str | None


# ============================================================================
# PlotDesignState — 剧情设计图
# ============================================================================


class Outline(TypedDict):
    """大纲"""
    volumes: list[dict]  # [{number, title, parts: [{number, title, chapters: [{number, title, synopsis}]}]}]


class Storyline(TypedDict):
    """故事线"""
    name: str
    start_chapter: int
    end_chapter: int
    milestones: list[dict]  # [{chapter, event}]
    arc_type: str  # 弧光类型


class Foreshadow(TypedDict):
    """伏笔条目"""
    id: str
    description: str
    planted_chapter: int
    trigger_chapter: int | None  # 触发节点章号
    resolved_chapter: int | None  # 回收节点章号


class BeatAllocation(TypedDict):
    """每章节拍分配"""
    chapter_number: int
    scene_sequence: list[str]  # 场景序列
    characters: list[str]  # 出场角色
    foreshadow_ids: list[str]  # 关联伏笔ID
    storyline_milestones: list[str]  # 关联故事线里程碑


class PlotDesignState(TypedDict):
    """剧情设计图共享状态"""
    # ---- 输入 ----
    novel_id: str
    novel_title: str
    subculture_package_id: str
    genre_pack_id: str | None

    # ---- 各 Node 产出 ----
    outline: Outline | None
    storylines: list[Storyline] | None
    foreshadows: list[Foreshadow] | None
    cast_relations: dict | None  # {character_name: {relations: [{target, type, description}]}}
    world_check_result: dict | None  # {passed, issues: [...]}
    beat_allocation: list[BeatAllocation] | None

    # ---- 人工审阅 ----
    human_review_paused: bool  # interrupt() 后设为 True
    human_confirmed: bool  # 用户确认后 Command(resume=...)

    # ---- AI Chat 日志 ----
    chat_log: list[dict]  # [{id, session_id, role, content, node_name, created_at}]

    # ---- 异常 ----
    error: str | None
