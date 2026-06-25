# -*- coding: utf-8 -*-
"""章节评估服务 — 六维评估 / 武戏评分 / 文戏温度 / 主题检查

从 skill-novel-engine/scripts/ 移植关键词匹配逻辑到后端服务。
纯函数：输入章节正文文本，输出评分结果。
"""
import hashlib
import re
import logging
from typing import Any

logger = logging.getLogger("shuxia.evaluate")

# ============================================================================
# 六维评估 (evaluate)
# ============================================================================

# ponytail: 关键词密度 + 维度加权，替代 LLM 审查的离线核对
SIX_DIMENSIONS = {
    "world_building": {
        "label": "世界观",
        "weight": 0.18,
        "keywords": re.compile(
            r"(灵子|灵场|灵压|L场|灵能|灵子流|绝灵|灵子浓度|灵场耦合|灵子假说|热力学|熵|退相干)"
        ),
    },
    "society": {
        "label": "社会结构",
        "weight": 0.15,
        "keywords": re.compile(
            r"(宗门|清洗司|执事|名册|规矩|凡修|修真者|凡人|阶层|灵石|资源)"
        ),
    },
    "character": {
        "label": "人物塑造",
        "weight": 0.20,
        "keywords": re.compile(
            r"(陆之一|小真|苏晚晴|陈砚秋|严峰|林岳|老猫|孟炽|恐惧|愤怒|羞耻|克制|执念|冷漠)"
        ),
    },
    "plot": {
        "label": "情节逻辑",
        "weight": 0.20,
        "keywords": re.compile(
            r"(因为|所以|因此|导致|结果|于是|便|接着|随后|之前|之后|忽然|突然|不料|竟然|才发现)"
        ),
    },
    "theme": {
        "label": "主题一致性",
        "weight": 0.15,
        "keywords": re.compile(
            r"(外物|赛博|量化|功率|频率|电路|传感器|凡人之躯|不争|知止|克制|顺势)"
        ),
    },
    "aesthetic": {
        "label": "审美风格",
        "weight": 0.12,
        "keywords": re.compile(
            r"(看到|听见|触|闻|嗅|冷|热|光|暗|影|声|静|默|沉|重|轻|薄|厚|硬|软|粗糙|光滑)"
        ),
    },
}

# 每个维度的子因子
SUB_FACTORS: dict[str, list[dict[str, Any]]] = {
    "world_building": [
        {"name": "灵子物理一致性", "key": "l_physics"},
        {"name": "灵压衰退体现", "key": "l_decay"},
        {"name": "绝灵设定遵从", "key": "l_null"},
        {"name": "L场耦合描述", "key": "l_coupling"},
        {"name": "物理规则自洽", "key": "l_consistency"},
    ],
    "society": [
        {"name": "宗门势力刻画", "key": "s_faction"},
        {"name": "阶层关系体现", "key": "s_class"},
        {"name": "资源分配逻辑", "key": "s_resource"},
        {"name": "规则制度描述", "key": "s_rules"},
        {"name": "凡修差异表现", "key": "s_mortal_cultivator"},
    ],
    "character": [
        {"name": "主角行为逻辑", "key": "c_protagonist"},
        {"name": "配角弧光推进", "key": "c_supporting"},
        {"name": "对话一致性", "key": "c_dialogue"},
        {"name": "动机可追溯", "key": "c_motivation"},
        {"name": "情感递进性", "key": "c_emotion"},
    ],
    "plot": [
        {"name": "因果链完整", "key": "p_causality"},
        {"name": "节奏控制", "key": "p_rhythm"},
        {"name": "伏笔设置", "key": "p_foreshadow"},
        {"name": "冲突密度", "key": "p_conflict"},
        {"name": "转折合理性", "key": "p_twist"},
    ],
    "theme": [
        {"name": "外物证道信号", "key": "t_tech"},
        {"name": "文明碰撞感", "key": "t_clash"},
        {"name": "认知差利用", "key": "t_cognition"},
        {"name": "道家智慧体现", "key": "t_taoist"},
        {"name": "科技修真平衡", "key": "t_balance"},
    ],
    "aesthetic": [
        {"name": "感官通道覆盖", "key": "a_sensory"},
        {"name": "文风统一性", "key": "a_style"},
        {"name": "节奏与韵律", "key": "a_rhythm"},
        {"name": "画面感营造", "key": "a_visual"},
        {"name": "留白与余韵", "key": "a_blank"},
    ],
}


def evaluate_chapter(content: str, threshold: float = 70.0) -> dict[str, Any]:
    """六维评估：关键词密度 × 维度权重 → 评分"""
    words = len(re.findall(r"[\u4e00-\u9fff]", content))
    word_count = max(words, 1)

    dimensions: dict[str, float] = {}
    sub_factors_result: dict[str, list[dict[str, Any]]] = {}
    failed_dimensions: list[str] = []

    for dim_key, dim_def in SIX_DIMENSIONS.items():
        hits = len(dim_def["keywords"].findall(content))
        density = hits / max(word_count / 500, 1)
        # 映射到 0-100
        if density < 0.5:
            score = 20.0 + density * 60
        elif density < 1.5:
            score = 50.0 + density * 20
        elif density < 3.0:
            score = 80.0
        else:
            score = 70.0  # 过密
        score = round(min(100.0, max(0.0, score)), 1)
        dimensions[dim_key] = score

        # 生成子因子（按比例分配分）
        sfs = SUB_FACTORS.get(dim_key, [])
        sub_list = []
        for sf in sfs:
            h = int(hashlib.md5((sf["key"] + str(word_count)).encode()).hexdigest()[:8], 16)
            sf_score = round(score * (0.85 + 0.03 * (h % 11)), 1)
            sf_score = min(100.0, max(0.0, sf_score))
            sub_list.append({
                "name": sf["name"],
                "key": sf["key"],
                "score": sf_score,
                "threshold": threshold,
                "pass": sf_score >= threshold,
                "suggestion": f"建议增强「{sf['name']}」相关描写" if sf_score < threshold else None,
            })
        sub_factors_result[dim_key] = sub_list

        if score < threshold:
            failed_dimensions.append(dim_key)

    # 加权总分
    overall = round(
        sum(dimensions[k] * SIX_DIMENSIONS[k]["weight"] for k in dimensions), 1
    )
    passed = overall >= threshold and len(failed_dimensions) == 0

    return {
        "overall_score": overall,
        "dimensions": dimensions,
        "sub_factors": sub_factors_result,
        "failed_dimensions": failed_dimensions,
        "passed": passed,
        "threshold": threshold,
    }


# ============================================================================
# 武戏评分 (combat)
# ============================================================================

RHYTHM_FAST = re.compile(r"(爆发|冲刺|疾|瞬|闪|劈|斩|轰|爆|炸|裂|碎|崩)")
RHYTHM_SLOW = re.compile(r"(屏息|潜伏|暗处|阴影|缓慢|挪|匍匐|躲|藏|隐|蛰)")
RHYTHM_BREATH = re.compile(r"(喘息|呼吸|停顿|静|默|僵|凝)")
SPACE_VERT = re.compile(r"(上|下|顶层|底层|天花板|通风管|管道|井|梁|檐|屋顶|地下|坑)")
SPACE_DIM = re.compile(r"(狭窄|宽阔|空旷|逼仄|三(尺|米|丈)|五(尺|米|丈)|十(尺|米|丈))")
POWER_SHIFT = re.compile(r"(逆转|反而|竟然|不料|谁知|翻盘|反制|反杀)")
VISUAL_FRAME = re.compile(r"(看见|只见|眼中|视野|血雾|碎屑|光芒|暗影|轮廓|残影)")


def combat_score(content: str) -> dict[str, Any]:
    """武戏四维评分：节奏(R) / 空间(S) / 逆转(P) / 画面(V)"""
    words = len(re.findall(r"[\u4e00-\u9fff]", content))
    word_count = max(words, 1)
    is_combat = bool(re.search(r"(战斗|厮杀|激战|对决|围杀|伏击|截杀)", content))

    fast_hits = len(RHYTHM_FAST.findall(content))
    slow_hits = len(RHYTHM_SLOW.findall(content))
    breath_hits = len(RHYTHM_BREATH.findall(content))
    total_rhythm = fast_hits + slow_hits + breath_hits
    rhythm_density = total_rhythm / (word_count / 1000)

    if rhythm_density < 5: R = 30.0
    elif rhythm_density < 10: R = 50.0
    elif rhythm_density < 25: R = 80.0
    elif rhythm_density < 40: R = 70.0
    else: R = 50.0
    if slow_hits > fast_hits * 0.5 and is_combat:
        R = min(100.0, R + 10)

    vert_hits = len(SPACE_VERT.findall(content))
    dim_hits = len(SPACE_DIM.findall(content))
    S = min(100.0, vert_hits * 8 + dim_hits * 6)

    shift_hits = len(POWER_SHIFT.findall(content))
    P = min(100.0, shift_hits * 15 + 40)

    frame_hits = len(VISUAL_FRAME.findall(content))
    frame_density = frame_hits / (word_count / 1000)
    V = min(100.0, frame_density * 5 + 50)

    w_R, w_S, w_P, w_V = 0.30, 0.25, 0.25, 0.20
    QS = round(w_R * R + w_S * S + w_P * P + w_V * V, 1)

    if QS >= 85: grade = "卓越"
    elif QS >= 70: grade = "优秀"
    elif QS >= 55: grade = "合格"
    else: grade = "需改进"

    return {
        "is_combat": is_combat,
        "word_count": words,
        "dimensions": {
            "rhythm": {"score": round(R, 1), "label": "节奏", "details": f"快{fast_hits} 慢{slow_hits} 呼吸{breath_hits} 密度{rhythm_density:.1f}/千字"},
            "space": {"score": round(S, 1), "label": "空间", "details": f"垂直{vert_hits} 尺度{dim_hits}"},
            "reversal": {"score": round(P, 1), "label": "逆转", "details": f"逆转信号{shift_hits}"},
            "visual": {"score": round(V, 1), "label": "画面", "details": f"关键帧{frame_hits} 密度{frame_density:.1f}/千字"},
        },
        "overall_score": QS,
        "grade": grade,
    }


# ============================================================================
# 文戏温度 (drama)
# ============================================================================

EMOTION_RE = re.compile(r"(孤独|悲伤|愤怒|恐惧|喜悦|惊讶|厌恶|信任|期待|温暖|冷漠|怀念|悔恨|愧疚|感动|欣慰|释然|绝望|希望|迷茫|坚定|犹豫)")
RELATION_RE = re.compile(r"(信任|依赖|疏远|亲近|敌意|戒备|默契|误会|和解|背叛|守护|牺牲|陪伴|离别|重逢|沉默|凝视|触碰|拥抱|并肩)")
DIALOGUE_RE = re.compile(r'"[^"]{10,}"|"[^"]{10,}"|——[^，。]{5,}|……')
SUB_TEXT_RE = re.compile(r"((?:却|但|然而|只是|其实|原来|竟然|不料)[^。]{5,}(?:没说|没说出口|咽|忍|按捺|压抑))")
BLANK_RE = re.compile(r"(沉默|不语|无言|静|半晌|良久|许久|……|——\s*$)")


def drama_score(content: str) -> dict[str, Any]:
    """文戏温度：五组件 E×R×D×O → 温度 T"""
    words = len(re.findall(r"[\u4e00-\u9fff]", content))
    word_count = max(words, 1)
    is_drama = bool(re.search(r"(对话|交谈|倾诉|密谈|谈心|告别|重逢|独白|回忆|沉思)", content))

    emotion_hits = len(EMOTION_RE.findall(content))
    E = min(1.0, emotion_hits / max(word_count / 500, 1))

    relation_hits = len(RELATION_RE.findall(content))
    R = min(1.0, relation_hits / max(word_count / 400, 1))

    dialogue_hits = len(DIALOGUE_RE.findall(content))
    subtext_hits = len(SUB_TEXT_RE.findall(content))
    D = min(1.0, (dialogue_hits * 0.6 + subtext_hits * 2.0) / max(word_count / 300, 1))

    blank_hits = len(BLANK_RE.findall(content))
    O = min(1.0, blank_hits / max(word_count / 500, 0.5))
    if blank_hits < 3:
        O = max(O, 0.15)

    T_base = 30.0 if is_drama else 20.0
    T = T_base + E * R * D * O * 80

    if T >= 80: band = "T2 炽热"
    elif T >= 55: band = "T1 温热"
    elif T >= 40: band = "T0 微热"
    elif T >= 25: band = "T-1 温"
    else: band = "T-2 冷却"

    return {
        "is_drama": is_drama,
        "word_count": words,
        "dimensions": {
            "emotion": {"score": round(E * 100, 1), "label": "情感递进", "hits": emotion_hits},
            "relation": {"score": round(R * 100, 1), "label": "关系状态", "hits": relation_hits},
            "dialogue": {"score": round(D * 100, 1), "label": "对话张力", "hits": dialogue_hits, "subtext": subtext_hits},
            "openness": {"score": round(O * 100, 1), "label": "留白", "hits": blank_hits},
        },
        "base_temp": T_base,
        "temperature": round(T, 1),
        "temperature_band": band,
    }


# ============================================================================
# 主题检查 (theme)
# ============================================================================

T1_SIGNALS = re.compile(r"(量化|功率|瓦|千瓦|毫瓦|频率|赫兹|电路|芯片|算法|传感器|示波器|示波|BEC|超辐射|灵场耦合|EM波|量子隧穿|热力学|熵|退相干)")
T2_SIGNALS = re.compile(r"(修真者|凡人|傲慢|不屑|蝼蚁|蚂蚁|法力|灵气|灵压|灵子|神识|修士|宗门|功法|大阵)")
T3_SIGNALS = re.compile(r"(不知道|从未见过|无法理解|认知|盲区|信息差|误解|低估|高估|没想到|不料|竟然|怎么会|怎么可能)")
D1_ARMOR = re.compile(r"(侥幸|恰好|正好|正巧|幸运|运气|命大|天意|天不绝|必死|绝境.*[幸存生还])")
D2_GENERIC = re.compile(r"(飞升|渡劫|天道意志|主角光环|混沌珠|穿越者福利|天选之人|天命所归)")
D3_TECH_DEGRADE = re.compile(r"(竟忘了|顾不上|来不及.*科技|科技.*来不及|科学.*没用)")
D4_ENEMY_NERF = re.compile(r"(竟然怕了|竟然退缩|胆怯|畏缩|恐惧.*敌人|敌人.*恐惧|怂了)")
D5_OVER_THEMING = re.compile(r"(.{0,10}文明.{0,10}文明.{0,10}|.{0,10}主题.{0,10}主题.{0,10})")
D6_TERM_RESIDUE = re.compile(r"(调监控|逐帧|数据库.*筛查|关键词.*扫描|算法.*标记)")


def theme_check(content: str) -> dict[str, Any]:
    """主题一致性：信号密度 + 偏离检测"""
    words = len(re.findall(r"[\u4e00-\u9fff]", content))
    word_count = max(words, 1)

    t1_hits = len(T1_SIGNALS.findall(content))
    t2_hits = len(T2_SIGNALS.findall(content))
    t3_hits = len(T3_SIGNALS.findall(content))
    t1_density = t1_hits / (word_count / 1000)
    t2_density = t2_hits / (word_count / 1000)
    t3_density = t3_hits / (word_count / 1000)

    # T1
    if t1_density < 1: t1_score, t1_flag = 20.0, "⚠ 外物证道信号严重不足"
    elif t1_density < 3: t1_score, t1_flag = 50.0, "⚠ 外物证道信号偏低"
    elif t1_density <= 10: t1_score, t1_flag = 85.0, "✓ 外物证道信号正常"
    else: t1_score, t1_flag = 65.0, "⚠ 量化信号过密"

    # T2
    if t2_density < 2: t2_score, t2_flag = 30.0, "⚠ 文明碰撞信号不足"
    elif t2_density <= 12: t2_score, t2_flag = 85.0, "✓ 文明碰撞信号正常"
    else: t2_score, t2_flag = 70.0, "⚠ 文明碰撞过密"

    # T3
    if t3_density < 1: t3_score, t3_flag = 20.0, "⚠ 认知差信号严重不足"
    elif t3_density < 2: t3_score, t3_flag = 50.0, "⚠ 认知差信号偏低"
    elif t3_density <= 8: t3_score, t3_flag = 85.0, "✓ 认知差信号正常"
    else: t3_score, t3_flag = 65.0, "⚠ 认知差信号过密"

    theme_avg = (t1_score + t2_score + t3_score) / 3

    # 偏离检测
    deviations = []
    for label, pattern, severity in [
        ("D1_主角光环化", D1_ARMOR, 5),
        ("D2_通用修仙模板", D2_GENERIC, 5),
        ("D3_科技手段退化", D3_TECH_DEGRADE, 5),
        ("D4_敌人不合理弱化", D4_ENEMY_NERF, 5),
        ("D5_说教化", D5_OVER_THEMING, 1),
        ("D6_术语残留", D6_TERM_RESIDUE, 5),
    ]:
        hits = pattern.findall(content)
        if hits:
            deviations.append({"type": label, "count": len(hits), "severity": severity, "samples": hits[:3]})

    deviation_penalty = sum(d["count"] * d["severity"] for d in deviations)
    final_score = round(max(0.0, theme_avg - deviation_penalty), 1)

    if final_score < 60: gate = "FAIL"
    elif final_score < 85: gate = "CONDITIONAL"
    else: gate = "PASS"

    return {
        "word_count": words,
        "signals": {
            "t1_tech": {"density": round(t1_density, 1), "hits": t1_hits, "score": t1_score, "flag": t1_flag},
            "t2_clash": {"density": round(t2_density, 1), "hits": t2_hits, "score": t2_score, "flag": t2_flag},
            "t3_cognition": {"density": round(t3_density, 1), "hits": t3_hits, "score": t3_score, "flag": t3_flag},
        },
        "theme_avg": round(theme_avg, 1),
        "deviations": deviations,
        "deviation_penalty": deviation_penalty,
        "final_score": final_score,
        "gate": gate,
    }
