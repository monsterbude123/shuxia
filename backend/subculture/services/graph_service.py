"""
Dependency graph data service with cycle detection and edge-type classification.
"""

import json
import logging
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Set, Dict, List

import aiosqlite

from database import get_db, DATA_DIR
from exceptions import EntityNotFoundError
from subculture.models.subculture import DependencyGraph
from subculture.services.ref_parser import detect_circular_refs

logger = logging.getLogger("shuxia.graph")

PACKAGES_DIR = DATA_DIR / "packages"


def _classify_edges(
    edges: List[Dict],
    self_ref_files: Set[str],
    cycle_node_sets: List[Set[str]],
) -> List[Dict]:
    """Classify edges by type: normal, broken, self-ref, or cycle.

    Returns edges with added 'edge_type' field:
    - 'broken': target file does not exist
    - 'self_ref': source == target
    - 'cycle': edge participates in a detected cycle
    - 'normal': all other edges
    """
    # Build a set of edges that are part of cycles
    cycle_edges: Set[tuple] = set()
    for cycle_nodes in cycle_node_sets:
        # For each cycle, add the consecutive edges
        nodes_list = list(cycle_nodes)
        for i in range(len(nodes_list) - 1):
            cycle_edges.add((nodes_list[i], nodes_list[i + 1]))
        # Also close the cycle (last -> first)
        if len(nodes_list) > 1:
            cycle_edges.add((nodes_list[-1], nodes_list[0]))

    for edge in edges:
        source = edge["source"]
        target = edge["target"]

        if edge.get("broken"):
            edge["edge_type"] = "broken"
        elif source == target or target in self_ref_files:
            edge["edge_type"] = "self_ref"
        elif (source, target) in cycle_edges or (target, source) in cycle_edges:
            edge["edge_type"] = "cycle"
        else:
            edge["edge_type"] = "normal"

    return edges


async def build_dependency_graph(
    package_id: str, limit: int = 200
) -> DependencyGraph:
    """Build document dependency graph with cycle detection and edge types.

    Args:
        package_id: Package UUID.
        limit: Max nodes to return (sampled by reference count if exceeded).

    Returns:
        DependencyGraph with nodes, edges (with edge_type), and total_nodes count.
    """
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT slug FROM packages WHERE id = ?", (package_id,)
        )
        pkg_row = await cursor.fetchall()
        if not pkg_row:
            raise EntityNotFoundError("\u5305", package_id)
        slug = pkg_row[0][0]

        cursor = await db.execute(
            "SELECT file, title, category FROM documents WHERE package_id = ?",
            (package_id,),
        )
        docs_rows = await cursor.fetchall()

    all_files = {d["file"] for d in docs_rows}
    docs_dir = PACKAGES_DIR / slug / "docs"

    # Build nodes and edges
    nodes = []
    ref_counter = Counter()
    edges = []
    self_ref_files: Set[str] = set()

    for doc in docs_rows:
        nodes.append({
            "id": doc["file"],
            "title": doc["title"] or doc["file"],
            "category": doc["category"] or "meta",
        })

    # Build link map for cycle detection
    all_links: Dict[str, Set[str]] = defaultdict(set)

    if docs_dir.exists():
        for doc_file in sorted(docs_dir.glob("*.md")):
            source_name = doc_file.name
            try:
                content = doc_file.read_text(encoding="utf-8")
                md_links = re.findall(r"\[([^\]]*)\]\(([^)]*\.md)\)", content)
                for link_text, link_target in md_links:
                    target_file = link_target
                    if target_file in all_files:
                        ref_counter[target_file] += 1
                        all_links[source_name].add(target_file)
                        edges.append({
                            "source": source_name,
                            "target": target_file,
                            "relation_type": "references",
                            "broken": False,
                        })
                        # Self-reference detection
                        if source_name == target_file:
                            self_ref_files.add(source_name)
                    else:
                        edges.append({
                            "source": source_name,
                            "target": target_file,
                            "relation_type": "references",
                            "broken": True,
                        })
            except Exception as e:
                logger.warning(
                    "Dependency graph parse %s failed, skipping: %s",
                    doc_file.name, e,
                )
                continue

    # Cycle detection
    cycles = detect_circular_refs(dict(all_links))
    cycle_node_sets = [set(cycle) for cycle in cycles]
    if cycles:
        logger.info(
            "Detected %d circular reference chain(s): %s",
            len(cycles),
            [" -> ".join(c) for c in cycles],
        )

    # Classify edges
    edges = _classify_edges(edges, self_ref_files, cycle_node_sets)

    # Update node reference counts
    for node in nodes:
        node["ref_count"] = ref_counter.get(node["id"], 0)

    # Sampling: if nodes exceed limit, take top N by ref_count
    total_nodes = len(nodes)
    if total_nodes > limit:
        nodes.sort(key=lambda n: n.get("ref_count", 0), reverse=True)
        sampled_ids = {n["id"] for n in nodes[:limit]}
        nodes = nodes[:limit]
        edges = [
            e for e in edges
            if e["source"] in sampled_ids and e["target"] in sampled_ids
        ]
        logger.info(
            "Graph sampled: %d -> %d nodes, %d edges",
            total_nodes, len(nodes), len(edges),
        )

    return DependencyGraph(
        nodes=nodes,
        edges=edges,
        total_nodes=total_nodes,
    )
