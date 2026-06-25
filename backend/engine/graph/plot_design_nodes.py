"""剧情设计图 — 7 个 Agent Node

PlotDesignGraph 7步管线（Spec：核心创意→故事大纲→分卷主题→章节拆分→节拍分配→高潮设计→最终确认）：
START → 大纲规划师(含核心创意) → 故事线设计师 → 伏笔设计师
    → [角色关系分析师 | 世界观校验师] (并行)
    → 节拍分配器 → 人工审阅(含高潮设计+最终确认) → END

每个 Node 返回 PlotDesignState 的部分更新。
"""

from __future__ import annotations

import json
import logging

from engine.graph.states import PlotDesignState
from infrastructure.ai import chat

logger = logging.getLogger("shuxia.plot_design")

# ============================================================================
# 提示词加载：CPMS 优先，回退硬编码
# ============================================================================

def _get_system_prompt(cpms_key: str, fallback: str) -> str:
    """ponytail: CPMS first, hardcoded fallback"""
    try:
        from infrastructure.ai.cpms import get_cpms
        node = get_cpms().get(cpms_key)
        if node and node.system_prompt:
            return node.system_prompt
    except Exception:
        pass
    return fallback

# ============================================================================
# 通用：JSON 解析 + 错误处理
# ============================================================================


def _parse_json(response, fallback_key: str) -> dict | list:
    """安全解析 LLM JSON 响应，失败时返回 mock 数据"""
    if isinstance(response, dict):
        response = response["choices"][0]["message"]["content"]
    try:
        # 尝试提取 JSON 块（LLM 可能包裹在 ```json 中）
        if "```json" in response:
            start = response.index("```json") + 7
            end = response.index("```", start)
            return json.loads(response[start:end].strip())
        if "```" in response:
            start = response.index("```") + 3
            end = response.index("```", start)
            content = response[start:end].strip()
            # 去掉可能的语言标记
            if "\n" in content:
                first_line_end = content.index("\n")
                possible_tag = content[:first_line_end].strip()
                if possible_tag.isalpha():
                    content = content[first_line_end + 1 :]
            return json.loads(content)
        return json.loads(response)
    except (json.JSONDecodeError, ValueError, IndexError) as e:
        logger.warning("JSON 解析失败，降级 mock: %s → %s", fallback_key, e)
        from infrastructure.ai.llm_client import _MOCK_RESPONSES
        fallback = _MOCK_RESPONSES.get(fallback_key, "{}")
        return json.loads(fallback)


# ============================================================================
# Node 1: 大纲规划师
# ============================================================================


_OUTLINE_SYSTEM = """你是【大纲规划师】—— 专业的小说结构设计师。

根据用户提供的小说标题和亚文化世界观约束，按以下**7步管线**设计一份完整大纲。

输出要求（7步管线）：
1. **核心创意**：一句话概括小说的核心冲突和独特卖点
2. **故事大纲**：按卷→部→章三级结构拆解，每章附一句话概要
3. **分卷主题**：每卷标注主题、情绪基调和核心哲学命题
4. **章节拆分**：每章标注预计字数范围（min_words/max_words）和叙事视角
5. **节拍分配**：每章标注关键节拍（inciting/crisis/climax/resolution）
6. **高潮设计**：标注全书最高潮的卷/章位置，描述高潮场景的戏剧张力来源
7. **最终确认**：自检大纲是否对齐亚文化包宪法规约（taboos），标注风险点

体量合理（第一个版本 1-3 卷，每卷 1-3 部，每部 3-5 章）
尊重亚文化包的宪法规约（taboos）—— 大纲中的事件不得违反任何条约

仅输出 JSON，格式如下（保留 volumes 向后兼容，新增7阶段字段）：
``json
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
            {"number": 1, "title": "章标题", "synopsis": "一句话概要"},
            ...
          ]
        }
      ]
    }
  ]
}
```"""


async def outline_node(state: PlotDesignState) -> dict:
    """大纲规划师 — 拆分卷/部/幕"""
    user_msg = f"""小说标题：{state['novel_title']}
亚文化世界观约束：
{json.dumps(state.get('_taboos', []), ensure_ascii=False, indent=2)}

请设计大纲。"""

    prompt = _get_system_prompt("plot_outline", _OUTLINE_SYSTEM)
    response = await chat(prompt, user_msg, mock_key="outline")
    outline = _parse_json(response, "outline")
    return {"outline": outline}


# ============================================================================
# Node 2: 故事线设计师
# ============================================================================


_STORYLINE_SYSTEM = """你是【故事线设计师】—— 专业的多线叙事规划师。

根据小说的**大纲**，设计 1-4 条故事线。每条故事线有自己的弧光和里程碑。

输出要求：
1. 每条故事线包括：名称、起止章号、弧光类型、里程碑列表
2. 弧光类型可选：成长弧/堕落弧/救赎弧/复仇弧/探索弧/守护弧
3. 里程碑标注发生的章号和具体事件
4. 仅输出 JSON 数组，格式如下：
```json
[
  {
    "name": "故事线名称",
    "start_chapter": 1,
    "end_chapter": 9,
    "arc_type": "成长弧",
    "milestones": [
      {"chapter": 1, "event": "事件描述"},
      ...
    ]
  }
]
```"""


async def storyline_node(state: PlotDesignState) -> dict:
    """故事线设计师 — 每条线起止章+里程碑"""
    outline = state.get("outline") or {}
    user_msg = f"""大纲：
{json.dumps(outline, ensure_ascii=False, indent=2)}

请设计故事线。"""

    prompt = _get_system_prompt("plot_storyline", _STORYLINE_SYSTEM)
    response = await chat(prompt, user_msg, mock_key="storylines")
    storylines = _parse_json(response, "storylines")
    return {"storylines": storylines}


# ============================================================================
# Node 3: 伏笔设计师
# ============================================================================


_FORESHADOW_SYSTEM = """你是【伏笔设计师】—— 专业的叙事伏笔规划师。

根据小说的**大纲和故事线**，设计伏笔矩阵。每条伏笔包含布设、触发、回收三个节点。

输出要求：
1. 每卷至少 2 条伏笔
2. 每条伏笔包含：描述、布设章号、触发章号、回收章号
3. 回收章号可以为 null（跨卷伏笔）
4. 伏笔之间可以有因果关联（通过描述体现）
5. 仅输出 JSON 数组，格式如下：
```json
[
  {
    "description": "伏笔描述",
    "planted_chapter": 1,
    "trigger_chapter": 3,
    "resolved_chapter": 6
  }
]
```"""


async def foreshadow_node(state: PlotDesignState) -> dict:
    """伏笔设计师 — 伏笔矩阵"""
    outline = state.get("outline") or {}
    storylines = state.get("storylines") or []

    user_msg = f"""大纲：
{json.dumps(outline, ensure_ascii=False, indent=2)}

故事线：
{json.dumps(storylines, ensure_ascii=False, indent=2)}

请设计伏笔矩阵。"""

    prompt = _get_system_prompt("plot_foreshadow", _FORESHADOW_SYSTEM)
    response = await chat(prompt, user_msg, mock_key="foreshadows")
    foreshadows = _parse_json(response, "foreshadows")
    return {"foreshadows": foreshadows}


# ============================================================================
# Node 4: 角色关系分析师（并行 Fan-out）
# ============================================================================


_CAST_REL_SYSTEM = """你是【角色关系分析师】—— 专业的人物关系网设计师。

根据小说的**大纲和故事线**，构建角色关系图。

输出要求：
1. 以角色名为 key，每个角色列出其关系列表
2. 关系类型：师徒/竞争/爱慕/仇恨/同盟/利用/对抗/守护
3. 每个关系包含目标和一句关系描述
4. 仅输出 JSON 对象，格式如下：
```json
{
  "角色A": {
    "relations": [
      {"target": "角色B", "type": "师徒", "description": "关系描述"}
    ]
  }
}
```"""


async def cast_rel_node(state: PlotDesignState) -> dict:
    """角色关系分析师 — 构建角色关系网（并行）"""
    outline = state.get("outline") or {}
    storylines = state.get("storylines") or []

    user_msg = f"""大纲：
{json.dumps(outline, ensure_ascii=False, indent=2)}

故事线：
{json.dumps(storylines, ensure_ascii=False, indent=2)}

请分析角色关系。"""

    prompt = _get_system_prompt("plot_cast_rel", _CAST_REL_SYSTEM)
    response = await chat(prompt, user_msg, mock_key="cast_relations")
    cast_relations = _parse_json(response, "cast_relations")
    return {"cast_relations": cast_relations}


# ============================================================================
# Node 5: 世界观校验师（并行 Fan-out）
# ============================================================================


_WORLD_CHECK_SYSTEM = """你是【世界观校验师】—— 专业的世界观一致性审查员。

根据小说的**大纲和亚文化包宪法规约**，检查大纲是否存在世界观违规。

输出要求：
1. 检查大纲中的事件/设定/行为是否违反亚文化包的公理
2. 返回 passed（bool）和 issues 列表
3. 每个 issue 包含 chapter_number、violation、suggestion
4. 仅输出 JSON 对象，格式如下：
```json
{
  "passed": true,
  "issues": [],
  "summary": "审查总结一句话"
}
```"""


async def world_check_node(state: PlotDesignState) -> dict:
    """世界观校验师 — 基于亚文化包检查大纲合规（并行）"""
    outline = state.get("outline") or {}
    # 读取 Novel 的 taboos（由 SubcultureWorldImporter 导入）
    # 在 state 中需要额外传递，先用占位
    taboos = state.get("_taboos", [])

    user_msg = f"""大纲：
{json.dumps(outline, ensure_ascii=False, indent=2)}

宪法公约：
{json.dumps(taboos, ensure_ascii=False, indent=2)}

请审查世界观一致性。"""

    prompt = _get_system_prompt("plot_world_check", _WORLD_CHECK_SYSTEM)
    response = await chat(prompt, user_msg, mock_key="world_check")
    world_check_result = _parse_json(response, "world_check")
    return {"world_check_result": world_check_result}


# ============================================================================
# Node 6: 节拍分配器
# ============================================================================


_BEAT_ALLOCATE_SYSTEM = """你是【节拍分配器】—— 专业的章节节拍规划师。

根据小说的**大纲、故事线、伏笔矩阵、角色关系**，为每一章分配场景序列、出场角色和关联伏笔。

输出要求：
1. 每章一条分配记录
2. 包含：场景序列（2-4个场景）、出场角色列表、关联的伏笔ID列表、关联的故事线里程碑
3. 仅输出 JSON 数组，格式如下：
```json
[
  {
    "chapter_number": 1,
    "scene_sequence": ["开场", "冲突触发", "收束"],
    "characters": ["角色A", "角色B"],
    "foreshadow_ids": ["fs-1"],
    "storyline_milestones": ["里程碑描述"]
  }
]
```"""


async def beat_allocate_node(state: PlotDesignState) -> dict:
    """节拍分配器 — 每章分配场景/角色/伏笔"""
    outline = state.get("outline") or {}
    storylines = state.get("storylines") or []
    foreshadows = state.get("foreshadows") or []
    cast_relations = state.get("cast_relations") or {}

    user_msg = f"""大纲：
{json.dumps(outline, ensure_ascii=False, indent=2)}

故事线：
{json.dumps(storylines, ensure_ascii=False, indent=2)}

伏笔矩阵：
{json.dumps(foreshadows, ensure_ascii=False, indent=2)}

角色关系：
{json.dumps(cast_relations, ensure_ascii=False, indent=2)}

请为每一章分配节拍。"""

    prompt = _get_system_prompt("plot_beat_allocate", _BEAT_ALLOCATE_SYSTEM)
    response = await chat(prompt, user_msg, mock_key="beat_allocation")
    beat_allocation = _parse_json(response, "beat_allocation")
    return {"beat_allocation": beat_allocation}


# ============================================================================
# Node 7: 人工审阅
# ============================================================================


async def human_review_node(state: PlotDesignState) -> dict:
    """人工审阅 — 标记暂停状态。

    实际的暂停由 compile 时的 interrupt_before=["人工审阅"] 实现。
    此 Node 在用户确认后执行，将 human_confirmed 写入状态。
    """
    return {"human_review_paused": True, "human_confirmed": True}
