"""亚文化包数据模型 - manifest.yaml 的 Pydantic 定义。

对齐 PlotPilot domain/subculture/subculture_package.py 规范。
"""
from datetime import datetime
from typing import List
import uuid
from pydantic import BaseModel, Field, field_validator, model_validator


class SubcultureMeta(BaseModel):
    name: str = Field(..., description="亚文化名称")
    version: str = Field(..., description="版本号")
    author: str = Field(default="", description="作者名")
    description: str = Field(..., description="一句话描述")
    compatible_genres: List[str] = Field(default_factory=list, description="兼容的题材")
    created_at: str = Field(default="", description="创建日期")

    @field_validator("name", "version", "description", mode="before")
    @classmethod
    def not_empty_str(cls, v):
        s = str(v or "").strip()
        if not s:
            raise ValueError("必填字段不能为空")
        return s


class DocCategory(BaseModel):
    key: str = Field(..., description="分类 key")
    label: str = Field(..., description="分类中文标签")


class DocEntry(BaseModel):
    file: str = Field(..., description="docs/ 下相对路径")
    title: str = Field(default="", description="文档标题")
    category: str = Field(default="", description="分类 key")
    description: str = Field(default="", description="文档描述")
    load_triggers: List[str] = Field(default_factory=list, description="触发关键词")

    @field_validator("file", mode="before")
    @classmethod
    def not_empty_file(cls, v):
        s = str(v or "").strip()
        if not s:
            raise ValueError("file 字段不能为空")
        return s


class QueryChain(BaseModel):
    question: str = Field(default="", description="查询问题")
    chain: List[str] = Field(default_factory=list, description="追溯链条")


class ManifestDocs(BaseModel):
    categories: List[DocCategory] = Field(default_factory=list)
    entries: List[DocEntry] = Field(default_factory=list)
    query_chains: List[QueryChain] = Field(default_factory=list)


class SubcultureManifest(BaseModel):
    meta: SubcultureMeta
    docs: ManifestDocs = Field(default_factory=ManifestDocs)

    @model_validator(mode="after")
    def validate_category_refs(self):
        valid_keys = {c.key for c in self.docs.categories}
        for entry in self.docs.entries:
            if entry.category and entry.category not in valid_keys:
                raise ValueError(
                    f"'{entry.title or entry.file}' 的 category '{entry.category}' "
                    f"未在 docs.categories 中声明"
                )
        return self


class StoredPackage(BaseModel):
    """本地存储的亚文化包元数据"""

    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    version: str = ""
    slug: str = ""
    author: str = ""
    description: str = ""
    compatible_genres: List[str] = Field(default_factory=list)
    entries_count: int = 0
    storage_path: str = ""
    import_time: str = Field(default_factory=lambda: datetime.now().isoformat())


class ValidationReport(BaseModel):
    """完整性验证报告"""

    package_id: str
    total_score: float = 0.0
    dimensions: dict = Field(default_factory=dict)
    term_violations: List[dict] = Field(default_factory=list)
    broken_refs: List[dict] = Field(default_factory=list)
    validated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class DependencyGraph(BaseModel):
    """文档依赖图"""
    nodes: list[dict] = Field(default_factory=list)
    edges: list[dict] = Field(default_factory=list)
    total_nodes: int = 0
