"""写作引擎 API — 请求/响应模型（独立文件供所有子路由复用）"""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


# ============================================================================
# Novel 管理
# ============================================================================

class CreateNovelRequest(BaseModel):
    title: str = Field(..., description="小说标题")
    package_id: str = Field(..., description="亚文化包 ID")
    novel_id: str | None = Field(None, description="预设 ID（可选）")


class ChapterWriteRequest(BaseModel):
    novel_id: str = Field(..., description="小说 ID")
    chapter_number: int = Field(..., ge=1, description="章号")
    chapter_title: str | None = Field(None, description="章标题")
    scene_description: str = Field("", description="场景描述")
    characters_in_scene: list[str] = Field(default_factory=list, description="出场角色")


class UpdateChapterRequest(BaseModel):
    content: str = Field(..., description="修改后的章节正文")
    title: str | None = Field(None, description="章标题（可选）")


class DesignConfirmRequest(BaseModel):
    novel_id: str = Field(..., description="小说 ID")
    confirmed: bool = Field(True, description="是否确认")
    feedback: str | None = Field(None, description="驳回反馈(拒绝时填写)")


# ============================================================================
# 大纲 & 设定
# ============================================================================

class PatchOutlineRequest(BaseModel):
    """全量替换大纲内容（前端做乐观更新后全量提交）"""
    content: dict = Field(..., description="大纲 JSON {volumes: [{number, title, parts: [...]}]}")


class PatchSettingsRequest(BaseModel):
    """世界观设定更新"""
    taboos: list[str] | None = Field(None, description="禁忌词/宪法公理")
    style_convention: dict | None = Field(None, description="文风约定")
    world_info: dict | None = Field(None, description="世界观信息")


# ============================================================================
# 故事线
# ============================================================================

class CreateStorylineRequest(BaseModel):
    name: str = Field(..., description="故事线名称")
    start_chapter: int | None = None
    end_chapter: int | None = None
    arc_type: str = ""
    milestones: list = Field(default_factory=list)


class PatchStorylineRequest(BaseModel):
    name: str | None = None
    start_chapter: int | None = None
    end_chapter: int | None = None
    arc_type: str | None = None
    milestones: list | None = None


# ============================================================================
# 伏笔
# ============================================================================

class CreateForeshadowRequest(BaseModel):
    description: str = Field(..., description="伏笔描述")
    planted_chapter: int = Field(..., ge=1)
    trigger_chapter: int | None = None
    resolved_chapter: int | None = None
    status: str = "planted"


class PatchForeshadowRequest(BaseModel):
    description: str | None = None
    planted_chapter: int | None = None
    trigger_chapter: int | None = None
    resolved_chapter: int | None = None
    status: str | None = None


# ============================================================================
# 角色关系
# ============================================================================

class CreateCastRelationRequest(BaseModel):
    character_name: str = Field(..., description="角色名")
    relations: list = Field(default_factory=list, description="关系列表 [{target, type, description}]")


class PatchCastRelationRequest(BaseModel):
    character_name: str | None = None
    relations: list | None = None


# ============================================================================
# Beat Sheet
# ============================================================================

class PatchBeatSheetRequest(BaseModel):
    chapter_id: str = Field(..., description="章节 ID")
    beats: list = Field(default_factory=list, description="节拍列表")


# ============================================================================
# Enumerate
# ============================================================================

class EnumerateRequest(BaseModel):
    novel_id: str = Field(..., description="Novel ID")
    chapter_number: int = Field(..., ge=1, description="Target chapter")


# ============================================================================
# 大纲 CRUD
# ============================================================================

class OutlineContent(BaseModel):
    volumes: list = Field(default_factory=list, description="[{number, title, parts: [...]}]")


class OutlinePutRequest(BaseModel):
    content: OutlineContent = Field(..., description="大纲 JSON")


# ============================================================================
# 分卷骨架
# ============================================================================

class VolumeUpdateRequest(BaseModel):
    number: int = Field(..., description="卷号")
    title: str = Field(default="", description="卷标题")
    parts: list = Field(default_factory=list, description="分部列表")
    theme: str = Field(default="", description="卷主题")
    chapter_sequence: list = Field(default_factory=list, description="章节顺序")
    hook_end: str = Field(default="", description="卷末钩子")


class ReorderRequest(BaseModel):
    volume_ids: list[str] = Field(..., description="新顺序的卷 ID 列表")


class CastAssignRequest(BaseModel):
    cast: list = Field(default_factory=list, description="[{chapter, character_name, role}]")


# ============================================================================
# 角色弧光
# ============================================================================

class ArcCreateRequest(BaseModel):
    id: str = Field(..., description="弧光 ID")
    character_name: str = Field(..., description="角色名")
    volume: int = Field(..., description="卷号")
    start_state: str = Field(..., description="起始状态")
    end_state: str = Field(..., description="结束状态")
    key_events: list = Field(default_factory=list, description="[{chapter, event}]")
    arc_type: str = Field(default="", description="弧光类型")


class ArcUpdateRequest(BaseModel):
    character_name: str | None = None
    volume: int | None = None
    start_state: str | None = None
    end_state: str | None = None
    key_events: list | None = None
    arc_type: str | None = None


# ============================================================================
# 角色动线
# ============================================================================

class TrailCreateRequest(BaseModel):
    character_name: str = Field(..., description="角色名")
    volume: int = Field(..., description="卷号")
    chapter: int = Field(..., description="章号")
    location: str = Field(..., description="位置")
    location_key: str = Field(default="", description="位置键")
    event_summary: str = Field(default="", description="事件摘要")
    emotional_state: str = Field(default="", description="情绪状态（高兴/紧张/悲伤/愤怒/平静）")


class TrailUpdateRequest(BaseModel):
    character_name: str | None = None
    volume: int | None = None
    chapter: int | None = None
    location: str | None = None
    location_key: str | None = None
    event_summary: str | None = None
    emotional_state: str | None = None


# ============================================================================
# Audit
# ============================================================================

class RhythmRequest(BaseModel):
    pass


class RippleRequest(BaseModel):
    changed_concept: str = ""
    concept_graph: dict = Field(default_factory=dict)


# ============================================================================
# 章节规划
# ============================================================================

class ChapterPlanPutRequest(BaseModel):
    """8 维章节规划, 字段对齐 docs/specs/chapter-plan/spec.md"""
    chapter_title: str | None = None
    scene_description: str = ""
    beats: list = Field(default_factory=list)
    characters_in_scene: list = Field(default_factory=list)
    foreshadow_ids: list = Field(default_factory=list)
    emotional_temperature: int = 50
    is_action: bool = False
    pacing_density: int = 50
    notes: str = ""
    # ── spec 8 维扩展字段 ──
    positioning: str = ""                                     # 1. 定位
    spacetime: dict = Field(default_factory=lambda: {"time": "", "location": "", "atmosphere": ""})  # 2. 时空
    world_deps: list = Field(default_factory=list)            # 4. 世界观依赖
    plot: dict = Field(default_factory=lambda: {"core_event": "", "conflict": "", "twist": ""})      # 5. 剧情
    bridges: dict = Field(default_factory=lambda: {"from_prev": "", "to_next": ""})                  # 7. 衔接
    tech_tree: str = ""                                       # 8. 科技树


class ContextConfigRequest(BaseModel):
    """章节上下文配置"""
    locked_characters: dict[str, bool] = Field(default_factory=dict)
    character_weights: dict[str, float] = Field(default_factory=dict)
    removed_foreshadows: list[str] = Field(default_factory=list)
    injected_rules: list[str] = Field(default_factory=list)
    manual_docs: list[str] = Field(default_factory=list)
    edited_rules: dict[str, str] = Field(default_factory=dict)


class SnapshotRequest(BaseModel):
    """上下文快照创建"""
    label: str = Field(..., description="快照标签")


class ChapterContextConfigRequest(BaseModel):
    """BE-CTX-01: 章节上下文配置（Spec §6 chapter_context_config 表字段）"""
    locked_items: list[str] = Field(default_factory=list, description="锁定的上下文项 ID")
    weight_overrides: dict[str, float] = Field(default_factory=dict, description="{itemId: weight}")
    removed_items: list[str] = Field(default_factory=list, description="临时移除的项")
    injected_rules: list[str] = Field(default_factory=list, description="临时注入的规则")
    edited_items: dict[str, str] = Field(default_factory=dict, description="临时编辑的项 {itemId: newContent}")


# ============================================================================
# Task
# ============================================================================

class TaskChatRequest(BaseModel):
    agent_id: str = Field(..., description="Agent ID")
    skill_id: str | None = Field(None, description="Skill ID（可选）")
    instruction: str = Field(..., description="用户指令")
    context_config: dict | None = Field(None, description="上下文配置覆盖")
    chapter_num: int | None = Field(None, ge=1, description="指定章节号")


class InlineEditRequest(BaseModel):
    selected_text: str = Field(..., description="用户选中的文本")
    instruction: str = Field(..., description="修改指令")
    agent_id: str | None = Field(None, description="Agent ID（可选）")
    skill_id: str | None = Field(None, description="Skill ID（可选）")


class TaskTemplateCreate(BaseModel):
    name: str = Field(..., description="模板名称")
    description: str = Field("", description="模板描述")
    tasks_json: list = Field(..., description="任务编排 JSON")


class TaskTemplateUpdate(BaseModel):
    name: str | None = Field(None, description="模板名称")
    description: str | None = Field(None, description="模板描述")
    tasks_json: list | None = Field(None, description="任务编排 JSON")


class TaskPlanRequest(BaseModel):
    """BE-ORCH-01: 任务拆解请求"""
    instruction: str = Field(..., min_length=1, description="用户自然语言指令")
    context: dict | None = Field(None, description="上下文：{chapter_num?, agent_id?}")


class TaskPlanResponse(BaseModel):
    """BE-ORCH-01: 任务拆解响应"""
    tasks: list[dict] = Field(..., description="BuilderTask 列表")
    plan_summary: str = Field(..., description="拆解摘要")


class BuilderRunRequest(BaseModel):
    """BE-ORCH-02: Builder 执行请求"""
    tasks: list[dict] = Field(..., description="BuilderTask 列表")
    novel_id: str = Field(..., description="Novel ID")
    context_config: dict | None = Field(None, description="上下文配置覆盖")
    chapter_num: int | None = Field(None, ge=1, description="章节号")


# ============================================================================
# 上下文快照 (Novel 级)
# ============================================================================

class NovelSnapshotRequest(BaseModel):
    """BE-CTX-02: novel 级上下文快照创建请求"""
    name: str = Field(..., description="快照名称")
    snapshot_data: dict = Field(..., description="快照数据（任意 JSON）")
    chapter_num: int | None = Field(None, description="关联章号（可选）")


# ============================================================================
# 文件树
# ============================================================================

class FileNodeCreateRequest(BaseModel):
    """BE-FILE-02: 文件节点创建请求"""
    name: str = Field(..., description="节点名称")
    type: str = Field(..., description="'file' | 'folder'")
    parent_id: str | None = Field(None, description="父节点 ID（None = 根节点）")
    folder_type: str = Field("normal", description="文件夹类型：normal|stage|category|dimension|smart")
    file_ref: str | None = Field(None, description="关联文档 ID（file 类型时）")
    tags: list[str] = Field(default_factory=list, description="标签列表")
    status: str = Field("drafting", description="drafting|completed|reviewing")
    sort_order: int = Field(0, description="排序序号")


class FileNodeUpdateRequest(BaseModel):
    """BE-FILE-02: 文件节点更新请求"""
    name: str | None = None
    folder_type: str | None = None
    file_ref: str | None = None
    tags: list[str] | None = None
    status: str | None = None
    sort_order: int | None = None


class FileMoveRequest(BaseModel):
    """BE-FILE-03: 文件移动请求"""
    parent_id: str | None = Field(None, description="新父节点 ID（None = 移到根节点）")


# ============================================================================
# v0.4: Unified Orchestrator — 统一指令执行
# ============================================================================

class ExecuteInstructionRequest(BaseModel):
    """统一指令执行请求"""
    instruction: str = Field(..., description="用户自然语言指令")
    mode: str = Field("auto", description="执行模式: auto | chapter | task")
    model: str | None = Field(None, description="LLM 模型名（可选）")
