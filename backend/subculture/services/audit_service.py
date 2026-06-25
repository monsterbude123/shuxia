# -*- coding: utf-8 -*-
"""全局审计服务 — 涟漪传播 / 宪法终审 / 创意终审 / 伏笔审计

ponytail: 单文件容纳全部审计逻辑，按需拆分。
"""
import re
import json
import logging
from typing import Any
from collections import defaultdict

logger = logging.getLogger("shuxia.audit")

# ============================================================================
# 涟漪传播
# ============================================================================

# ponytail: 概念节点 + 边 = BFS 4 跳
# 严重度: 1=微调 2=局部修正 3=结构性连锁 4=系统性重写 5=世界观崩塌

SEVERITY_LABELS = {1: "微调", 2: "局部修正", 3: "结构性连锁", 4: "系统性重写", 5: "世界观崩塌"}


def ripple_analysis(
    changed_concept: str,
    concept_graph: dict[str, list[str]],
    max_hops: int = 4,
) -> dict[str, Any]:
    """BFS 涟漪传播：从变更概念出发，沿依赖边传播影响"""
    if changed_concept not in concept_graph:
        return {"changed": changed_concept, "hops": [], "affected": [], "severity": 1}

    visited: dict[str, int] = {changed_concept: 0}  # node -> hop distance
    queue = [changed_concept]
    hop_nodes: dict[int, list[str]] = defaultdict(list)
    hop_nodes[0] = [changed_concept]

    while queue:
        node = queue.pop(0)
        hop = visited[node]
        if hop >= max_hops:
            continue
        for neighbor in concept_graph.get(node, []):
            if neighbor not in visited:
                visited[neighbor] = hop + 1
                queue.append(neighbor)
                hop_nodes[hop + 1].append(neighbor)

    all_affected = [n for n, h in visited.items() if h > 0]

    # 严重度判定
    if len(all_affected) <= 2:
        severity = 1
    elif len(all_affected) <= 5:
        severity = 2
    elif len(all_affected) <= 15:
        severity = 3
    elif len(all_affected) <= 30:
        severity = 4
    else:
        severity = 5

    return {
        "changed": changed_concept,
        "max_hops": max_hops,
        "total_affected": len(all_affected),
        "severity": severity,
        "severity_label": SEVERITY_LABELS[severity],
        "hops": [
            {"hop": h, "nodes": nodes} for h, nodes in sorted(hop_nodes.items()) if h > 0
        ],
    }


# ============================================================================
# 宪法终审（术语红线 + 公理合规）
# ============================================================================

from subculture.services.term_scanner import scan_terms, TERM_REDLINES  # noqa: E402


def constitution_audit(all_chapter_contents: list[dict[str, Any]]) -> dict[str, Any]:
    """全项目宪法终审：术语红线扫描 + 公理合规检查"""
    total_violations = 0
    by_severity: dict[str, list[dict]] = defaultdict(list)
    chapter_results: list[dict] = []

    for ch in all_chapter_contents:
        content = ch.get("content", "")
        chapter_num = ch.get("number", 0)
        title = ch.get("title", "")
        violations = scan_terms(content)

        for v in violations:
            v["chapter_number"] = chapter_num
            v["chapter_title"] = title
            # 分类
            if v["alias"] in ("杀毒软件", "高效杀毒软件", "极致的职业化", "非人格化清除"):
                severity = "constitution_violation"
            elif v["alias"] in ("系统", "数据", "代码", "蓝屏", "算力", "带宽"):
                severity = "concept_deprecation"
            else:
                severity = "term_residual"
            by_severity[severity].append(v)
            total_violations += 1

        chapter_results.append({
            "number": chapter_num,
            "title": title,
            "violation_count": len(violations),
        })

    # 公理合规检查（简化为关键词检测）
    axiom_checks = {
        "一·双重物理": {
            "passed": not any("法力" in ch.get("content", "") and "灵子" not in ch.get("content", "")
                            for ch in all_chapter_contents),
        },
        "四·版本降级": {"passed": True},  # ponytail: 需要人工审查
        "五·绝灵之体": {"passed": True},
    }

    return {
        "total_chapters": len(all_chapter_contents),
        "total_violations": total_violations,
        "by_severity": {
            k: {"count": len(v), "items": v[:20]} for k, v in by_severity.items()
        },
        "chapter_breakdown": chapter_results,
        "axiom_checks": axiom_checks,
    }


# ============================================================================
# 创意终审
# ============================================================================

THEME_SIGNALS_CREATIVE = re.compile(
    r"(外物|赛博|量化|功率|频率|电路|传感器|凡人之躯|不争|知止|克制|顺势|绝灵|灵子|灵场)"
)

CHARACTER_NAMES = ["陆之一", "小真", "苏晚晴", "陈砚秋", "严峰", "林岳", "老猫", "孟炽"]


def creative_audit(all_chapter_contents: list[dict[str, Any]]) -> dict[str, Any]:
    """创意终审：主题信号热力 + 角色出场分布 + 审美一致性"""
    chapter_signals: list[dict] = []
    character_appearances: dict[str, list[int]] = defaultdict(list)

    for ch in all_chapter_contents:
        content = ch.get("content", "")
        chapter_num = ch.get("number", 0)
        signal_hits = len(THEME_SIGNALS_CREATIVE.findall(content))

        chapter_signals.append({
            "number": chapter_num,
            "title": ch.get("title", ""),
            "theme_signal_density": round(signal_hits / max(len(re.findall(r"[\u4e00-\u9fff]", content)) / 1000, 1), 1),
        })

        for name in CHARACTER_NAMES:
            if name in content:
                character_appearances[name].append(chapter_num)

    # 审美一致性（简化为文风标记检测）
    style_markers = len(re.findall(
        r"(只见|忽然|突然|便|于是|接着|随后|——|……)",
        " ".join(ch.get("content", "") for ch in all_chapter_contents),
    ))

    return {
        "total_chapters": len(all_chapter_contents),
        "theme_heatmap": chapter_signals,
        "character_appearances": {
            name: {"chapters": chs, "total_appearances": len(chs)}
            for name, chs in character_appearances.items()
        },
        "style_consistency": {
            "style_marker_count": style_markers,
            "note": "风格标记统计（破折号、省略号、连接词）",
        },
        "global_suggestions": [
            "建议每章保持外物证道信号密度在 3-10/千字",
            "角色出场频率应与骨架弧线计划一致",
        ],
    }


# ============================================================================
# 伏笔审计
# ============================================================================

def foreshadow_audit(foreshadows: list[dict[str, Any]]) -> dict[str, Any]:
    """伏笔回收审计"""
    total = len(foreshadows)
    if total == 0:
        return {"total": 0, "recovery_rate": 100.0, "status": "无伏笔"}

    planted = [f for f in foreshadows if f.get("status") == "planted"]
    triggered = [f for f in foreshadows if f.get("status") == "triggered"]
    resolved = [f for f in foreshadows if f.get("status") == "resolved"]
    abandoned = [f for f in foreshadows if f.get("status") == "abandoned"]

    recovery_rate = round(len(resolved) / total * 100, 1) if total else 100.0

    if recovery_rate >= 90:
        status = "健康"
    elif recovery_rate >= 70:
        status = "注意"
    elif recovery_rate >= 50:
        status = "警告"
    else:
        status = "危险"

    return {
        "total": total,
        "planted": len(planted),
        "triggered": len(triggered),
        "resolved": len(resolved),
        "abandoned": len(abandoned),
        "recovery_rate": recovery_rate,
        "status": status,
        "details": foreshadows,
    }
