import aiosqlite, asyncio
async def f():
    async with aiosqlite.connect(r"\data\shuxia.db") as db:
        rows = await db.execute_fetchall("SELECT id, title FROM novels")
        with open("_out.txt", "w", encoding="utf-8") as o:
            for r in rows:
                o.write(f"{r[0]} | {r[1]}\n")
        o.write(f"\nTotal rows: {len(rows)}\n")
asyncio.run(f())
print("Done")
