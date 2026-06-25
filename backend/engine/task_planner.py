"""Task Planner — LLM 驱动的任务自动拆解

给定用户自然语言需求，调用 LLM 分析并返回结构化的任务列表。
不可调 LLM 时自动降级为 Mock 拆解。
"""

from __future__ import annotations

import json
import logging
from typing import Optional

from infrastructure.ai.llm_client import chat, is_mock

logger = logging.getLogger("shuxia.task_planner")

# ============================================================================
# System Prompt
# ============================================================================

SYSTEM_PROMPT = """你是一个小说创作任务规划师。根据用户指令，拆解为有序的、可执行的 AI Agent 任务列表。

每项任务包含：
- label: 简短标签（≤20字）
- agent: 推荐的Agent类型
- detail: 详细说明（≤100字）
- depends_on: 依赖任务ID列表（格式 "task-N"，无依赖则为空数组）

可用 Agent 类型:
- chapter-reviewer: 章节审阅、伏笔检查、一致性验证
- dialogue-polisher: 对话润色、角色语气优化
- plot-designer: 剧情设计、节奏规划、冲突编排
- world-builder: 世界观构建、设定拓展
- style-cop: 文风检查、语法修正

规则:
1. 任务按执行顺序排列
2. depends_on 引用前面的任务id（"task-1", "task-2"...）
3. 每个 agent 类型至多出现2次
4. 返回 3~5 个任务

返回纯 JSON 数组，不要包装在代码块中，不要多余解释。"""


# ============================================================================
# Mock 拆解 — 关键词匹配
# ============================================================================

_MOCK_PLANS: dict[str, list[dict]] = {
    "default": [
        {"label": "任务拆解与分析", "agent": "plot-designer", "detail": "分析用户需求，拆解为可执行步骤", "depends_on": []},
        {"label": "核心内容执行", "agent": "chapter-reviewer", "detail": "执行用户指定的核心任务", "depends_on": ["task-1"]},
        {"label": "质量检查与修正", "agent": "style-cop", "detail": "检查执行结果质量，修正发现的问题", "depends_on": ["task-2"]},
    ],
}

# 关键词 → 任务拆解的映射表
_KEYWORD_PLANS: list[tuple[list[str], list[dict]]] = [
    (
        ["伏笔"],
        [
            {"label": "扫描章节伏笔", "agent": "chapter-reviewer", "detail": "逐章扫描所有伏笔埋设点，提取伏笔清单", "depends_on": []},
            {"label": "分析伏笔回收状态", "agent": "chapter-reviewer", "detail": "核对每个伏笔是否有对应回收，标记已回收/未回收/待定", "depends_on": ["task-1"]},
            {"label": "修复未回收伏笔", "agent": "plot-designer", "detail": "对未回收伏笔生成回收方案并补充到后续章节", "depends_on": ["task-2"]},
            {"label": "伏笔一致性复查", "agent": "style-cop", "detail": "验证修复后的伏笔逻辑自洽，无矛盾", "depends_on": ["task-3"]},
        ],
    ),
    (
        ["角色", "OOC", "人设"],
        [
            {"label": "角色行为审计", "agent": "chapter-reviewer", "detail": "扫描全文角色行为，标记偏离人设的OOC片段", "depends_on": []},
            {"label": "角色弧光分析", "agent": "plot-designer", "detail": "分析角色成长轨迹，确认情感变化符合弧线设计", "depends_on": ["task-1"]},
            {"label": "OOC对话修复", "agent": "dialogue-polisher", "detail": "修复标记为OOC的角色对话，使其符合人物性格", "depends_on": ["task-2"]},
            {"label": "角色一致性终审", "agent": "style-cop", "detail": "最终审核角色行为与对话是否与人设一致", "depends_on": ["task-3"]},
        ],
    ),
    (
        ["大纲", "章节"],
        [
            {"label": "大纲结构分析", "agent": "plot-designer", "detail": "分析现有大纲结构，识别节奏问题与逻辑断层", "depends_on": []},
            {"label": "章节内容审查", "agent": "chapter-reviewer", "detail": "逐章审查内容是否与大纲对齐", "depends_on": ["task-1"]},
            {"label": "大纲修正与优化", "agent": "plot-designer", "detail": "修正发现的大纲问题，优化章节节奏与分布", "depends_on": ["task-2"]},
        ],
    ),
    (
        ["对话"],
        [
            {"label": "对话片段提取", "agent": "chapter-reviewer", "detail": "提取全文角色对话片段，按角色分组", "depends_on": []},
            {"label": "对话风格分析", "agent": "style-cop", "detail": "分析各角色对话风格一致性，标记异常片段", "depends_on": ["task-1"]},
            {"label": "对话润色改写", "agent": "dialogue-polisher", "detail": "对标记的异常对话进行语气与风格润色", "depends_on": ["task-2"]},
        ],
    ),
    (
        ["世界观", "设定"],
        [
            {"label": "设定提取与分类", "agent": "world-builder", "detail": "提取文中世界观设定，按类型分类整理", "depends_on": []},
            {"label": "设定一致性检查", "agent": "chapter-reviewer", "detail": "逐章检查设定使用是否前后一致", "depends_on": ["task-1"]},
            {"label": "设定冲突修复", "agent": "world-builder", "detail": "修复发现的设定冲突，补全矛盾描述", "depends_on": ["task-2"]},
            {"label": "设定完整性终审", "agent": "style-cop", "detail": "验证修复后设定体系内部自洽", "depends_on": ["task-3"]},
        ],
    ),
]

_MOCK_MULTI: list[tuple[list[str], list[dict]]] = [
    (
        ["伏笔", "角色"],
        [
            {"label": "伏笔扫描与OOC审计", "agent": "chapter-reviewer", "detail": "并行扫描伏笔埋设与角色行为一致性", "depends_on": []},
            {"label": "伏笔回收方案", "agent": "plot-designer", "detail": "对未回收伏笔制定回收方案", "depends_on": ["task-1"]},
            {"label": "角色弧线修正", "agent": "plot-designer", "detail": "修正角色OOC片段，对齐成长弧线", "depends_on": ["task-1"]},
            {"label": "对话与文风润色", "agent": "dialogue-polisher", "detail": "修复OOC对话，统一角色语气", "depends_on": ["task-3"]},
            {"label": "整体一致性终审", "agent": "style-cop", "detail": "全面审核伏笔、角色、对话的一致性", "depends_on": ["task-2", "task-4"]},
        ],
    ),
]


def _match_mock_plan(instruction: str) -> list[dict]:
    """根据指令关键词匹配预设拆解方案"""
    instr_lower = instruction.lower()

    # 优先匹配多关键词组合
    for keywords, plan in _MOCK_MULTI:
        if sum(1 for kw in keywords if kw in instr_lower) >= 2:
            logger.info("Mock 多关键词匹配: %s", keywords)
            return plan

    # 单关键词匹配
    for keywords, plan in _KEYWORD_PLANS:
        if any(kw in instr_lower for kw in keywords):
            logger.info("Mock 关键词匹配: %s", keywords)
            return plan

    logger.info("Mock 默认拆解")
    return _MOCK_PLANS["default"]


# ============================================================================
# API
# ============================================================================


async def analyze_and_plan(
    instruction: str,
    novel_context: dict | None = None,
    available_skills: list[dict] | None = None,
) -> list[dict]:
    """分析用户指令，返回拆解后的任务列表。

    Args:
        instruction: 用户自然语言需求，如 "检查第1-3章的伏笔回收情况，并修复发现问题"
        novel_context: 当前小说上下文（可选），包含 title/chapters 等信息
        available_skills: 可用 Skill 列表（可选），每项含 id/name/description

    Returns:
        list[dict]: 任务列表，每项包含 label/agent/detail/depends_on
    """
    # ── Mock 降级 ──
    if is_mock():
        return _match_mock_plan(instruction)

    # ── 构建用户消息 ──
    user_parts = [f"用户需求：{instruction}"]

    if novel_context:
        ctx_str = json.dumps(novel_context, ensure_ascii=False, indent=2)
        user_parts.append(f"\n当前小说上下文：\n{ctx_str}")

    if available_skills:
        skill_desc = "\n".join(
            f"- {s.get('id', '?')}: {s.get('name', '?')} — {s.get('description', '')}"
            for s in available_skills
        )
        user_parts.append(f"\n可用 Skill 列表：\n{skill_desc}")

    user_message = "\n\n".join(user_parts)

    # ── 调用 LLM ──
    try:
        result = await chat(
            system_prompt=SYSTEM_PROMPT,
            user_message=user_message,
            temperature=0.3,
            max_tokens=2048,
            mock_key="test",
        )
        content = result["choices"][0]["message"]["content"]

        # 清理可能的 markdown 代码块包装
        content = content.strip()
        if content.startswith("```"):
            # 移除 ```json 或 ``` 包装
            lines = content.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            content = "\n".join(lines).strip()

        tasks = json.loads(content)

        if not isinstance(tasks, list):
            logger.warning("LLM 返回非数组结果，降级 Mock")
            return _match_mock_plan(instruction)

        # 校验每项必需字段
        for i, t in enumerate(tasks):
            if not isinstance(t, dict):
                raise ValueError(f"task[{i}] 不是 dict")
            t.setdefault("label", f"任务{i+1}")
            t.setdefault("agent", "chapter-reviewer")
            t.setdefault("detail", "")
            t.setdefault("depends_on", [])

        return tasks

    except (json.JSONDecodeError, ValueError) as e:
        logger.warning("LLM 返回解析失败 (%s)，降级 Mock", e)
        return _match_mock_plan(instruction)
    except Exception as e:
        logger.error("LLM 调用异常 (%s)，降级 Mock", e)
        return _match_mock_plan(instruction)
