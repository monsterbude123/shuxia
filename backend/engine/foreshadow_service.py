# ponytail: simple ratio math, add configurable ratios if per-genre tuning needed
"""伏笔服务 — 比例算法、统计、播种计划生成"""

from __future__ import annotations

import math
from typing import Any

# ═══════════════════════════════════════════════════════════════
# 常量
# ═══════════════════════════════════════════════════════════════

DEFAULT_VOLUME_RATIOS = [0.40, 0.20, 0.20, 0.15, 0.05]

CATEGORY_TARGETS = {
    "character": 0.30,
    "event": 0.30,
    "worldbuilding": 0.25,
    "emotional": 0.15,
}

CATEGORY_TOLERANCE = 0.05  # ±5% 容差

STATUS_ORDER = ("planted", "triggered", "resolved")


# ═══════════════════════════════════════════════════════════════
# 比例分配算法
# ═══════════════════════════════════════════════════════════════

async def calculate_foreshadow_distribution(
    total_foreshadows: int,
    volume_count: int = 5,
) -> dict[int, int]:
    """按 40/20/20/15/5 比例分配伏笔到各卷。

    返回值: {1: count, 2: count, ...}，余数分配到第一卷。
    """
    if volume_count <= 0:
        return {}

    ratios = DEFAULT_VOLUME_RATIOS[:volume_count]
    if len(ratios) < volume_count:
        # 超出预定义比例时均匀分配
        remaining = volume_count - len(ratios)
        remaining_ratio = 1.0 - sum(ratios)
        ratios.extend([remaining_ratio / remaining] * remaining)

    # 归一化确保和为 1
    ratio_sum = sum(ratios)
    if ratio_sum > 0:
        ratios = [r / ratio_sum for r in ratios]

    distribution: dict[int, int] = {}
    remainder = total_foreshadows

    for vol_idx in range(volume_count - 1):
        count = math.floor(total_foreshadows * ratios[vol_idx])
        distribution[vol_idx + 1] = count
        remainder -= count

    # 余数全部给最后一卷（卷五）
    distribution[volume_count] = remainder

    return distribution


# ═══════════════════════════════════════════════════════════════
# 统计
# ═══════════════════════════════════════════════════════════════

async def compute_foreshadow_stats(
    novel_id: str,
    db: Any,
) -> dict[str, Any]:
    """统计: total, planted, triggered, resolved, unresolved, by_category, by_volume, coverage_pct"""
    db.row_factory = await _get_row_factory(db)

    rows = await db.execute_fetchall(
        "SELECT status, planted_chapter "
        "FROM foreshadows WHERE novel_id = ?",
        (novel_id,),
    )

    total = len(rows)
    if total == 0:
        return {
            "total": 0,
            "by_status": {"planted": 0, "triggered": 0, "resolved": 0},
            "by_category": {},
            "by_volume": {},
            "unresolved_ratio": 0.0,
            "coverage_pct": 0.0,
        }

    # 按状态统计
    by_status: dict[str, int] = {s: 0 for s in STATUS_ORDER}
    by_volume: dict[str, int] = {}

    for row in rows:
        r = dict(row)
        status = r.get("status", "planted")
        by_status[status] = by_status.get(status, 0) + 1

        # planted_chapter 映射到卷（假设每卷 20 章）
        ch = r.get("planted_chapter", 0) or 0
        vol = math.ceil(ch / 20) if ch > 0 else 1
        vol_key = str(vol)
        by_volume[vol_key] = by_volume.get(vol_key, 0) + 1

    resolved = by_status.get("resolved", 0)
    unresolved_ratio = round((total - resolved) / total, 4) if total > 0 else 0.0

    # 覆盖率 = 已回收数占总数百分比（refined: 已推进+已回收视为活跃覆盖）
    active_covered = by_status.get("triggered", 0) + resolved
    coverage_pct = round(active_covered / total * 100, 1) if total > 0 else 0.0

    return {
        "total": total,
        "by_status": by_status,
        "by_category": {},
        "by_volume": dict(sorted(by_volume.items(), key=lambda x: int(x[0]))),
        "unresolved_ratio": unresolved_ratio,
        "coverage_pct": coverage_pct,
    }


async def _get_row_factory(db: Any) -> Any:
    """安全获取 aiosqlite.Row 工厂"""
    try:
        import aiosqlite
        return aiosqlite.Row
    except ImportError:
        return None


# ═══════════════════════════════════════════════════════════════
# 播种计划生成
# ═══════════════════════════════════════════════════════════════

async def generate_seeding_plan(
    novel_id: str,
    db: Any,
) -> list[dict[str, Any]]:
    """为当前小说生成伏笔播种计划框架。

    返回每卷的建议伏笔数、分类分布建议。实际内容需配合 LLM 生成。
    """
    # 统计当前已存在的伏笔数
    db.row_factory = await _get_row_factory(db)

    rows = await db.execute_fetchall(
        "SELECT COUNT(*) AS cnt FROM foreshadows WHERE novel_id = ?",
        (novel_id,),
    )
    existing = dict(rows[0])["cnt"] if rows else 0

    # 获取小说章节数以确定卷数
    ch_rows = await db.execute_fetchall(
        "SELECT COUNT(*) AS cnt FROM chapters WHERE novel_id = ?",
        (novel_id,),
    )
    total_chapters = dict(ch_rows[0])["cnt"] if ch_rows else 0
    volume_count = max(1, math.ceil(total_chapters / 20))

    # 目标总数 = 已有 + 建议新增（占位逻辑，实际应由用户设定）
    target_total = max(existing, 100)  # 至少 100 的目标

    vol_dist = await calculate_foreshadow_distribution(target_total, volume_count)

    plan = []
    for vol_num in range(1, volume_count + 1):
        vol_target = vol_dist.get(vol_num, 0)
        vol_existing = 0

        # 统计该卷已有的伏笔
        if existing > 0:
            vol_rows = await db.execute_fetchall(
                "SELECT COUNT(*) AS cnt FROM foreshadows "
                "WHERE novel_id = ? AND planted_chapter >= ? AND planted_chapter <= ?",
                (novel_id, (vol_num - 1) * 20 + 1, vol_num * 20),
            )
            vol_existing = dict(vol_rows[0])["cnt"] if vol_rows else 0

        plan_item: dict[str, Any] = {
            "volume": vol_num,
            "target": vol_target,
            "existing": vol_existing,
            "needed": max(0, vol_target - vol_existing),
            "category_targets": {
                cat: max(1, round(vol_target * ratio))
                for cat, ratio in CATEGORY_TARGETS.items()
            },
        }
        plan.append(plan_item)

    return plan
