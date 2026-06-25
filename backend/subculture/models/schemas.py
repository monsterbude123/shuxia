"""API 请求/响应 Schema"""
from typing import List, Optional
from pydantic import BaseModel, Field
from .subculture import StoredPackage, SubcultureManifest, ValidationReport, DependencyGraph


class PackageListResponse(BaseModel):
    total: int
    packages: List[StoredPackage]


class PackageDetailResponse(BaseModel):
    package: StoredPackage
    manifest: SubcultureManifest
    docs_list: List[dict] = Field(default_factory=list)


class DocResponse(BaseModel):
    filename: str
    content: str
    metadata: dict = Field(default_factory=dict)


class ImportPreview(BaseModel):
    name: str
    version: str
    description: str
    entries_count: int
    is_duplicate: bool = False
    existing_id: Optional[str] = None


class ImportResult(BaseModel):
    success: bool
    package_id: str = ""
    message: str = ""


class GraphResponse(BaseModel):
    package_id: str
    graph: DependencyGraph


class ValidationResponse(BaseModel):
    report: ValidationReport


class ExportResult(BaseModel):
    success: bool
    zip_size: int = 0
    message: str = ""


class PatchDocRequest(BaseModel):
    """PATCH / POST /api/packages/{pid}/docs 请求体"""
    file: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    category: Optional[str] = None
    load_triggers: Optional[List[str]] = None


class DimensionCreate(BaseModel):
    """POST 创建维度"""
    key: str
    label: str
    category: str = ""
    description: str = ""


class DimensionUpdate(BaseModel):
    """PUT 更新维度（所有字段可选）"""
    key: Optional[str] = None
    label: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
