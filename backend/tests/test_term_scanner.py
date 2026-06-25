"""T5.4 术语红线扫描测试 — 9组红线命中 + 豁免规则"""
import pytest
from subculture.services.term_scanner import (
    scan_terms,
    scan_file,
    scan_directory,
    strip_quoted_and_code,
    TERM_REDLINES,
    DEPRECATED_ALIASES,
    build_match_patterns,
)


class TestRedlineGroups:
    """9组术语红线各自至少一个命中词检测"""

    def test_group1_system(self):
        """第1组：系统类 — 系统/系统判定/系统自动标记"""
        content = "这个操作系统运行很稳定"
        violations = scan_terms(content)
        assert any(v["alias"] == "系统" for v in violations), f"未命中'系统': {violations}"

    def test_group1b_system_judge(self):
        """第1组：系统判定变体"""
        content = "系统判定的结果出来了"
        violations = scan_terms(content)
        assert any(v["alias"] == "系统判定" for v in violations)

    def test_group1c_system_auto_mark(self):
        """第1组：系统自动标记"""
        content = "系统自动标记了违规内容"
        violations = scan_terms(content)
        assert any(v["alias"] == "系统自动标记" for v in violations)

    def test_group2_data(self):
        """第2组：数据/数据库/标记库"""
        content = "这些数据很重要"
        violations = scan_terms(content)
        assert any(v["alias"] == "数据" for v in violations)

    def test_group2b_database(self):
        """第2组：数据库"""
        content = "从数据库里查询记录"
        violations = scan_terms(content)
        assert any(v["alias"] == "数据库" for v in violations)

    def test_group2c_tag_library(self):
        """第2组：标记库"""
        content = "标记库里存储了所有记录"
        violations = scan_terms(content)
        assert any(v["alias"] == "标记库" for v in violations)

    def test_group3_code(self):
        """第3组：代码"""
        content = "这段代码运行良好"
        violations = scan_terms(content)
        assert any(v["alias"] == "代码" for v in violations)

    def test_group4_bluescreen(self):
        """第4组：蓝屏/扫描/筛查/巡检"""
        content = "电脑蓝屏了"
        violations = scan_terms(content)
        assert any(v["alias"] == "蓝屏" for v in violations)

    def test_group4b_scan(self):
        """第4组：扫描"""
        content = "对文件进行扫描"
        violations = scan_terms(content)
        assert any(v["alias"] == "扫描" for v in violations)

    def test_group4c_frame_scan(self):
        """第4组：逐帧筛查"""
        content = "进行逐帧筛查"
        violations = scan_terms(content)
        assert any(v["alias"] == "逐帧筛查" for v in violations)

    def test_group4d_auto_inspect(self):
        """第4组：自动巡检"""
        content = "启动自动巡检"
        violations = scan_terms(content)
        assert any(v["alias"] == "自动巡检" for v in violations)

    def test_group4e_keyword_scan(self):
        """第4组：关键词扫描"""
        content = "触发关键词扫描"
        violations = scan_terms(content)
        assert any(v["alias"] == "关键词扫描" for v in violations)

    def test_group5_compute(self):
        """第5组：算力/带宽"""
        content = "算力不足"
        violations = scan_terms(content)
        assert any(v["alias"] == "算力" for v in violations)

    def test_group5b_bandwidth(self):
        """第5组：带宽"""
        content = "高带宽传输"
        violations = scan_terms(content)
        assert any(v["alias"] == "带宽" for v in violations)

    def test_group6_monitor(self):
        """第6组：监控"""
        content = "被监控了"
        violations = scan_terms(content)
        assert any(v["alias"] == "监控" for v in violations)

    def test_group6b_get_monitor(self):
        """第6组：调取监控"""
        content = "调取了监控记录"
        violations = scan_terms(content)
        assert any(v["alias"] == "调取监控" for v in violations)

    def test_group6c_check_monitor(self):
        """第6组：调监控"""
        content = "调了监控看看"
        violations = scan_terms(content)
        assert any(v["alias"] == "调监控" for v in violations)

    def test_group7_algorithm(self):
        """第7组：算法/流程/SOP/算法判定"""
        content = "算法优化了"
        violations = scan_terms(content)
        assert any(v["alias"] == "算法" for v in violations)

    def test_group7b_process(self):
        """第7组：流程"""
        content = "流程化处理"
        violations = scan_terms(content)
        assert any(v["alias"] == "流程" for v in violations)

    def test_group7c_sop(self):
        """第7组：SOP"""
        content = "SOP了"
        violations = scan_terms(content)
        assert any(v["alias"] == "SOP" for v in violations)

    def test_group7d_algo_judge(self):
        """第7组：算法判定"""
        content = "算法判定的结果"
        violations = scan_terms(content)
        assert any(v["alias"] == "算法判定" for v in violations)

    def test_group8_antivirus(self):
        """第8组：杀毒软件/完美主义者/职业化/清除/污染面"""
        content = "杀毒软件一样扫描"
        violations = scan_terms(content)
        assert any(v["alias"] == "杀毒软件" for v in violations)

    def test_group8b_perfectionist(self):
        """第8组：高效杀毒软件 / 极致的职业化"""
        content = "高效杀毒软件是偏执的完美主义者"
        violations = scan_terms(content)
        assert any(v["alias"] == "高效杀毒软件" for v in violations)

    def test_group8c_extreme_professionalism(self):
        """第8组：极致的职业化"""
        content = "极致的职业化是猎人的标签"
        violations = scan_terms(content)
        assert any(v["alias"] == "极致的职业化" for v in violations)

    def test_group8d_pollution_assess(self):
        """第8组：污染面评估"""
        content = "污染面评估了"
        violations = scan_terms(content)
        assert any(v["alias"] == "污染面评估" for v in violations)

    def test_group8e_depersonalized_clear(self):
        """第8组：非人格化清除"""
        content = "非人格化清除是猎人的兴趣"
        violations = scan_terms(content)
        assert any(v["alias"] == "非人格化清除" for v in violations)

    def test_group9_fear_driven(self):
        """第9组：恐惧驱动"""
        content = "恐惧驱动着一切"
        violations = scan_terms(content)
        assert any(v["alias"] == "恐惧驱动" for v in violations)


class TestExemptionRules:
    """豁免规则：引号内 / 代码块内不检测"""

    def test_quoted_exempt_double_angle(self):
        """「」引号内豁免"""
        content = "他说「系统修正」是必要的"
        violations = scan_terms(content)
        assert not any(v["alias"] == "系统" for v in violations), f"引号内不应命中: {violations}"

    def test_quoted_exempt_double_cjk(self):
        """『』引号内豁免"""
        content = "书中记载『数据库崩溃』的历史"
        violations = scan_terms(content)
        assert not any(v["alias"] == "数据库" for v in violations), f"引号内不应命中: {violations}"

    def test_quoted_exempt_curly(self):
        """""引号内豁免"""
        content = '称之为“算法先锋”也不为过'
        violations = scan_terms(content)
        assert not any(v["alias"] == "算法" for v in violations), f"引号内不应命中: {violations}"

    def test_quoted_exempt_ascii_double(self):
        """ASCII 双引号内豁免"""
        content = 'He called it "监控系统" in the report'
        violations = scan_terms(content)
        assert not any(v["alias"] == "监控" for v in violations), f"引号内不应命中: {violations}"

    def test_quoted_exempt_ascii_single(self):
        """ASCII 单引号内豁免"""
        content = "He used '扫描' as a keyword"
        violations = scan_terms(content)
        assert not any(v["alias"] == "扫描" for v in violations), f"引号内不应命中: {violations}"

    def test_backtick_inline_code_exempt(self):
        """内联代码 ` 豁免"""
        content = "调用 `scan_terms(系统)` 函数"
        violations = scan_terms(content)
        assert not any(v["alias"] == "系统" for v in violations), f"内联代码不应命中: {violations}"

    def test_triple_backtick_code_block_exempt(self):
        """代码块豁免"""
        content = '''以下是代码：
```
def check_system():
    pass
```
'''
        violations = scan_terms(content, strip_quotes=True)
        assert not any(v["alias"] == "系统" for v in violations), f"代码块不应命中: {violations}"

    def test_detect_outside_quotes(self):
        """引号外仍检测"""
        content = "他说「正常」但系统出了问题"
        violations = scan_terms(content)
        assert any(v["alias"] == "系统" for v in violations), "引号外应命中"

    def test_no_strip_quotes_mode(self):
        """strip_quotes=False 时引号内也检测"""
        content = "他说「系统错误」不是问题"
        violations = scan_terms(content, strip_quotes=False)
        assert any(v["alias"] == "系统" for v in violations), "strip_quotes=False 时引号内也应检测"


class TestCanonicalMapping:
    """canonical 术语与 DEPRECATED_ALIASES 映射一致性"""

    def test_aliases_cover_all_redlines(self):
        """DEPRECATED_ALIASES 覆盖所有 TERM_REDLINES 的 key"""
        keys_from_redlines = {r["key"] for r in TERM_REDLINES}
        keys_from_aliases = set(DEPRECATED_ALIASES.keys())
        assert keys_from_redlines == keys_from_aliases, (
            f"TERM_REDLINES 有 {keys_from_redlines - keys_from_aliases}, "
            f"DEPRECATED_ALIASES 有 {keys_from_aliases - keys_from_redlines}"
        )

    def test_aliases_non_empty_canonical(self):
        """每个 alias 都有非空 canonical"""
        for key, canonical in DEPRECATED_ALIASES.items():
            assert canonical, f"'{key}' 的 canonical 为空"


class TestBuildPatterns:
    """build_match_patterns 模式生成"""

    def test_all_redlines_have_pattern(self):
        """每个 redline 规则都生成一个模式"""
        patterns = build_match_patterns(TERM_REDLINES)
        assert len(patterns) == len(TERM_REDLINES)

    def test_each_pattern_matches_its_key(self):
        """每个模式能匹配自己的 key"""
        patterns = build_match_patterns(TERM_REDLINES)
        for (pattern, rule) in patterns:
            assert pattern.search(rule["key"]), f"模式无法匹配自身 key: {rule['key']}"

    def test_each_pattern_matches_variant(self):
        """每个模式能匹配自己的 variant"""
        patterns = build_match_patterns(TERM_REDLINES)
        for (pattern, rule) in patterns:
            for variant in rule.get("variants", []):
                assert pattern.search(variant), (
                    f"模式无法匹配 variant '{variant}' (key={rule['key']})"
                )


class TestScanFile:
    """scan_file 文件扫描"""

    def test_scan_file_temp(self, tmp_path):
        """扫描临时文件"""
        f = tmp_path / "test.md"
        f.write_text("# 测试\n\n数据库查询结果正常，使用算法扫描。\n", encoding="utf-8")
        violations = scan_file(str(f))
        assert any(v["alias"] in ("数据库", "算法", "算法扫描") for v in violations)

    def test_scan_file_no_hits(self, tmp_path):
        """无命中文件"""
        f = tmp_path / "clean.md"
        f.write_text("# 天道运转\n\n神识观测结果显示灵场正常。\n", encoding="utf-8")
        violations = scan_file(str(f))
        assert len(violations) == 0

    def test_scan_file_not_found(self):
        """文件不存在时返回空"""
        violations = scan_file("/nonexistent/path.md")
        assert violations == []


class TestScanDirectory:
    """scan_directory 目录扫描"""

    def test_scan_directory_basic(self, tmp_path):
        """扫描目录中多个 md 文件"""
        (tmp_path / "a.md").write_text("系统判定有问题\n", encoding="utf-8")
        (tmp_path / "b.md").write_text("数据异常\n", encoding="utf-8")
        (tmp_path / "not_md.txt").write_text("代码错误\n", encoding="utf-8")
        violations = scan_directory(str(tmp_path))
        assert len(violations) >= 2  # a.md and b.md

    def test_scan_directory_empty(self, tmp_path):
        """空目录"""
        violations = scan_directory(str(tmp_path))
        assert violations == []

    def test_scan_directory_not_found(self):
        """目录不存在"""
        violations = scan_directory("/nonexistent_dir")
        assert violations == []


class TestStripQuotedAndCode:
    """strip_quoted_and_code 文本清理"""

    def test_strip_curly_quotes(self):
        text = '他说"算法优先"是对的'
        cleaned = strip_quoted_and_code(text)
        assert "算法" not in cleaned

    def test_strip_cjk_quotes(self):
        text = "他写「数据库崩溃」的笔记"
        cleaned = strip_quoted_and_code(text)
        assert "数据库" not in cleaned

    def test_strip_inline_backtick(self):
        text = "调用 `scan(数据)` 函数"
        cleaned = strip_quoted_and_code(text)
        assert "数据" not in cleaned

    def test_strip_triple_backtick(self):
        text = "代码如下：\n```\n系统调用\n```\n结束。"
        cleaned = strip_quoted_and_code(text)
        assert "系统" not in cleaned

    def test_preserve_outside_text(self):
        text = '"安全" 但是 数据库 有问题'
        cleaned = strip_quoted_and_code(text)
        assert "数据库" in cleaned, "引号外的文本应保留"


class TestContextExtraction:
    """scan_terms 返回的 context 字段"""

    def test_context_length(self):
        content = "前面的文本不计，数据库查询出了异常，后面的文本很长"
        violations = scan_terms(content, context_chars=5)
        assert len(violations) > 0
        if violations:
            ctx = violations[0]["context"]
            assert len(ctx) <= 120, f"context 不应超过 120 字符: {len(ctx)}"

    def test_line_number(self):
        content = "第一行\n第二行数据库查询\n第三行"
        violations = scan_terms(content)
        assert any(v["line"] == 2 for v in violations)

    def test_match_word_field(self):
        content = "数据库查询"
        violations = scan_terms(content)
        assert any(v["match_word"] == "数据库" for v in violations)

