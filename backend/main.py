import os, sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 加载 .env 配置（本地开发 / Docker 均生效）
from dotenv import load_dotenv
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

os.environ.setdefault("SHUXIA_DATA_DIR", str(Path(__file__).resolve().parent.parent / "data"))

from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from database import init_db, get_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await seed_agents()
    try:
        from subculture.services.embedding_service import warmup
        await warmup()
    except Exception:
        pass
    yield

app = FastAPI(title="ShuXia API", version="0.5.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173","http://127.0.0.1:5173","http://localhost:5174","http://127.0.0.1:5174","http://localhost:5199","http://127.0.0.1:5199"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

from middleware.error_handler import add_error_handlers
add_error_handlers(app)

# v0.5 routes

# Original routers
from subculture.routers.import_export import router as import_export_router
from subculture.routers.packages import router as packages_router
from subculture.routers.documents import router as documents_router
from subculture.routers.validation import router as validation_router
from subculture.routers.dimensions import router as dimensions_router
from subculture.routers.concepts import router as concepts_router
from interfaces.api.v1.writing import router as writing_router
from interfaces.api.v1.settings import router as settings_router
from interfaces.api.v1.skills import router as skills_router
from interfaces.api.v1.agents import router as agents_router, seed_agents
from interfaces.api.v1.rules import router as rules_router
from interfaces.api.v1.terminal import router as terminal_router
from interfaces.api.v1.subculture import router as subculture_router
from interfaces.api.v1.subculture import subculture_api_router

app.include_router(subculture_router)
app.include_router(subculture_api_router)
app.include_router(import_export_router)
app.include_router(packages_router)
app.include_router(documents_router)
app.include_router(validation_router)
app.include_router(dimensions_router)
app.include_router(concepts_router)
app.include_router(writing_router)
app.include_router(settings_router)
app.include_router(agents_router)
app.include_router(skills_router)
app.include_router(rules_router)
app.include_router(terminal_router)

@app.get("/api/health")
async def health():
    return {"status":"ok","version":"0.5.0"}


@app.get("/api/stats")
async def get_stats():
    import aiosqlite, traceback
    try:
        async with get_db() as db:
            nrow=await db.execute("SELECT COUNT(*) AS n FROM novels"); tn=(await nrow.fetchone())["n"]
            prow=await db.execute("SELECT COUNT(*) AS n FROM packages"); tp=(await prow.fetchone())["n"]
            crow=await db.execute("SELECT COUNT(*) AS n FROM chapters"); tc=(await crow.fetchone())["n"]
            c2row=await db.execute("SELECT COUNT(*) AS n FROM chapters WHERE status='completed'"); cc=(await c2row.fetchone())["n"]
            wrow=await db.execute("SELECT COALESCE(SUM(cd.word_count),0) AS t FROM chapter_drafts cd WHERE cd.version=(SELECT MAX(cd2.version) FROM chapter_drafts cd2 WHERE cd2.chapter_id=cd.chapter_id)"); tw=int((await wrow.fetchone())["t"])
        return {"total_novels":tn,"total_chapters":tc,"total_words":tw,"completed_chapters":cc,"total_packages":tp}
    except Exception as e:
        return {"success":False,"message":f"stats error: {e}","trace":traceback.format_exc().split(chr(10))[-3:]}