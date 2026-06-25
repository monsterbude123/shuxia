"""测试 Pydantic 数据模型"""
import pytest
import yaml
from subculture.models.subculture import (
    SubcultureManifest, SubcultureMeta, ManifestDocs,
    DocEntry, DocCategory, QueryChain,
    StoredPackage, ValidationReport, DependencyGraph,
)


class TestSubcultureMeta:
    def test_valid_meta(self):
        meta = SubcultureMeta(name="测试包", version="1.0.0", description="描述")
        assert meta.name == "测试包"
        assert meta.version == "1.0.0"

    def test_empty_name_raises(self):
        with pytest.raises(ValueError):
            SubcultureMeta(name="", version="1.0", description="desc")

    def test_default_author(self):
        meta = SubcultureMeta(name="a", version="1", description="d")
        assert meta.author == ""

    def test_default_genres(self):
        meta = SubcultureMeta(name="a", version="1", description="d")
        assert meta.compatible_genres == []


class TestDocEntry:
    def test_valid_entry(self):
        entry = DocEntry(file="docs/test.md", title="测试", category="physics")
        assert entry.file == "docs/test.md"

    def test_empty_file_raises(self):
        with pytest.raises(ValueError):
            DocEntry(file="", title="x")

    def test_defaults(self):
        entry = DocEntry(file="docs/x.md")
        assert entry.load_triggers == []
        assert entry.description == ""


class TestSubcultureManifest:
    def test_parse_from_yaml(self, sample_manifest_yaml):
        data = yaml.safe_load(sample_manifest_yaml)
        manifest = SubcultureManifest.model_validate(data)
        assert manifest.meta.name == "玄黄界基础设定"
        assert manifest.meta.version == "1.0.0"
        assert len(manifest.docs.entries) == 4
        assert len(manifest.docs.categories) == 4
        assert len(manifest.docs.query_chains) == 1

    def test_category_ref_validation(self):
        """测试 category 必须已在 categories 中声明"""
        data = {
            "meta": {"name": "test", "version": "1.0", "description": "d"},
            "docs": {
                "categories": [{"key": "physics", "label": "物理"}],
                "entries": [
                    {"file": "docs/x.md", "category": "invalid_cat"}
                ],
            },
        }
        with pytest.raises(ValueError):
            SubcultureManifest.model_validate(data)

    def test_category_ref_valid(self):
        data = {
            "meta": {"name": "test", "version": "1.0", "description": "d"},
            "docs": {
                "categories": [{"key": "physics", "label": "物理"}],
                "entries": [
                    {"file": "docs/x.md", "category": "physics"}
                ],
            },
        }
        manifest = SubcultureManifest.model_validate(data)
        assert manifest.docs.entries[0].category == "physics"

    def test_empty_entries(self):
        data = {
            "meta": {"name": "test", "version": "1.0", "description": "d"},
            "docs": {},
        }
        manifest = SubcultureManifest.model_validate(data)
        assert manifest.docs.entries == []


class TestStoredPackage:
    def test_default_id(self):
        pkg = StoredPackage(name="test")
        assert len(pkg.id) == 8
        assert pkg.name == "test"

    def test_auto_import_time(self):
        pkg = StoredPackage(name="x")
        assert pkg.import_time is not None


class TestValidationReport:
    def test_defaults(self):
        report = ValidationReport(package_id="abc123")
        assert report.total_score == 0.0
        assert report.dimensions == {}
        assert report.term_violations == []
        assert report.broken_refs == []

    def test_custom_values(self):
        report = ValidationReport(
            package_id="abc",
            total_score=85.5,
            dimensions={"core_rules": {"score": 20}},
            term_violations=[{"file": "x.md", "line": 5}],
            broken_refs=[{"source_file": "a.md", "missing_ref": "b.md"}],
        )
        assert report.total_score == 85.5
        assert len(report.term_violations) == 1


class TestDependencyGraph:
    def test_defaults(self):
        graph = DependencyGraph()
        assert graph.nodes == []
        assert graph.edges == []

    def test_with_data(self):
        nodes = [{"id": "a.md", "title": "A"}]
        edges = [{"source": "a.md", "target": "b.md"}]
        graph = DependencyGraph(nodes=nodes, edges=edges)
        assert len(graph.nodes) == 1
        assert len(graph.edges) == 1
