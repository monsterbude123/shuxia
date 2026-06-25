# -*- coding: utf-8 -*-
"""Reimport subculture package into existing novel.
Usage: python reimport_novel.py <novel_id>
Run from backend/ directory with .venv python.
"""
import asyncio, sys, os

# Ensure backend is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def main():
    novel_id = sys.argv[1] if len(sys.argv) > 1 else "805d313a-405"
    print(f"Reimporting novel: {novel_id}")

    from engine.graph.subculture_importer import create_novel_with_subculture
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT title, subculture_package_id FROM novels WHERE id = ?", (novel_id,)
        )
        if not row:
            print(f"ERROR: Novel {novel_id} not found")
            return
        title = row[0]["title"]
        package_id = row[0]["subculture_package_id"]
        print(f"  Title: {title}")
        print(f"  Package: {package_id}")

    result = await create_novel_with_subculture(
        title=title, package_id=package_id, novel_id=novel_id,
    )
    print(f"Result: success={result.get('success')}")
    print(f"  taboos: {result.get('taboo_count')}")
    print(f"  style_keys: {result.get('style_keys')}")
    print(f"  characters: {result.get('character_count')}")
    print(f"  world_info_keys: {result.get('world_info_keys')}")

if __name__ == "__main__":
    asyncio.run(main())
