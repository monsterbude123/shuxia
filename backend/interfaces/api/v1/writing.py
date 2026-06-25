"""写作引擎 API 路由 — 兼容层

将所有子模块路由合并到单一 router，供 main.py 导入。
实际路由实现分布在以下文件中：
- writing_models.py   — 请求/响应 Pydantic 模型
- writing_novel.py    — Novel CRUD + 剧情设计
- writing_chapter.py  — 章节写作 + 管线状态 + 枚举 + 章节搜索
- writing_world.py    — 角色 / 伏笔 / 角色关系 / AI 建议
- writing_structure.py — 故事线 / 大纲 / 节拍表 / 设定 / 卷 / 弧光 / 动线 / 一致性
- writing_audit.py    — 聊天日志 + 审计
- writing_plan.py     — 章节规划 + 上下文配置 + 快照
- writing_task.py     — 任务聊天 / 控制 / 模板 / 内联编辑 / 编排执行
- writing_files.py    — 文件树
"""

from fastapi import APIRouter

from .writing_novel import router as novel_router
from .writing_chapter import router as chapter_router
from .writing_world import router as world_router
from .writing_structure import router as structure_router
from .writing_audit import router as audit_router
from .writing_plan import router as plan_router
from .writing_task import router as task_router
from .writing_files import router as files_router

router = APIRouter(prefix="/api/writing", tags=["写作引擎"])

router.include_router(novel_router)
router.include_router(chapter_router)
router.include_router(world_router)
router.include_router(structure_router)
router.include_router(audit_router)
router.include_router(plan_router)
router.include_router(task_router)
router.include_router(files_router)
