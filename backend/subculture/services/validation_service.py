"""
Completeness validation service.

Orchestrates: scoring.py + term_scanner.py + ref_parser.py
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict

import aiosqlite

from database import get_db, DATA_DIR
from exceptions import EntityNotFoundError
from subculture.models.subculture import ValidationReport
from subculture.services.embedding_service import is_modern_tech_context, check_available
from subculture.services.scoring import score_dimensions, calculate_total_score
from subculture.services.term_scanner import (
    strip_quoted_and_code,
    scan_terms,
)
from subculture.services.ref_parser import scan_directory_refs

logger = logging.getLogger("shuxia.validation")

PACKAGES_DIR = DATA_DIR / "packages"


async def validate_package(package_id: str) -> ValidationReport:
    """Run completeness validation on a package."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM packages WHERE id = ?", (package_id,))
        pkg_row = await cursor.fetchall()
        if not pkg_row:
            raise EntityNotFoundError("包", package_id)
        pkg = pkg_row[0]

        cursor = await db.execute(
            "SELECT file, title, category, description, load_triggers FROM documents WHERE package_id = ?",
            (package_id,),
        )
        docs_rows = await cursor.fetchall()

    slug = pkg["slug"]
    docs_dir = PACKAGES_DIR / slug / "docs"

    # ---- Five-dimension scoring (pure function) ----
    doc_categories = [d["category"] for d in docs_rows if d["category"]]
    dimensions = score_dimensions(doc_categories)
    total_score = calculate_total_score(dimensions)

    # ---- Term redline scanning (term_scanner module) ----
    term_violations = []
    embedding_available = await check_available()
    if docs_dir.exists():
        for doc_file in sorted(docs_dir.glob("*.md")):
            try:
                raw_content = doc_file.read_text(encoding="utf-8")
                hits = scan_terms(raw_content, context_chars=30)
                for hit in hits:
                    line_num = hit["line"]
                    lines = raw_content.split("\n")
                    line_content = lines[line_num - 1] if line_num - 1 < len(lines) else ""
                    # Stage 2: embedding semantic confirmation (only when API available)
                    if embedding_available:
                        try:
                            is_tech = await is_modern_tech_context(line_content)
                            if is_tech is False:
                                continue  # worldview context, suppress false positive
                        except Exception as e:
                            logger.warning(
                                "Term semantic confirmation failed (retained as violation): %s", e
                            )
                    term_violations.append({
                        "file": doc_file.name,
                        "line": hit["line"],
                        "alias": hit["alias"],
                        "canonical": hit["canonical"],
                        "context": hit["context"],
                        "match_word": hit.get("match_word", hit["alias"]),
                    })
            except Exception as e:
                logger.warning("Term scan read %s failed, skipping: %s", doc_file.name, e)
                continue

    # ---- Reference graph detection (ref_parser module) ----
    all_files = {d["file"] for d in docs_rows}
    if docs_dir.exists():
        broken_refs, self_refs, circular = scan_directory_refs(
            str(docs_dir), all_files
        )
    else:
        broken_refs, self_refs, circular = [], [], []

    # Build and persist report
    report = ValidationReport(
        package_id=package_id,
        total_score=total_score,
        dimensions=dimensions,
        term_violations=term_violations[:50],
        broken_refs=broken_refs[:50],
    )

    async with get_db() as db:
        await db.execute(
            "INSERT INTO validations (package_id, report_json, validated_at) VALUES (?, ?, ?)",
            (package_id, report.model_dump_json(), datetime.now().isoformat()),
        )
        await db.commit()

    return report


async def get_last_validation(package_id: str):
    """Retrieve the most recent validation report."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT report_json, validated_at FROM validations WHERE package_id = ? ORDER BY validated_at DESC LIMIT 1",
            (package_id,),
        )
        row = await cursor.fetchall()
        if row:
            return json.loads(row[0]["report_json"]), row[0]["validated_at"]
    return None, None
