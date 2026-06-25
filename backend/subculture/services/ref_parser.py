"""
Reference graph parser.

Pure functions for detecting broken references, self-references, and circular references
in Markdown documents.

No DB, no file I/O beyond reading markdown files passed by path.
"""

import re
from typing import List, Dict, Set, Tuple
from pathlib import Path


def extract_markdown_links(content: str) -> List[Tuple[str, str, int]]:
    """Extract all [text](target.md) links from markdown content.

    Args:
        content: Raw markdown text.

    Returns:
        List of (link_text, link_target, line_number) tuples.
    """
    links = []
    lines = content.split("\n")
    for line_idx, line in enumerate(lines, start=1):
        # Match [text](target.md) - only .md targets
        for match in re.finditer(r"\[([^\]]*)\]\(([^)]*\.md)\)", line):
            link_text = match.group(1)
            link_target = match.group(2)
            links.append((link_text, link_target, line_idx))
    return links


def detect_broken_refs(
    source_file: str,
    content: str,
    all_doc_files: Set[str],
) -> List[Dict]:
    """Detect broken references in a single file.

    Args:
        source_file: Name of the source file (e.g. "01_physics.md").
        content: Raw markdown content.
        all_doc_files: Set of all document filenames in the package.

    Returns:
        List of {source_file, missing_ref, line} dicts.
    """
    broken = []
    links = extract_markdown_links(content)
    for link_text, link_target, line in links:
        # Check if target exists in the package
        if not any(link_target in f or f == link_target for f in all_doc_files):
            broken.append({
                "source_file": source_file,
                "missing_ref": link_target,
                "line": line,
            })
    return broken


def detect_self_refs(content: str, source_file: str) -> List[Dict]:
    """Detect self-references where a file links to itself.

    Returns:
        List of {source_file, self_ref, line} dicts.
    """
    self_refs = []
    links = extract_markdown_links(content)
    for link_text, link_target, line in links:
        if link_target == source_file:
            self_refs.append({
                "source_file": source_file,
                "self_ref": link_target,
                "line": line,
            })
    return self_refs


def detect_circular_refs(all_links: Dict[str, Set[str]]) -> List[List[str]]:
    """Detect circular reference chains using DFS.

    Args:
        all_links: Dict mapping source_file -> set of target files.

    Returns:
        List of circular chains, each chain is a list of filenames.
    """
    cycles = []
    visited: Set[str] = set()
    in_stack: Set[str] = set()
    path: List[str] = []

    def dfs(node: str):
        if node in in_stack:
            # Found a cycle
            cycle_start = path.index(node)
            cycles.append(path[cycle_start:] + [node])
            return
        if node in visited or node not in all_links:
            return

        visited.add(node)
        in_stack.add(node)
        path.append(node)

        for neighbor in all_links.get(node, set()):
            dfs(neighbor)

        path.pop()
        in_stack.discard(node)

    for node in all_links:
        if node not in visited:
            dfs(node)

    return cycles


def scan_directory_refs(
    docs_dir: str,
    all_doc_files: Set[str],
) -> Tuple[List[Dict], List[Dict], List[List[str]]]:
    """Scan all markdown files in a directory for reference issues.

    Args:
        docs_dir: Path to docs/ directory.
        all_doc_files: Set of all document filenames.

    Returns:
        (broken_refs, self_refs, circular_chains)
    """
    dir_path = Path(docs_dir)
    if not dir_path.exists():
        return [], [], []

    broken_refs = []
    self_refs = []
    all_links: Dict[str, Set[str]] = {}

    for doc_file in sorted(dir_path.glob("*.md")):
        source_name = doc_file.name
        try:
            raw = doc_file.read_text(encoding="utf-8")
        except Exception:
            continue

        links = extract_markdown_links(raw)
        targets = {t for _, t, _ in links}
        if targets:
            all_links[source_name] = targets

        broken = detect_broken_refs(source_name, raw, all_doc_files)
        broken_refs.extend(broken)

        sf = detect_self_refs(raw, source_name)
        self_refs.extend(sf)

    circular = detect_circular_refs(all_links)

    return broken_refs, self_refs, circular
