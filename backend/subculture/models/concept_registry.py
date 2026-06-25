"""概念注册表数据模型 — Pydantic 定义 + YAML 序列化。

每个亚文化包独立存储一个 concepts.yaml 文件。
"""
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, Field, field_validator


class ConceptProvenance(str, Enum):
    """概念来源血缘"""
    AUTHOR_SEED = "author_seed"
    WORLDBUILDING = "worldbuilding"
    CONSTITUTIONAL = "constitutional"
    EXPERIMENTAL_PREFIX = "experimental_"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str) and value.startswith(cls.EXPERIMENTAL_PREFIX):
            return value
        return None


class ConceptCategory(str, Enum):
    """概念分类"""
    CHARACTER = "character"
    WORLDBUILDING = "worldbuilding"
    PRINCIPLE = "principle"
    TECHNIQUE = "technique"
    EQUIPMENT = "equipment"
    PLOT_ITEM = "plot_item"


class ConceptEntry(BaseModel):
    """单个概念条目 — 7 字段"""
    provenance: str = Field(..., description="概念来源")
    category: ConceptCategory = Field(..., description="分类")
    canonical: str = Field(..., description="一句话规范定义")
    defined_in: str = Field(..., description="定义来源文档相对路径")
    keywords: List[str] = Field(default_factory=list, description="检索关键词")
    deprecated_aliases: List[str] = Field(default_factory=list, description="废弃别名")
    related: List[str] = Field(default_factory=list, description="关联概念列表")

    @field_validator("canonical", "defined_in", mode="before")
    @classmethod
    def not_empty_str(cls, v):
        s = str(v or "").strip()
        if not s:
            raise ValueError("必填字段不能为空")
        return s

    @field_validator("provenance", mode="before")
    @classmethod
    def validate_provenance(cls, v):
        s = str(v or "").strip()
        if not s:
            raise ValueError("provenance 不能为空")
        if s == "author_seed" or s == "worldbuilding" or s == "constitutional" or s.startswith("experimental_"):
            return s
        raise ValueError(f"无效的 provenance: {s}")


class ConceptRegistry(BaseModel):
    """概念注册表 — 包含 concepts 字典"""
    concepts: Dict[str, ConceptEntry] = Field(default_factory=dict, description="概念名 → 条目映射")

    @classmethod
    def from_yaml(cls, path: Path) -> "ConceptRegistry":
        """从 YAML 文件加载"""
        if not path.exists():
            return cls(concepts={})
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        raw_concepts = data.get("concepts", {}) or {}
        concepts = {}
        for name, entry in raw_concepts.items():
            if isinstance(entry, dict):
                concepts[name] = ConceptEntry(**entry)
        return cls(concepts=concepts)

    def to_yaml(self, path: Path) -> None:
        """序列化到 YAML 文件"""
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = {}
        for name, entry in self.concepts.items():
            raw[name] = entry.model_dump(mode='json', exclude_none=True)
        content = yaml.dump({"concepts": raw}, allow_unicode=True, default_flow_style=False, sort_keys=False)
        path.write_text(content, encoding="utf-8")

    def get(self, name: str) -> Optional[ConceptEntry]:
        return self.concepts.get(name)

    def add(self, name: str, entry: ConceptEntry) -> None:
        self.concepts[name] = entry

    def remove(self, name: str) -> bool:
        if name in self.concepts:
            del self.concepts[name]
            return True
        return False

    def search(self, query: str) -> Dict[str, ConceptEntry]:
        """按 keywords + canonical 模糊搜索"""
        q = query.lower()
        results = {}
        for name, entry in self.concepts.items():
            if q in entry.canonical.lower():
                results[name] = entry
                continue
            for kw in entry.keywords:
                if q in kw.lower():
                    results[name] = entry
                    break
        return results
