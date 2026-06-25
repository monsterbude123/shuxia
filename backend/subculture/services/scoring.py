"""
Five-dimension scoring module.

Pure functions: no DB, no file I/O. Input = document metadata dicts, output = scores.
"""

from typing import List, Dict, Set

# Dimension -> associated category keys
DIMENSION_CATEGORIES: Dict[str, Set[str]] = {
    "core_rules": {"physics", "technique", "meta"},
    "geography": {"geography"},
    "society": {"faction", "economy"},
    "culture": {"culture", "style"},
    "daily_life": {"culture"},
}

DIMENSION_WEIGHTS: Dict[str, int] = {
    "core_rules": 25,
    "geography": 20,
    "society": 25,
    "culture": 20,
    "daily_life": 10,
}

DIMENSION_LABELS: Dict[str, str] = {
    "core_rules": "核心法则",
    "geography": "地理生态",
    "society": "社会结构",
    "culture": "历史文化",
    "daily_life": "沉浸感细节",
}


def score_dimensions(doc_categories: List[str]) -> Dict[str, Dict]:
    """Calculate five-dimension scores from a list of document category keys.

    Args:
        doc_categories: List of category keys present in the package (e.g. ["physics", "culture"])

    Returns:
        Dict with dimension keys, each containing: label, score, max, covered_categories,
        missing_categories, doc_count
    """
    present_set = set(doc_categories)
    dimensions = {}
    total_score = 0.0

    for dim, cats in DIMENSION_CATEGORIES.items():
        covered = cats & present_set
        coverage_ratio = len(covered) / len(cats) if cats else 1.0
        score = round(coverage_ratio * DIMENSION_WEIGHTS[dim], 1)
        doc_count = sum(1 for c in doc_categories if c in cats)
        dimensions[dim] = {
            "label": DIMENSION_LABELS.get(dim, dim),
            "score": score,
            "max": DIMENSION_WEIGHTS[dim],
            "covered_categories": sorted(covered),
            "missing_categories": sorted(cats - covered),
            "doc_count": doc_count,
        }
        total_score += score

    return dimensions


def calculate_total_score(dimensions: Dict[str, Dict]) -> float:
    """Sum scores across all dimensions."""
    return round(sum(d["score"] for d in dimensions.values()), 1)
