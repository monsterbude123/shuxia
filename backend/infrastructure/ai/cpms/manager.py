"""CPMS 提示词管理系统 — Centralized Prompt Management System

管理 80+ 提示词节点的加载、版本控制与渲染。
节点按意图分类，支持变量插值与版本追踪。
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("shuxia.cpms")


@dataclass
class PromptNode:
    """提示词节点"""
    name: str
    category: str  # voice | beat | prose | review | design | system
    system_prompt: str
    user_template: str = ""  # 支持 {var} 变量插值
    version: int = 1
    temperature: float = 0.7
    max_tokens: int = 2048
    response_format: dict | None = None


# ============================================================================
# 内建提示词库
# ============================================================================

_BUILTIN_NODES: dict[str, PromptNode] = {
    # −─ 系统 ──
    "system_writer": PromptNode(
        name="system_writer",
        category="system",
        system_prompt="",
        user_template="""你是小说写作 AI。严格遵循以下创作约束：

【宪法公约】
{taboos}

【文风公约】
{style_convention}

【当前场景】
{scene_description}

【出场角色】
{characters_in_scene}

【上下文】
{context}

【节拍计划】
{beat_plan}

请基于以上约束写作本章正文。""",
        temperature=0.8,
        max_tokens=4096,
    ),

    # −─ 文风 ──
    "voice_analysis": PromptNode(
        name="voice_analysis",
        category="voice",
        system_prompt="你是【文风分析师】—— 为本章确定叙事风格基准。",
        user_template="""场景：{scene_description}
角色：{characters_in_scene}
风格约定：{style_info}

请分析本章文风基准，输出 JSON: {{"style": "...", "tone": "...", "pov": "...", "sentence_length": "...", "description_density": "..."}}""",
        temperature=0.5,
        max_tokens=512,
        response_format={"type": "json_object"},
    ),

    # −─ 节拍 ──
    "beat_planner": PromptNode(
        name="beat_planner",
        category="beat",
        system_prompt="你是【节拍规划师】—— 为本章设计场景节拍序列。",
        user_template="""场景：{scene_description}
角色：{characters_in_scene}

请输出本章节拍计划 JSON: {{"beats": [{{"beat_number": 1, "type": "开场/承接/冲突/转折/高潮/收束", "description": "...", "pov_character": "...", "estimated_words": 300}}]}}""",
        temperature=0.5,
        max_tokens=1024,
        response_format={"type": "json_object"},
    ),

    # −─ 伏笔 ──
    "foreshadow_push": PromptNode(
        name="foreshadow_push",
        category="foreshadow",
        system_prompt="你是【伏笔推进器】—— 识别本章应推进的伏笔。",
        user_template="""场景：{scene_description}
角色：{characters_in_scene}
已埋伏笔：{active_foreshadows}

请输出需推进的伏笔清单 JSON: {{"foreshadows_to_push": [{{"id": "...", "description": "...", "action": "推进/回收/暗示"}}]}}""",
        temperature=0.3,
        max_tokens=512,
        response_format={"type": "json_object"},
    ),

    # −─ 正文 ──
    "prose_generation": PromptNode(
        name="prose_generation",
        category="prose",
        system_prompt="""你是专业小说作者。严格遵循以下规则：
1. 中文写作，冷峻写实风格
2. 短促句式，避免抒情赘余
3. 角色行动必须符合行为锚点
4. 技术细节必须符合世界观物理法则""",
        user_template="""【章标题】{chapter_title}

【场景描述】{scene_description}

【出场角色】
{characters_in_scene}

【节拍计划】
{beat_plan}

【文风基准】
{voice_profile}

【伏笔事项】
{foreshadows}

【世界观上下文】
{context}

请写作本章正文，确保每个场景的物理细节和角色行为都严格遵循上述约束。""",
        temperature=0.8,
        max_tokens=4096,
    ),

    # −─ 审查 ──
    "review": PromptNode(
        name="review",
        category="review",
        system_prompt="你是【审查员】—— 对章稿进行六维评估。",
        user_template="""【章稿】
{draft}

【审查维度】
1. 宪法审查 — 是否遵守题材包的世界观宪法（taboos + anti_guidelines）
2. 术语审查 — 是否使用废弃别名/现代词汇
3. 角色审查 — 角色行为/对白是否符合角色锚点 + 弧光进度
4. 剧情审查 — 剧情逻辑自洽、与前章衔接正确、伏笔操作匹配
5. 文风审查 — 文风是否符合 style_convention + 与前章风格一致
6. 结构审查 — 字数、段落结构、场景切换节奏是否合理

各维度独立阈值：宪法审查≥80 / 术语审查≥90 / 角色审查≥75 / 剧情审查≥75 / 文风审查≥70 / 结构审查≥70。
请输出评估结果 JSON: {"passed": true/false, "overall_score": 0-100, "dimensions": {"宪法审查": 85, ...}, "failed_dimensions": [...], "critique": "..."}""",
        temperature=0.3,
        max_tokens=1024,
        response_format={"type": "json_object"},
    ),

    "revise": PromptNode(
        name="revise",
        category="revise",
        system_prompt="你是【定向修正器】—— 仅修正违规维度，不重写全章。",
        user_template="""【原稿】
{draft}

【未通过维度】
{failed_dimensions}

【审查建议】
{critique}

请仅修正上述维度的问题，保持其余部分不变。修正原则：最小改动。""",
        temperature=0.5,
        max_tokens=2048,
    ),

    # −─ 剧情设计 ──
    "plot_outline": PromptNode(
        name="plot_outline",
        category="design",
        system_prompt="""你是【大纲规划师】—— 专业的小说结构设计师。

根据用户提供的小说标题和亚文化世界观约束，设计一份**多层次大纲**。

输出要求：
1. 拆分为 卷 → 部 → 章 三级结构
2. 每章附一句话概要（synopsis）
3. 体量合理（第一个版本 1-3 卷，每卷 1-3 部，每部 3-5 章）
4. 尊重亚文化包的宪法规约（taboos）—— 大纲中的事件不得违反任何条约
5. 仅输出 JSON，格式如下：
{
  "volumes": [
    {
      "number": 1,
      "title": "第一卷标题",
      "parts": [
        {
          "number": 1,
          "title": "第一部标题",
          "chapters": [
            {"number": 1, "title": "章标题", "synopsis": "一句话概要"}
          ]
        }
      ]
    }
  ]
}""",
        user_template="小说标题：{novel_title}",
        temperature=0.6,
        max_tokens=4096,
        response_format={"type": "json_object"},
    ),

    "plot_storyline": PromptNode(
        name="plot_storyline",
        category="design",
        system_prompt="""你是【故事线设计师】—— 专业的多线叙事规划师。

根据小说的**大纲**，设计 1-4 条故事线。每条故事线有自己的弧光和里程碑。

输出要求：
1. 每条故事线包括：名称、起止章号、弧光类型、里程碑列表
2. 弧光类型可选：成长弧/堕落弧/救赎弧/复仇弧/探索弧/守护弧
3. 里程碑标注发生的章号和具体事件
4. 仅输出 JSON 数组，格式如下：
[
  {
    "name": "故事线名称",
    "start_chapter": 1,
    "end_chapter": 9,
    "arc_type": "成长弧",
    "milestones": [
      {"chapter": 1, "event": "事件描述"}
    ]
  }
]""",
        user_template="大纲：{outline}",
        temperature=0.6,
        max_tokens=4096,
        response_format={"type": "json_object"},
    ),

    "plot_foreshadow": PromptNode(
        name="plot_foreshadow",
        category="design",
        system_prompt="""你是【伏笔设计师】—— 专业的叙事伏笔规划师。

根据小说的**大纲和故事线**，设计伏笔矩阵。每条伏笔包含布设、触发、回收三个节点。

输出要求：
1. 每卷至少 2 条伏笔
2. 每条伏笔包含：描述、布设章号、触发章号、回收章号
3. 回收章号可以为 null（跨卷伏笔）
4. 伏笔之间可以有因果关联（通过描述体现）
5. 仅输出 JSON 数组，格式如下：
[
  {
    "description": "伏笔描述",
    "planted_chapter": 1,
    "trigger_chapter": 3,
    "resolved_chapter": 6
  }
]""",
        user_template="大纲：{outline}",
        temperature=0.5,
        max_tokens=4096,
        response_format={"type": "json_object"},
    ),

    "plot_cast_rel": PromptNode(
        name="plot_cast_rel",
        category="design",
        system_prompt="""你是【角色关系分析师】—— 专业的人物关系网设计师。

根据小说的**大纲和故事线**，构建角色关系图。

输出要求：
1. 以角色名为 key，每个角色列出其关系列表
2. 关系类型：师徒/竞争/爱慕/仇恨/同盟/利用/对抗/守护
3. 每个关系包含目标和一句关系描述
4. 仅输出 JSON 对象，格式如下：
{
  "角色A": {
    "relations": [
      {"target": "角色B", "type": "师徒", "description": "关系描述"}
    ]
  }
}""",
        user_template="大纲：{outline}",
        temperature=0.5,
        max_tokens=4096,
        response_format={"type": "json_object"},
    ),

    "plot_world_check": PromptNode(
        name="plot_world_check",
        category="design",
        system_prompt="""你是【世界观校验师】—— 专业的世界观一致性审查员。

根据小说的**大纲和亚文化包宪法规约**，检查大纲是否存在世界观违规。

输出要求：
1. 检查大纲中的事件/设定/行为是否违反亚文化包的公理
2. 返回 passed（bool）和 issues 列表
3. 每个 issue 包含 chapter_number、violation、suggestion
4. 仅输出 JSON 对象，格式如下：
{
  "passed": true,
  "issues": [],
  "summary": "审查总结一句话"
}""",
        user_template="大纲：{outline}",
        temperature=0.3,
        max_tokens=2048,
        response_format={"type": "json_object"},
    ),

    "plot_beat_allocate": PromptNode(
        name="plot_beat_allocate",
        category="design",
        system_prompt="""你是【节拍分配器】—— 专业的章节节拍规划师。

根据小说的**大纲、故事线、伏笔矩阵、角色关系**，为每一章分配场景序列、出场角色和关联伏笔。

输出要求：
1. 每章一条分配记录
2. 包含：场景序列（2-4个场景）、出场角色列表、关联的伏笔ID列表、关联的故事线里程碑
3. 仅输出 JSON 数组，格式如下：
[
  {
    "chapter_number": 1,
    "scene_sequence": ["开场", "冲突触发", "收束"],
    "characters": ["角色A", "角色B"],
    "foreshadow_ids": ["fs-1"],
    "storyline_milestones": ["里程碑描述"]
  }
]""",
        user_template="大纲：{outline}",
        temperature=0.5,
        max_tokens=4096,
        response_format={"type": "json_object"},
    ),
}


# ============================================================================
# CPMS 管理器
# ============================================================================


class CPMSManager:
    """提示词管理器 — 加载、渲染、版本追踪"""

    def __init__(self):
        self._nodes: dict[str, PromptNode] = {}
        self._load_builtin()
        self._load_custom()

    def _load_builtin(self):
        """加载内建节点"""
        for name, node in _BUILTIN_NODES.items():
            self._nodes[name] = node
        logger.info("CPMS 加载 %d 个内建节点", len(_BUILTIN_NODES))

    def _load_custom(self):
        """从自定义目录加载用户节点（shuxia/backend/config/prompts/）"""
        custom_dir = Path(__file__).resolve().parents[3] / "config" / "prompts"
        if not custom_dir.exists():
            return

        count = 0
        for fpath in custom_dir.glob("*.json"):
            try:
                data = json.loads(fpath.read_text(encoding="utf-8"))
                if "name" in data:
                    node = PromptNode(**data)
                    self._nodes[node.name] = node
                    count += 1
            except Exception as e:
                logger.warning("跳过无效提示词文件 %s: %s", fpath.name, e)
        if count:
            logger.info("CPMS 加载 %d 个自定义节点", count)

    def get(self, name: str) -> PromptNode | None:
        """获取节点"""
        return self._nodes.get(name)

    def render(self, name: str, **variables) -> str | None:
        """渲染节点 user_template — 变量插值"""
        node = self.get(name)
        if node is None:
            logger.warning("提示词节点不存在: %s", name)
            return None
        try:
            return node.user_template.format(**variables)
        except KeyError as e:
            logger.warning("提示词变量缺失 %s: %s", name, e)
            # 尽力而为——不插入缺失变量
            return node.user_template

    def list_nodes(self, category: str | None = None) -> list[dict]:
        """列出节点"""
        nodes = self._nodes.values()
        if category:
            nodes = [n for n in nodes if n.category == category]
        return [
            {"name": n.name, "category": n.category, "version": n.version,
             "temperature": n.temperature, "max_tokens": n.max_tokens}
            for n in nodes
        ]


# 全局单例
_cpms: CPMSManager | None = None


def get_cpms() -> CPMSManager:
    global _cpms
    if _cpms is None:
        _cpms = CPMSManager()
    return _cpms
