# -*- coding: utf-8 -*-
"""Import WGYJ package and create novel with enhanced subculture importer."""
import asyncio, sys, os, json

sys.path.insert(0, r"\backend")

async def main():
    # Step 1: Import package from folder
    from subculture.services.import_service import import_from_folder
    folder = r"\data\packages\万古余烬"
    print(f"Importing package from: {folder}")
    try:
        pkg = await import_from_folder(folder, name="万古余烬", version="1.0")
        package_id = pkg["id"]
        print(f"Package imported: {package_id}")
    except Exception as e:
        print(f"Import failed (may already exist): {e}")
        import aiosqlite
        from database import DB_PATH
        async with aiosqlite.connect(str(DB_PATH)) as db:
            db.row_factory = aiosqlite.Row
            r = await db.execute_fetchall("SELECT id FROM packages WHERE slug=?", ("_import_wgyj",))
            if r:
                package_id = r[0]["id"]
                print(f"Using existing package: {package_id}")
            else:
                print("ERROR: Cannot find package")
                return

    # Step 2: Create/update novel with enhanced importer
    from engine.graph.subculture_importer import create_novel_with_subculture
    result = await create_novel_with_subculture(
        title="万古余烬",
        package_id=package_id,
        novel_id="805d313a-405",
    )

    print(f"\n=== Import Result ===")
    print(f"success: {result.get('success')}")
    if not result.get('success'):
        print(f"error: {result.get('error')}")
        return

    print(f"taboo_count: {result.get('taboo_count')}")
    print(f"style_keys: {result.get('style_keys')}")
    print(f"character_count: {result.get('character_count')}")
    print(f"world_info_keys: {result.get('world_info_keys')}")

    # Step 3: Verify what was stored
    import aiosqlite
    from database import DB_PATH
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        r = await db.execute_fetchall(
            "SELECT taboos, style_convention, characters, world_info FROM novels WHERE id=?",
            ("805d313a-405",)
        )
        if r:
            nov = r[0]
            taboos = json.loads(nov["taboos"] or "[]")
            style = json.loads(nov["style_convention"] or "{}")
            chars = json.loads(nov["characters"] or "[]")
            world = json.loads(nov["world_info"] or "{}")
            print(f"\n=== Stored Data ===")
            print(f"taboos items: {len(taboos)}")
            print(f"style_convention keys: {list(style.keys())}")
            print(f"characters: {len(chars)}")
            if chars:
                print(f"  names: {[c.get('name','?') for c in chars[:10]]}")
            print(f"world_info categories: {list(world.keys())}")

asyncio.run(main())
