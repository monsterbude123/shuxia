"""Terminology redline scanner.

9 groups of deprecated aliases with variant matching, quote/code-block whitelist, and context extraction.
"""

import re
import logging
from typing import List, Dict, Tuple

logger = logging.getLogger("shuxia.term_scanner")

BACKTICK3 = chr(96) * 3
LQ_DOUBLE = "“"
RQ_DOUBLE = "”"
LB_CJK = "「"
RB_CJK = "」"
LB_DOUBLE_CJK = "『"
RB_DOUBLE_CJK = "』"

TERM_REDLINES: List[Dict] = [
    {"key": "系统", "canonical": "天道/神识体系", "variants": ["系统们", "系统的", "系统了", "系统化", "操作系统", "文件系统"]},
    {"key": "数据", "canonical": "神识观测/灵场记录", "variants": ["数据们", "数据的", "数据了", "数据库", "数据集"]},
    {"key": "代码", "canonical": "法则纹路", "variants": ["代码们", "代码的", "代码了"]},
    {"key": "蓝屏", "canonical": "识海震荡", "variants": ["蓝屏了", "蓝屏的"]},
    {"key": "算力", "canonical": "神识/念力", "variants": ["算力们", "算力的", "算力了"]},
    {"key": "带宽", "canonical": "周天运行效率", "variants": ["带宽的", "带宽了", "高带宽", "低带宽"]},
    {"key": "监控", "canonical": "神识追踪/灵场追踪", "variants": ["监控了", "监控的", "监控们", "被监控"]},
    {"key": "扫描", "canonical": "神识扫描", "variants": ["扫描了", "扫描的", "扫描中", "逐帧扫描", "逐帧"]},
    {"key": "数据库", "canonical": "名册/档案", "variants": ["数据库的", "数据库里", "数据库们"]},
    {"key": "算法", "canonical": "宗门推演/执事判断", "variants": ["算法们", "算法的", "算法了", "算法化"]},
    {"key": "流程", "canonical": "宗门规矩", "variants": ["流程化", "流程的", "流程了", "流程们"]},
    {"key": "SOP", "canonical": "宗门规矩", "variants": ["SOP的", "SOP了"]},
    {"key": "系统判定", "canonical": "执事判断", "variants": ["系统判定了", "系统判定的"]},
    {"key": "算法判定", "canonical": "执事判断", "variants": ["算法判定了", "算法判定的"]},
    {"key": "杀毒软件", "canonical": "偏执的完美主义者/猎人", "variants": ["杀毒软件般", "杀毒软件一样"]},
    {"key": "高效杀毒软件", "canonical": "偏执的完美主义者", "variants": []},
    {"key": "极致的职业化", "canonical": "偏执的完美主义者/猎人", "variants": []},
    {"key": "污染面评估", "canonical": "狩猎逻辑", "variants": ["污染面评估的", "污染面评估了"]},
    {"key": "非人格化清除", "canonical": "猎人的兴趣", "variants": []},
    {"key": "标记库", "canonical": "名册/档案", "variants": ["标记库里", "标记库的"]},
    {"key": "调取监控", "canonical": "神识追踪/灵场追踪", "variants": ["调取了监控", "调取过监控"]},
    {"key": "调监控", "canonical": "神识追踪", "variants": ["调了监控", "调过监控"]},
    {"key": "逐帧筛查", "canonical": "神识追踪", "variants": []},
    {"key": "一帧一帧", "canonical": "神识追踪", "variants": []},
    {"key": "恐惧驱动", "canonical": "愤怒羞耻+恐惧", "variants": ["恐惧驱动的", "恐惧驱动着"]},
    {"key": "例行扫描", "canonical": "执事审查", "variants": []},
    {"key": "自动巡检", "canonical": "执事审查", "variants": []},
    {"key": "算法扫描", "canonical": "执事审查", "variants": []},
    {"key": "关键词扫描", "canonical": "个人审阅+直觉", "variants": []},
    {"key": "系统自动标记", "canonical": "执事判断", "variants": []},
]

DEPRECATED_ALIASES = {r["key"]: r["canonical"] for r in TERM_REDLINES}

VARIANT_SUFFIXES = ["们", "的", "了", "化", "中", "上", "下", "里", "外", "般", "一样", "一个"]


def strip_quoted_and_code(text: str) -> str:
    text = re.sub(BACKTICK3 + r"[\s\S]*?" + BACKTICK3, "", text)
    text = re.sub(r"`[^`]+`", "", text)
    text = re.sub(LQ_DOUBLE + "[^" + RQ_DOUBLE + "]*" + RQ_DOUBLE, "", text)
    text = re.sub(LB_CJK + "[^" + RB_CJK + "]*" + RB_CJK, "", text)
    text = re.sub(LB_DOUBLE_CJK + "[^" + RB_DOUBLE_CJK + "]*" + RB_DOUBLE_CJK, "", text)
    text = re.sub(r'"[^"]*"', "", text)
    text = re.sub(r"'[^']*'", "", text)
    return text


def build_match_patterns(redlines: List[Dict]) -> List[Tuple[re.Pattern, Dict]]:
    patterns = []
    for rule in redlines:
        key = rule["key"]
        tokens = [re.escape(key)]
        for suffix in VARIANT_SUFFIXES:
            tokens.append(re.escape(key + suffix))
        for variant in rule.get("variants", []):
            tokens.append(re.escape(variant))
        tokens.sort(key=len, reverse=True)
        pattern = re.compile("|".join(tokens))
        patterns.append((pattern, rule))
    return patterns


def scan_terms(content: str, *, context_chars: int = 30, strip_quotes: bool = True) -> List[Dict]:
    if strip_quotes:
        scan_content = strip_quoted_and_code(content)
    else:
        scan_content = content
    violations = []
    patterns = build_match_patterns(TERM_REDLINES)
    lines = scan_content.split("\n")
    for line_idx, line in enumerate(lines, start=1):
        for pattern, rule in patterns:
            for match in pattern.finditer(line):
                matched_word = match.group()
                start = max(0, match.start() - context_chars)
                end = min(len(line), match.end() + context_chars)
                context = line[start:end].strip()
                violations.append({
                    "alias": rule["key"],
                    "canonical": rule["canonical"],
                    "line": line_idx,
                    "context": context[:120],
                    "match_word": matched_word,
                })
    return violations


def scan_file(file_path: str, *, context_chars: int = 30) -> List[Dict]:
    from pathlib import Path
    path = Path(file_path)
    try:
        raw = path.read_text(encoding="utf-8")
    except Exception as e:
        logger.warning("term_scanner read fail %s: %s", file_path, e)
        return []
    violations = scan_terms(raw, context_chars=context_chars)
    for v in violations:
        v["file"] = path.name
    return violations


def scan_directory(docs_dir: str, *, context_chars: int = 30) -> List[Dict]:
    from pathlib import Path
    dir_path = Path(docs_dir)
    if not dir_path.exists():
        return []
    all_violations = []
    for md_file in sorted(dir_path.glob("*.md")):
        violations = scan_file(str(md_file), context_chars=context_chars)
        all_violations.extend(violations)
    return all_violations
