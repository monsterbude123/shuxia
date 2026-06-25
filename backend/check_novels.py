import sys
sys.stdout.reconfigure(encoding="utf-8")
import asyncio, json
async def fix():
    from database import get_db
    db = await get_db()
    try:
        cursor = await db.execute("SELECT id, title, style_convention FROM novels ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        for r in rows:
            rid = r[0] or ""
            title = r[1] or ""
            sc = r[2] or "NULL"
            print(f"{rid[:12]} | {title[:30]} | SC={sc[:50]}")
    finally:
        await db.close()
asyncio.run(fix())
