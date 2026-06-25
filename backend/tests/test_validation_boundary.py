"""T5.5 五维验证边界测试 — 空输入、极端分布、非整数值"""
import pytest
from subculture.services.scoring import (
    score_dimensions,
    calculate_total_score,
    DIMENSION_CATEGORIES,
    DIMENSION_WEIGHTS,
    DIMENSION_LABELS,
)


class TestEmptyInput:
    """空输入边界"""

    def test_empty_list_zero_scores(self):
        """空文档列表 → 所有维度得分均为 0"""
        result = score_dimensions([])
        for dim in DIMENSION_CATEGORIES:
            assert dim in result, f"缺少维度: {dim}"
            assert result[dim]["score"] == 0.0, f"{dim} 得分应为 0: {result[dim]}"
            assert result[dim]["doc_count"] == 0

    def test_empty_list_total_zero(self):
        """空列表 → 总分 0"""
        result = score_dimensions([])
        total = calculate_total_score(result)
        assert total == 0.0

    def test_empty_list_all_missing(self):
        """空列表 → 所有类别均标记为 missing"""
        result = score_dimensions([])
        for dim, cats in DIMENSION_CATEGORIES.items():
            if cats:
                assert len(result[dim]["missing_categories"]) == len(cats)
                assert result[dim]["covered_categories"] == []


class TestExtremeDistribution:
    """极端分布"""

    def test_single_dimension_full_score(self):
        """仅 core_rules 类别 → 该维度满分，其余 0"""
        result = score_dimensions(["physics", "technique", "meta"])
        assert result["core_rules"]["score"] == 25.0
        assert result["geography"]["score"] == 0.0
        assert result["society"]["score"] == 0.0
        assert result["culture"]["score"] == 0.0
        assert result["daily_life"]["score"] == 0.0

    def test_single_dimension_partial(self):
        """仅部分 core_rules 类别"""
        result = score_dimensions(["physics"])
        # core_rules has 3 cats, only 1 covered → 1/3 * 25 = 8.3
        assert result["core_rules"]["score"] == pytest.approx(8.3, abs=0.1)
        assert result["geography"]["score"] == 0.0

    def test_mixed_coverage(self):
        """混合覆盖"""
        result = score_dimensions(["physics", "geography", "faction"])
        # core_rules: 1/3 * 25 = 8.3
        # geography: 1/1 * 20 = 20.0
        # society: 1/2 * 25 = 12.5
        # culture: 0/2 * 20 = 0.0
        # daily_life: 0/1 * 10 = 0.0
        assert result["core_rules"]["score"] == pytest.approx(8.3, abs=0.1)
        assert result["geography"]["score"] == 20.0
        assert result["society"]["score"] == 12.5
        assert result["culture"]["score"] == 0.0
        assert result["daily_life"]["score"] == 0.0

    def test_all_dimensions_full(self):
        """全类别覆盖 → 总分 100"""
        all_cats = []
        for cats in DIMENSION_CATEGORIES.values():
            all_cats.extend(cats)
        result = score_dimensions(all_cats)
        total = calculate_total_score(result)
        assert total == 100.0

    def test_culture_and_daily_life_share_category(self):
        """culture 类别同时贡献 culture 和 daily_life 维度"""
        result = score_dimensions(["culture"])
        # culture dim: 1/2 * 20 = 10.0
        # daily_life dim: 1/1 * 10 = 10.0
        assert result["culture"]["score"] == 10.0
        assert result["daily_life"]["score"] == 10.0

    def test_style_only_culture_dim(self):
        """style 类别仅计入 culture 维度"""
        result = score_dimensions(["style"])
        assert result["culture"]["score"] == 10.0  # 1/2 * 20
        assert result["daily_life"]["score"] == 0.0  # style not in daily_life cats

    def test_unknown_category_ignored(self):
        """未知类别不影响任何维度"""
        result = score_dimensions(["unknown_cat", "physics"])
        assert result["core_rules"]["score"] == pytest.approx(8.3, abs=0.1)
        # 其他维度全 0
        for dim in ["geography", "society", "culture", "daily_life"]:
            assert result[dim]["score"] == 0.0


class TestNonIntegerValues:
    """结果类型与精度"""

    def test_scores_are_floats(self):
        """得分应为浮点数"""
        result = score_dimensions(["physics", "geography"])
        for dim in DIMENSION_CATEGORIES:
            assert isinstance(result[dim]["score"], float)

    def test_max_are_integers(self):
        """max 应为整数"""
        result = score_dimensions(["physics"])
        for dim in DIMENSION_CATEGORIES:
            assert isinstance(result[dim]["max"], int)

    def test_doc_count_is_integer(self):
        """doc_count 应为整数"""
        result = score_dimensions(["physics", "culture", "culture"])
        for dim in DIMENSION_CATEGORIES:
            assert isinstance(result[dim]["doc_count"], int)

    def test_total_is_float(self):
        """总分应为浮点数"""
        result = score_dimensions(["physics", "geography"])
        total = calculate_total_score(result)
        assert isinstance(total, float)

    def test_score_one_decimal_precision(self):
        """维度得分精确到 1 位小数"""
        result = score_dimensions(["physics"])
        score = result["core_rules"]["score"]
        assert score == round(score, 1)


class TestDimensionConstants:
    """维度常量完整性"""

    def test_five_dimensions(self):
        """必须有且仅有 5 个维度"""
        assert len(DIMENSION_CATEGORIES) == 5
        assert len(DIMENSION_WEIGHTS) == 5
        assert len(DIMENSION_LABELS) == 5

    def test_category_coverage(self):
        """DIMENSION_CATEGORIES 有明确 category 映射"""
        for dim, cats in DIMENSION_CATEGORIES.items():
            assert dim in DIMENSION_WEIGHTS, f"{dim} 缺少权重"
            assert dim in DIMENSION_LABELS, f"{dim} 缺少标签"
            assert isinstance(cats, (set, frozenset)) or isinstance(cats, set), f"{dim} categories 应为 set"

    def test_weights_sum_to_100(self):
        """权重总和为 100"""
        total = sum(DIMENSION_WEIGHTS.values())
        assert total == 100

    def test_dimension_labels_not_empty(self):
        """每个维度有非空中文标签"""
        for dim, label in DIMENSION_LABELS.items():
            assert label, f"{dim} 标签为空"
            assert any('\u4e00' <= c <= '\u9fff' for c in label), f"{dim} 标签不含中文: {label}"


class TestResultStructure:
    """返回结构完整性"""

    def test_dimension_keys_present(self):
        """返回字典包含所有必需维度 key"""
        result = score_dimensions(["physics"])
        for dim in DIMENSION_CATEGORIES:
            assert dim in result

    def test_all_fields_present(self):
        """每个维度包含所有必需字段"""
        result = score_dimensions(["geography"])
        required = {"label", "score", "max", "covered_categories", "missing_categories", "doc_count"}
        for dim_info in result.values():
            assert set(dim_info.keys()) == required, (
                f"字段不匹配: {set(dim_info.keys())} != {required}"
            )
