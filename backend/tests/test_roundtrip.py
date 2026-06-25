"""Roundtrip consistency tests for import/export.

Import -> Export -> Re-import: verify metadata and document content are identical.
"""

import json
import pytest
import pytest_asyncio
import yaml
import zipfile
import io
from pathlib import Path

from subculture.services.import_service import import_from_zip, preview_import_from_zip
from subculture.services.export_service import export_package_zip

pytestmark = pytest.mark.usefixtures("temp_data_dir")


def _make_test_zip(suffix: str = "") -> bytes:
    """Create a test ZIP with manifest.yaml + docs/."""
    import uuid
    version = f"1.0.{uuid.uuid4().hex[:8]}"
    name = "RoundtripTest"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        manifest = {
            "meta": {
                "name": f"RoundtripTest_{version}",
                "version": version,
                "author": "test",
                "description": "A package for roundtrip testing.",
                "compatible_genres": ["test"],
                "created_at": "2025-01-01",
            },
            "docs": {
                "categories": [
                    {"key": "physics", "label": "Physics"},
                    {"key": "culture", "label": "Culture"},
                ],
                "entries": [
                    {
                        "file": "physics_law.md",
                        "title": "Law of Spirit Decay",
                        "category": "physics",
                        "description": "Spirit pressure decays linearly.",
                        "load_triggers": ["spirit", "decay"],
                    },
                    {
                        "file": "history.md",
                        "title": "Ancient History",
                        "category": "culture",
                        "description": "History of cultivation.",
                        "load_triggers": ["history"],
                    },
                ],
                "query_chains": [],
            },
        }
        zf.writestr("manifest.yaml", yaml.dump(manifest, allow_unicode=True, default_flow_style=False))
        zf.writestr("docs/physics_law.md", "# Law of Spirit Decay\n\nSpirit pressure decays 1% per meter.\n")
        zf.writestr("docs/history.md", "# Ancient History\n\nIn the ancient era, spirit was abundant.\n")
    return buffer.getvalue()


@pytest.mark.asyncio
class TestRoundtrip:
    """Import -> Export -> Re-import consistency."""

    async def test_roundtrip_metadata_identical(self):
        """Metadata (name, version, author, description) should be identical after roundtrip."""
        # First import
        pkg1 = await import_from_zip(_make_test_zip())

        # Export
        exported_zip = await export_package_zip(pkg1.id)
        assert exported_zip is not None, "Export should produce ZIP bytes"

        # Re-import
        pkg2 = await import_from_zip(exported_zip, force=True)

        # Compare metadata
        assert pkg2.name == pkg1.name, f"Name mismatch: {pkg2.name} != {pkg1.name}"
        assert pkg2.version == pkg1.version, f"Version mismatch"
        assert pkg2.author == pkg1.author, f"Author mismatch"
        assert pkg2.description == pkg1.description, f"Description mismatch"

    async def test_roundtrip_doc_count_same(self):
        """Document count should be the same after roundtrip."""
        pkg1 = await import_from_zip(_make_test_zip())
        exported_zip = await export_package_zip(pkg1.id)
        pkg2 = await import_from_zip(exported_zip, force=True)
        assert pkg2.entries_count == pkg1.entries_count

    async def test_roundtrip_doc_content_identical(self):
        """Document content should be identical after roundtrip."""
        from database import PACKAGES_DIR
        import aiosqlite

        pkg1 = await import_from_zip(_make_test_zip())

        # Read original doc contents from file system
        original_docs = {}
        docs_dir1 = PACKAGES_DIR / pkg1.slug / "docs"
        if docs_dir1.exists():
            for f in sorted(docs_dir1.glob("*.md")):
                original_docs[f.name] = f.read_text(encoding="utf-8")

        # Export and re-import
        exported_zip = await export_package_zip(pkg1.id)
        pkg2 = await import_from_zip(exported_zip, force=True)

        # Read re-imported doc contents
        reimported_docs = {}
        docs_dir2 = PACKAGES_DIR / pkg2.slug / "docs"
        if docs_dir2.exists():
            for f in sorted(docs_dir2.glob("*.md")):
                reimported_docs[f.name] = f.read_text(encoding="utf-8")

        # Compare
        assert set(original_docs.keys()) == set(reimported_docs.keys()), \
            f"Doc files differ: {set(original_docs.keys())} vs {set(reimported_docs.keys())}"

        for name in original_docs:
            # Normalize all whitespace for comparison (export may modify blank lines)
            import re
            def _norm(s):
                # Collapse 2+ newlines into exactly 2
                return re.sub(r'\n{3,}', '\n\n', s.strip())
            assert _norm(original_docs[name]) == _norm(reimported_docs[name]), \
                f"Content mismatch for {name}"

    async def test_exported_zip_has_required_structure(self):
        """Exported ZIP must contain manifest.yaml, README.md, and docs/."""
        pkg1 = await import_from_zip(_make_test_zip())
        exported_zip = await export_package_zip(pkg1.id)

        with zipfile.ZipFile(io.BytesIO(exported_zip), "r") as zf:
            names = zf.namelist()
            assert "manifest.yaml" in names, "Missing manifest.yaml"
            assert "README.md" in names, "Missing README.md"
            assert any(n.startswith("docs/") for n in names), "Missing docs/ directory"

    async def test_roundtrip_manifest_parseable(self):
        """Re-imported ZIP's manifest.yaml should be valid YAML."""
        pkg1 = await import_from_zip(_make_test_zip())
        exported_zip = await export_package_zip(pkg1.id)

        with zipfile.ZipFile(io.BytesIO(exported_zip), "r") as zf:
            manifest_bytes = zf.read("manifest.yaml")
            manifest = yaml.safe_load(manifest_bytes)
            assert manifest["meta"]["name"].startswith("RoundtripTest_")
            assert len(manifest["docs"]["entries"]) == 2
