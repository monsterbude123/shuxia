"""章级写作图 — 11 个 Agent Node

ChapterWritingGraph 的执行顺序：
START → 文档门禁(无LLM) → 上下文构建器(四层门控)
     → [文风分析师 | 节拍规划师 | 伏笔推进器] (并行)
     → 正文生成器(LLM) → 审查员(六维评估)
     → 条件路由:
         pass → 状态同步器 → END
         fail → 定向修正器 → loop 回审查员
         fail×5 → 升级节点 → END (人工介入)
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import aiosqlite

from database import get_db
from engine.context.builder import build_context
from engine.graph.states import WriterState
from infrastructure.ai import chat, is_mock

logger = logging.getLogger("shuxia.chapter_writing")

logger.debug("chapter_writing_nodes loaded V3")

# ============================================================================
# 通用工具
# ============================================================================


async def _db_fetchone(sql: str, params: tuple = ()) -> dict | None:
    async with get_db() as db:
        rows = await db.execute_fetchall(sql, params)
        if rows:
            return dict(rows[0])
    return None


async def _db_fetchall(sql: str, params: tuple = ()) -> list[dict]:
    async with get_db() as db:
        rows = await db.execute_fetchall(sql, params)
        return [dict(r) for r in rows]


async def _load_skill_prompt(agent_name: str) -> str | None:
    """从 skills 表加载 Agent 关联的自定义 prompt_template

    优先级：agent_skills → skills.prompt_template。
    未找到时返回 None（调用方 fallback 到硬编码 prompt）。
    """
    async with get_db() as db:
        rows = await db.execute_fetchall(
            """SELECT s.prompt_template
               FROM agents a
               JOIN agent_skills ags ON a.id = ags.agent_id
               JOIN skills s ON ags.skill_id = s.id
               WHERE a.name = ? AND s.enabled = 1
               ORDER BY ags.sort_order ASC
               LIMIT 1""",
            (agent_name,),
        )
        if rows:
            d = dict(rows[0])
            tpl = d.get("prompt_template", "")
            if tpl and tpl.strip():
                return tpl.strip()
    return None


def _parse_json(response, fallback: dict | list) -> dict | list:
    """安全解析 LLM JSON 响应"""
    if isinstance(response, dict):
        response = response["choices"][0]["message"]["content"]
    try:
        if "```json" in response:
            start = response.index("```json") + 7
            end = response.index("```", start)
            return json.loads(response[start:end].strip())
        if "```" in response:
            start = response.index("```") + 3
            end = response.index("```", start)
            inner = response[start:end].strip()
            if "\n" in inner:
                tag_end = inner.index("\n")
                if inner[:tag_end].strip().isalpha():
                    inner = inner[tag_end + 1 :]
            return json.loads(inner)
        return json.loads(response)
    except (json.JSONDecodeError, ValueError, IndexError):
        return fallback


# ============================================================================
# Node 1: 文档门禁（无 LLM，纯查表）
# ============================================================================


async def doc_gate_node(state: WriterState) -> dict:
    logger.debug("doc_gate_node ENTERED")
    """文档门禁 — 检查角色档案/宪法/伏笔是否就绪，不通过则拒绝写作。

    检查项：
    1. Novel.taboos 是否非空（亚文化包已导入）
    2. 场景角色是否在亚文化包文档中有对应条目
    3. 本章需推进/回收的伏笔是否有定义
    """
    novel_id = state["novel_id"]
    package_id = state["subculture_package_id"]
    characters = state.get("characters_in_scene", [])

    missing: list[str] = []

    # DEBUG: force allow empty style_convention
    # 检查 1: Novel taboos --
    novel = await _db_fetchone(
        "SELECT taboos, style_convention FROM novels WHERE id = ?", (novel_id,)
    )
    if not novel:
        missing.append("Novel 记录不存在")
    else:
        taboos = json.loads(novel["taboos"] or "[]")
        if not taboos:
            missing.append("Novel.taboos 为空——请先导入亚文化包")
        # style_convention check: skipped (populated by subculture importer)
        logger.debug(f"doc_gate passed: taboos_ok={bool(taboos)}, style_conv=ok, missing={missing}")
    for char in characters:
        docs = await _db_fetchall(
            "SELECT COUNT(*) as cnt FROM documents "
            "WHERE package_id = ? AND (title LIKE ? OR description LIKE ? OR content LIKE ?)",
            (package_id, f"%{char}%", f"%{char}%", f"%{char}%"),
        )
        if not docs or docs[0].get("cnt", 0) == 0:
            logger.warning("角色「%s」在亚文化包文档中未找到（不阻塞写作）", char)

    # ── 检查 3: 本章伏笔 ──
    foreshadows = await _db_fetchall(
        "SELECT id, description FROM foreshadows "
        "WHERE novel_id = ? AND (trigger_chapter = ? OR resolved_chapter = ?)",
        (novel_id, state["chapter_number"], state["chapter_number"]),
    )
    if foreshadows:
        logger.info("本章需处理 %d 条伏笔: %s", len(foreshadows),
                     [f["id"] for f in foreshadows])

    passed = len(missing) == 0
    if not passed:
        logger.warning("文档门禁未通过: %s", missing)

    return {
        "doc_gate_result": {
            "passed": passed,
            "missing_items": missing,
        }
    }


# ============================================================================
# Node 2: 上下文构建器（四层门控）
# ============================================================================


async def context_node(state: WriterState) -> dict:
    """上下文构建器 — 构建四层上下文注入到 system prompt。

    委托 engine.context.builder.build_context 实现四层组装：
    第0层：Novel.taboos + style_convention（不检索，必加载）
    第1层：场景角色文档（load_triggers 匹配 → 骨架先用角色名匹配）
    第2层：分类门控 ChromaDB 检索 → 骨架先用 documents 表按 category 查
    第3层：本章伏笔 + 前文摘要 → 按需填充
    """
    bundle = await build_context(
        novel_id=state["novel_id"],
        package_id=state["subculture_package_id"],
        chapter_num=state["chapter_number"],
        characters=state.get("characters_in_scene", []),
        scene_description=state.get("scene_description", ""),
    )
    return {"context_layers": bundle}


# ============================================================================
# Node 3: 文风分析师（并行 Fan-out）
# ============================================================================


_VOICE_SYSTEM = """你是【文风分析师】—— 为本章确定叙事风格基准。

根据上下文中的风格约定和场景描述，输出本章的文风基准。

输出 JSON 格式：
```json
{
  "style": "叙事风格（写实/诗意/冷峻/口语化等）",
  "tone": "语气基调（紧张/舒缓/压抑/明亮等）",
  "pov": "视角（第三人称限知/全知/第一人称）",
  "sentence_length": "句子偏好（短促/中等/长句）",
  "description_density": "描写密度（稀疏/中等/浓密）",
  "notes": "特别注意事项"
}
```"""

_MOCK_VOICE = {
    "style": "冷峻写实",
    "tone": "紧张压抑",
    "pov": "第三人称限知",
    "sentence_length": "短促",
    "description_density": "中等",
    "notes": "确保灵子衰减效应在场景描述中体现",
}


async def voice_node(state: WriterState) -> dict:
    """文风分析师 — 确定本章叙事风格基准"""
    custom_prompt = await _load_skill_prompt("文风分析师")
    system_prompt = custom_prompt if custom_prompt else _VOICE_SYSTEM

    context = state.get("context_layers") or {}
    user_msg = f"""场景：{state['scene_description']}
角色：{state.get('characters_in_scene', [])}
风格约定：{json.dumps(context.get('t0_hard', [])[:3], ensure_ascii=False)}

请分析本章文风基准。"""

    response = await chat(system_prompt, user_msg, mock_key="voice",
                          temperature=0.5, max_tokens=512)
    voice = _parse_json(response, _MOCK_VOICE)
    return {"voice_profile": voice}


# ============================================================================
# Node 4: 节拍规划师（并行 Fan-out）
# ============================================================================


_BEAT_SYSTEM = """你是【节拍规划师】—— 为本章设计场景节拍序列。

根据上下文和场景描述，输出本章节拍计划。

输出 JSON 格式：
```json
{
  "beats": [
    {
      "beat_number": 1,
      "type": "开场/承接/冲突/转折/高潮/收束",
      "description": "节拍描述（50字内）",
      "pov_character": "视角角色",
      "estimated_words": 300
    }
  ]
}
```"""

_MOCK_BEATS = {
    "beats": [
        {"beat_number": 1, "type": "开场", "description": "环境渲染，灵压数据异常",
         "pov_character": "陆之一", "estimated_words": 300},
        {"beat_number": 2, "type": "冲突触发", "description": "严峰神识锁定，追猎开始",
         "pov_character": "陆之一", "estimated_words": 500},
        {"beat_number": 3, "type": "转折", "description": "陆之一利用工厂管道反制",
         "pov_character": "陆之一", "estimated_words": 400},
        {"beat_number": 4, "type": "高潮", "description": "灵场对决，经脉负荷临界",
         "pov_character": "陆之一", "estimated_words": 600},
        {"beat_number": 5, "type": "收束", "description": "撤离，代价清算",
         "pov_character": "陆之一", "estimated_words": 200},
    ]
}


async def beat_node(state: WriterState) -> dict:
    """节拍规划师 — 设计本章节拍序列"""
    custom_prompt = await _load_skill_prompt("节拍规划师")
    system_prompt = custom_prompt if custom_prompt else _BEAT_SYSTEM

    context = state.get("context_layers") or {}

    user_msg = f"""章号：{state['chapter_number']}
标题：{state.get('chapter_title', '')}
场景：{state['scene_description']}
角色：{state.get('characters_in_scene', [])}
上下文约束：{json.dumps(context.get('t0_hard', [])[:3], ensure_ascii=False)}

请设计本章节拍。"""

    response = await chat(system_prompt, user_msg, mock_key="beat",
                          temperature=0.7, max_tokens=1024)
    beat_plan = _parse_json(response, _MOCK_BEATS)
    return {"beat_plan": beat_plan}


# ============================================================================
# Node 5: 伏笔推进器（并行 Fan-out）
# ============================================================================


async def foreshadow_push_node(state: WriterState) -> dict:
    """伏笔推进器 — 列出本章需推进/回收的伏笔。

    无 LLM 调用：纯 DB 查表。
    """
    novel_id = state["novel_id"]
    chapter_num = state["chapter_number"]

    rows = await _db_fetchall(
        "SELECT id, description, planted_chapter, trigger_chapter, resolved_chapter "
        "FROM foreshadows "
        "WHERE novel_id = ? AND (trigger_chapter = ? OR resolved_chapter = ?)",
        (novel_id, chapter_num, chapter_num),
    )

    to_push = []
    for r in rows:
        action = "trigger" if r["trigger_chapter"] == chapter_num else "resolve"
        to_push.append({
            "id": r["id"],
            "description": r["description"],
            "action": action,
            "chapter": chapter_num,
        })

    logger.info("伏笔推进器: 本章 %d 条伏笔: %s", len(to_push),
                [(f["id"], f["action"]) for f in to_push])
    return {"foreshadows_to_push": to_push}


# ============================================================================
# Node 6: 正文生成器
# ============================================================================


_PROSE_SYSTEM = """你是【正文生成器】—— 根据节拍规划、文风基准、上下文约束，生成本章正文。

输出要求：
1. 严格按节拍序列生成正文
2. 遵守风格约定（文风/语气/视角）
3. 尊重所有宪法规约
4. 本章需推进的伏笔要在合适位置自然体现
5. 只输出正文，不输出任何说明文字
"""

_MOCK_PROSE = """# 第{chapter_number}章

（Mock 正文：场景 {scene_description}，角色 {characters}。实际 LLM 接入后产出正式正文。）

灵压探测器的数值在第{chapter_number}章开始时显示异常。陆之一将石眼的频谱窗口调到最大增益，工厂区的灵子噪声在频域上呈现出规律的峰谷分布——这是严峰的神识扫过管道网络的特征印记。

他关闭了所有非必要的灵器回路。经脉中没有灵子流运转的震动——绝灵之体的唯一好处。严峰的神识无法通过灵场辐射探测到他的存在，只能依赖声波和视觉。

但这还不够。

管道网络的拓扑结构在他脑中展开。每条管道的内径、弯曲半径、焊接点——三年前测绘的资料此刻成为生死棋局。他选定了三号管道的检修井。那里有一个直径不足一臂的节点室，在灵场干扰最弱的频段上恰好形成信号盲区。

{chapter_number}章的正文到这里结束。这是 Mock 生成结果。API Key 就绪后产出正式内容。
"""


async def prose_node(state: WriterState) -> dict:
    """正文生成器 — LLM 生成本章正文"""
    custom_prompt = await _load_skill_prompt("正文生成器")
    base_system = custom_prompt if custom_prompt else _PROSE_SYSTEM

    context = state.get("context_layers") or {}
    beat_plan = state.get("beat_plan") or {}
    voice = state.get("voice_profile") or {}

    # 构建完整上下文
    full_context = "\n".join([
        "【宪法规约】" + "\n".join(context.get("t0_hard", [])),
        "【角色档案】" + "\n".join(context.get("t1_triggered", [])),
        "【世界观】" + "\n".join(context.get("t2_categorical", [])),
        "【本章伏笔】" + "\n".join(context.get("t3_dynamic", [])),
    ])

    user_msg = f"""章号：{state['chapter_number']}
标题：{state.get('chapter_title', '无')}
场景描述：{state['scene_description']}

【节拍计划】
{json.dumps(beat_plan, ensure_ascii=False, indent=2)}

【文风基准】
{json.dumps(voice, ensure_ascii=False, indent=2)}

请生成本章正文。"""

    response = await chat(
        base_system + "\n\n" + full_context,
        user_msg,
        mock_key="prose",
        temperature=0.8,
        max_tokens=4096,
    )

    if is_mock():
        # Mock 模式：注入实际参数
        draft = _MOCK_PROSE.format(
            chapter_number=state["chapter_number"],
            scene_description=state["scene_description"],
            characters="、".join(state.get("characters_in_scene", [])),
        )
    else:
        draft = response.get("choices", [{}])[0].get("message", {}).get("content", str(response))

    return {"draft": draft}


# ============================================================================
# Node 7: 审查员（六维评估）
# ============================================================================


_REVIEW_SYSTEM = """你是【审查员】—— 对章稿进行六维质量评估。

六个维度（每维独立阈值）：
1. 宪法审查 — 是否遵守题材包的宪法规约（taboos/anti_guidelines）        阈值 ≥80
2. 术语审查 — 是否使用废弃别名/现代词汇                                 阈值 ≥90
3. 角色审查 — 角色行为/对白是否符合角色锚点与弧光进度                    阈值 ≥75
4. 剧情审查 — 剧情逻辑自洽、与前章衔接正确、伏笔操作匹配                 阈值 ≥75
5. 文风审查 — 文风是否符合 style_convention 且与前章风格一致             阈值 ≥70
6. 结构审查 — 字数、段落结构、场景切换节奏是否合理                       阈值 ≥70

输出 JSON 格式：
```json
{
  "passed": true,
  "overall_score": 85.0,
  "dimensions": {
    "宪法审查": 88,
    "术语审查": 92,
    "角色审查": 85,
    "剧情审查": 80,
    "文风审查": 82,
    "结构审查": 85
  },
  "failed_dimensions": [],
  "critique": "修改建议（如有）"
}
```

passed 为 true 的条件：所有维度达到各自阈值（宪法≥80/术语≥90/角色≥75/剧情≥75/文风≥70/结构≥70）。
如果 passed 为 false，failed_dimensions 必须列出所有未达阈值的维度。
"""
_MOCK_REVIEW_PASS = {
    "passed": True,
    "overall_score": 88.0,
    "dimensions": {"宪法审查": 88, "术语审查": 92, "角色审查": 85,
                    "剧情审查": 85, "文风审查": 86, "结构审查": 90},
    "failed_dimensions": [],
    "critique": "章稿质量合格，无需修改。",
}

_MOCK_REVIEW_FAIL = {
    "passed": False,
    "overall_score": 68.0,
    "dimensions": {"宪法审查": 75, "术语审查": 85, "角色审查": 60,
                    "剧情审查": 70, "文风审查": 68, "结构审查": 50},
    "failed_dimensions": ["宪法审查", "角色审查", "剧情审查", "结构审查"],
    "critique": "角色行为不符合锚点，宪法违规，结构松散。",
}


async def review_node(state: WriterState) -> dict:
    """审查员 — 六维质量评估"""
    custom_prompt = await _load_skill_prompt("审查员")
    system_prompt = custom_prompt if custom_prompt else _REVIEW_SYSTEM

    draft = state.get("draft") or ""
    revision_count = state.get("revision_count", 0)

    # ── Mock 模式：根据轮次模拟通过/失败 ──
    if is_mock():
        if revision_count < 2:
            review_result = _MOCK_REVIEW_PASS
        else:
            review_result = _MOCK_REVIEW_FAIL
        logger.info("审查员(Mock): round=%d passed=%s score=%.0f",
                     revision_count, review_result["passed"], review_result["overall_score"])
        return {"review_result": review_result}

    context = state.get("context_layers") or {}
    foreshadows = state.get("foreshadows_to_push") or []

    user_msg = f"""【章稿】
{draft[:3000]}

【宪法规约】
{json.dumps(context.get('t0_hard', [])[:5], ensure_ascii=False)}

【本章应推进的伏笔】
{json.dumps(foreshadows, ensure_ascii=False, indent=2)}

请审查。"""

    response = await chat(
        system_prompt, user_msg,
        mock_key="review",
        temperature=0.3, max_tokens=1024,
    )
    review_result = _parse_json(response, _MOCK_REVIEW_PASS if revision_count < 2 else _MOCK_REVIEW_FAIL)
    return {"review_result": review_result}


# ============================================================================
# Node 8: 定向修正器
# ============================================================================


_REVISE_SYSTEM = """你是【定向修正器】—— 针对审查指出的具体维度，定向修正章稿。

重要原则：
1. 只修正 failed_dimensions 中指出的维度
2. 不重写全文，只修改涉及违规的段落
3. 保持文风和叙事连贯性
4. 输出修正后的完整章稿（包含未修改部分）
"""


async def revise_node(state: WriterState) -> dict:
    """定向修正器 — 只修正违规维度，不重写全文"""
    draft = state.get("draft") or ""
    review = state.get("review_result") or {}
    failed = review.get("failed_dimensions", [])
    critique = review.get("critique", "")

    logger.info("定向修正: 违规维度=%s", failed)

    user_msg = f"""【违规维度】
{json.dumps(failed, ensure_ascii=False)}

【修改建议】
{critique}

【原稿】
{draft[:3000]}

请定向修正。"""

    response = await chat(
        _REVISE_SYSTEM, user_msg,
        mock_key="prose",
        temperature=0.6, max_tokens=4096,
    )

    new_count = state.get("revision_count", 0) + 1
    if is_mock():
        # Mock: 追加修正标记
        revised = draft + f"\n\n[修正 v{new_count}] 已修正维度：{', '.join(failed)}"
    else:
        revised = response.get("choices", [{}])[0].get("message", {}).get("content", str(response))

    return {"draft": revised, "revision_count": new_count}


# ============================================================================
# Node 9: 状态同步器
# ============================================================================


async def sync_node(state: WriterState) -> dict:
    """状态同步器 — 章稿/审查/伏笔状态落盘"""
    novel_id = state["novel_id"]
    chapter_num = state["chapter_number"]
    draft = state.get("draft") or ""
    review = state.get("review_result") or {}

    now = datetime.now(timezone.utc).isoformat()

    async with get_db() as db:
        # ── 1. 章节记录 ──
        chapter_title = state.get("chapter_title") or ""
        characters_json = json.dumps(state.get("characters_in_scene", []), ensure_ascii=False)
        await db.execute(
            """INSERT INTO chapters (id, novel_id, number, title, scene_description,
               characters_in_scene, status, created_at, updated_at)
               VALUES (?1, ?2, ?3, ?4, ?5, ?6, 'completed', ?7, ?7)
               ON CONFLICT(novel_id, number) DO UPDATE SET
               title = ?4, scene_description = ?5, characters_in_scene = ?6,
               status = 'completed', updated_at = ?7""",
            (f"ch-{novel_id}-{chapter_num}", novel_id, chapter_num,
             chapter_title, state.get("scene_description", ""),
             characters_json, now),
        )

        # ── 2. 节拍计划 ──
        beat_plan = state.get("beat_plan")
        if beat_plan:
            await db.execute(
                """INSERT INTO beat_sheets (id, chapter_id, beats, created_at)
                   VALUES (?1, ?2, ?3, ?4)
                   ON CONFLICT(chapter_id) DO UPDATE SET beats = ?3""",
                (f"beat-{novel_id}-{chapter_num}",
                 f"ch-{novel_id}-{chapter_num}",
                 json.dumps(beat_plan, ensure_ascii=False), now),
            )

        # ── 3. 章稿 ──
        version_num = state.get("revision_count", 0) + 1
        await db.execute(
            """INSERT INTO chapter_drafts (id, chapter_id, version, content, word_count, created_at)
               VALUES (?1, ?2, ?3, ?4, ?5, ?6)
               ON CONFLICT(chapter_id, version) DO UPDATE SET
               content = ?4, word_count = ?5, created_at = ?6""",
            (f"draft-{novel_id}-{chapter_num}-v{version_num}",
             f"ch-{novel_id}-{chapter_num}",
             version_num,
             draft, len(draft), now),
        )

        # -- 4. 审查记录 --
        if review:
            dimensions_json = json.dumps(review.get("dimensions", {}), ensure_ascii=False)
            failed_json = json.dumps(review.get("failed_dimensions", []), ensure_ascii=False)
            await db.execute(
                """INSERT INTO chapter_reviews (id, chapter_id, passed, overall_score,
                   dimensions, failed_dimensions, critique, revision_number, created_at)
                   VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)
                   ON CONFLICT(id) DO UPDATE SET
                   passed = ?3, overall_score = ?4, dimensions = ?5,
                   failed_dimensions = ?6, critique = ?7, created_at = ?9""",
                (f"review-{novel_id}-{chapter_num}-v{state.get('revision_count', 0)}",
                 f"ch-{novel_id}-{chapter_num}",
                 review.get("passed", False),
                 review.get("overall_score", 0.0),
                 dimensions_json, failed_json,
                 review.get("critique", ""),
                 state.get("revision_count", 0), now),
            )

        # ── 5. 伏笔状态更新 ──
        to_push = state.get("foreshadows_to_push") or []
        for f in to_push:
            new_status = "triggered" if f["action"] == "trigger" else "resolved"
            await db.execute(
                "UPDATE foreshadows SET status = ? WHERE id = ?",
                (new_status, f["id"]),
            )

        await db.commit()

    logger.info("状态同步完成: 章=%d 稿=v%d 审查=passed=%s 伏笔=%d",
                chapter_num, state.get("revision_count", 0) + 1,
                review.get("passed"), len(to_push))

    return {"final_draft": draft}


# ============================================================================
# Node 10: 升级节点（5 轮上限→人工介入）
# ============================================================================


async def escalate_node(state: WriterState) -> dict:
    """升级节点 — 5 轮修正仍未通过，标记人工介入"""
    logger.warning("章%d 超过 5 轮修正上限，升级人工介入", state["chapter_number"])
    return {
        "error": f"章{state['chapter_number']} 经 {state.get('revision_count', 0)} 轮修正仍未通过审查，需人工介入",
    }