"""SQLite 数据库初始化和管理"""
import aiosqlite
from pathlib import Path
from contextlib import asynccontextmanager
import os

DATA_DIR = Path(os.environ.get("SHUXIA_DATA_DIR", Path(__file__).parent.parent / "data"))
DB_PATH = DATA_DIR / "shuxia.db"
PACKAGES_DIR = DATA_DIR / "packages"

# Schema 文件目录：按模块组织，init_db 时按文件名排序加载
SCHEMA_DIR = Path(__file__).parent / "infrastructure" / "persistence" / "schema"


async def init_db():
    """初始化数据库，按模块加载 schema 文件"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute("PRAGMA journal_mode = WAL")
        await db.execute("PRAGMA foreign_keys = ON")
        for sql_file in sorted(SCHEMA_DIR.glob("*.sql")):
            schema_sql = sql_file.read_text(encoding="utf-8")
            await db.executescript(schema_sql)
        await db.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('data_dir', ?)",
            (str(DATA_DIR),),
        )
        # ── 迁移：chat_logs 旧 schema → 新 schema（v0.5+）──
        await _migrate_chat_logs(db)
        await _migrate_chapters_plan_data(db)
        await _migrate_subculture_library_source_doc(db)
        await db.commit()


async def _migrate_chat_logs(db):
    """迁移 chat_logs 表旧 schema → 新 schema（agent/type/detail/timestamp → session_id/role/node_name/created_at）"""
    import logging
    logger = logging.getLogger("shuxia.db")
    try:
        cursor = await db.execute("PRAGMA table_info(chat_logs)")
        cols = {row[1] for row in await cursor.fetchall()}
        if "session_id" not in cols:
            logger.info("迁移 chat_logs: 添加 session_id/role/node_name 列，移除旧列...")
            # SQLite 不支持 DROP COLUMN（3.35 前），用重建表方式
            await db.executescript("""
                ALTER TABLE chat_logs RENAME TO chat_logs_old;
                CREATE TABLE chat_logs (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    session_id TEXT NOT NULL DEFAULT '',
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    node_name TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                );
                INSERT INTO chat_logs (id, novel_id, session_id, role, content, node_name, created_at)
                    SELECT id, novel_id, '', agent, content, '', CAST(timestamp AS TEXT)
                    FROM chat_logs_old;
                DROP TABLE chat_logs_old;
            """)
            logger.info("chat_logs 迁移完成")
    except Exception:
        logger.warning("chat_logs 迁移跳过（表可能不存在）", exc_info=True)


# ponytail: migration adds plan_data column that chapters table schema references
async def _migrate_chapters_plan_data(db):
    try:
        cursor = await db.execute("PRAGMA table_info(chapters)")
        cols = {row[1] for row in await cursor.fetchall()}
        if "plan_data" not in cols:
            await db.execute("ALTER TABLE chapters ADD COLUMN plan_data TEXT NOT NULL DEFAULT '{}'")
    except Exception:
        pass


async def _migrate_subculture_library_source_doc(db):
    """为 subculture_library 添加 source_doc_file 列（D1）。

    历史条目保持 NULL，不回填。spec L1-050 scenario 2 明确 NULL 容忍。
    """
    try:
        cursor = await db.execute("PRAGMA table_info(subculture_library)")
        cols = {row[1] for row in await cursor.fetchall()}
        if "source_doc_file" not in cols:
            await db.execute(
                "ALTER TABLE subculture_library ADD COLUMN source_doc_file TEXT"
            )
    except Exception:
        pass

@asynccontextmanager
async def get_db():
    """获取数据库连接（async context manager）"""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute("PRAGMA journal_mode = WAL")
        await db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = aiosqlite.Row
        yield db
