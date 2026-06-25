"""亚文化世界导入器

将亚文化包的文档分类导入到写作引擎的世界层。
取消 PlotPilot 的 AutoBibleGenerator（无亚文化包时自动生成世界），
统一走「先创建亚文化包 → 再导入到 Novel」的流程。

导入策略：
- meta 类文档 → Novel.taboos（宪法规约）
- style 类文档 → Novel.style_convention（文风公约）
- physics/faction/technique 等 → 存 Chunk（写作时通过 ChromaDB 四层门控检索）
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Optional

import aiosqlite

from database import get_db
from subculture.services.document_service import list_docs, get_doc_content


class SubcultureWorldImporter:
    """从亚文化包导入世界观到 Novel。

    解析6类信息：宪法(taboos)、文风(style_convention)、角色(characters)、
    世界信息(world_info)、伏笔(foreshadows)、审查规则(review_rules)
    """


    # 维度映射: category → world_info dimension key
    DIMENSION_MAP = {
        "physics": ["physics"],
        "faction": ["faction"],
        "geography": ["geography"],
        "culture": ["culture"],
        "items": ["technique"],
        "rules": ["meta"],
        "economy": ["economy"],
        "background": ["meta"],
    }
    def __init__(self, novel_id: str, package_id: str, title: str = ""):
        self.novel_id = novel_id
        self.package_id = package_id
        self.title = title

    async def import_to_novel(self) -> dict:
        """执行导入，返回导入摘要"""
        # 1. 读取 Package 信息
        package = await self._get_package_info()
        if not package:
            return {"success": False, "error": f"亚文化包不存在: {self.package_id}"}

        # 2. 读取所有文档
        docs = await list_docs(self.package_id)

        # 3. 从 meta/style/culture 类文档提取宪法规约 → taboos
        meta_docs = [d for d in docs if d.get("category") in ("meta", "style", "culture", "physics")]
        taboos = await self._extract_taboos(meta_docs)

        # 4. 从 style 类文档提取文风公约 → style_convention
        style_docs = [d for d in docs if d["category"] == "style"]
        style_convention = await self._extract_style_convention(style_docs)

        # 5. 从 character 类文档提取角色 → characters
        char_docs = [d for d in docs if d["category"] in ("character", "faction")]
        characters = await self._extract_characters(char_docs)

        # 6. 从 physics/faction/technique/geography/economy 提取世界信息 → world_info
        world_docs = [d for d in docs if d["category"] in ("physics","faction","technique","geography","economy","culture","meta")]
        world_info = await self._extract_world_info(world_docs)

        # 7. 从 meta/plot 类文档提取伏笔 → foreshadows
        plot_docs = [d for d in docs if d.get("category") in ("meta", "plot", "storyline", "style")]
        foreshadows = await self._extract_foreshadows(plot_docs)

        # 8. 从 meta/style 类文档提取审查规则 → review_rules
        review_docs = [d for d in docs if d.get("category") in ("meta", "style")]
        review_rules = await self._extract_review_rules(review_docs)

        # 9. 更新 Novel 记录
        await self._upsert_novel(
            title=self.title or package["name"],
            taboos=taboos,
            style_convention=style_convention,
            characters=characters,
            world_info=world_info,
            review_rules=review_rules,
            foreshadows=foreshadows,
            genre_pack_id=self._infer_genre_pack(package.get("compatible_genres", [])),
        )

        return {
            "success": True,
            "novel_id": self.novel_id,
            "package_name": package["name"],
            "package_version": package["version"],
            "taboo_count": len(taboos) if isinstance(taboos, list) else 0,
            "style_keys": list(style_convention.keys()) if isinstance(style_convention, dict) else [],
            "character_count": len(characters) if isinstance(characters, list) else 0,
            "world_info_keys": list(world_info.keys()) if isinstance(world_info, dict) else [],
            "foreshadow_count": len(foreshadows) if isinstance(foreshadows, list) else 0,
            "review_rule_count": len(review_rules) if isinstance(review_rules, list) else 0,
            "doc_count": len(docs),
            "imported_at": datetime.now(timezone.utc).isoformat(),
        }

    async def _get_package_info(self) -> Optional[dict]:
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT name, version, compatible_genres FROM packages WHERE id = ?",
                (self.package_id,),
            )
            if not rows:
                return None
            r = rows[0]
            return {
                "name": r["name"],
                "version": r["version"],
                "compatible_genres": json.loads(r["compatible_genres"] or "[]"),
            }

    async def _extract_taboos(self, meta_docs: list[dict]) -> list[str]:
        """从 meta 类文档提取宪法规约。

        双层提取策略：
        1. 段落追踪：匹配到禁忌标题后，进入禁忌段落，收集段落内所有非空、有意义的内容行
        2. 行级兜底：任意独立行匹配禁忌关键词也提取（覆盖非标题条目如「禁止主角开挂」）
        - 保持原文，不做 AI 加工（门禁Agent 直接注入到 system prompt）
        """
        SECTION_KEYWORDS = ["不允许", "禁止", "严禁", "绝不允许", "禁忌", "禁用", "taboo", "forbidden"]
        ALL_KEYWORDS = SECTION_KEYWORDS + ["不可", "不得"]

        def _clean(line: str) -> str:
            return line.strip().lstrip("#-*•1234567890. |>\t ")

        taboos: list[str] = []
        for doc_meta in meta_docs:
            doc = await get_doc_content(self.package_id, doc_meta["file"])
            if not doc:
                continue
            content = doc.get("content", "")
            lines = content.split("\n")
            in_taboo_section = False

            for line in lines:
                ls = line.strip()
                if not ls:
                    continue

                # 标题行：进入/退出禁忌段落
                if ls.startswith("#"):
                    cleaned = _clean(ls)
                    if any(kw.lower() in ls.lower() for kw in SECTION_KEYWORDS):
                        in_taboo_section = True
                        if cleaned and len(cleaned) > 3:
                            taboos.append(cleaned)
                    else:
                        in_taboo_section = False
                    continue

                # 禁忌段落内：收集所有有意义的非标题行
                if in_taboo_section:
                    cleaned = _clean(ls)
                    if cleaned and len(cleaned) > 3:
                        taboos.append(cleaned)
                    continue

                # 行级兜底：非段落内的独立禁忌行
                if any(kw.lower() in ls.lower() for kw in ALL_KEYWORDS):
                    cleaned = _clean(ls)
                    if cleaned and len(cleaned) > 3:
                        taboos.append(cleaned)

        return taboos

    async def _extract_style_convention(self, style_docs: list[dict]) -> dict:
        """从 style 类文档提取文风公约。

        提取策略：
        - 搜索「叙事」「文风」「节奏」「视角」「pov」「tone」等关键词
        - 构建 {关键词: 原文段落} 的映射
        """
        convention: dict = {}
        style_keywords = {
            "叙事": ["叙事", "视域", "视角", "pov", "叙述者"],
            "节奏": ["节奏", "pacing", "段落长度", "信息密度"],
            "文风": ["文风", "风格", "tone", "笔调", "语言"],
            "禁忌": ["禁忌", "禁用词", "禁止使用", "blacklist", "不可使用"],
            "对话": ["对话", "对白", "台词", "dialogue"],
            "描写": ["描写", "画面感", "具体", "感官"],
        }

        for doc_meta in style_docs:
            doc = await get_doc_content(self.package_id, doc_meta["file"])
            if not doc:
                continue
            content = doc.get("content", "")
            for section_key, keywords in style_keywords.items():
                for kw in keywords:
                    idx = content.lower().find(kw.lower())
                    if idx >= 0:
                        # 提取关键词所在段落
                        paragraph = self._extract_paragraph(content, idx)
                        if paragraph:
                            existing = convention.get(section_key, "")
                            convention[section_key] = (
                                existing + "\n" + paragraph if existing else paragraph
                            ).strip()
                        break  # 每个 section_key 只取第一个匹配

        if not convention:
            convention = {"叙事": "第三人称限知视角", "节奏": "中速偏慢，信息密度高", "文风": "技术细节丰富，冷峻克制"}
        return convention

    async def _extract_characters(self, char_docs: list[dict]) -> list[dict]:
        """从 character/faction 类文档提取角色列表。

        提取策略：
        - 读取文档中的 markdown 表格(表头含「角色」「姓名」「成员」等)
        - 兜底：提取所有 ## 级标题作为角色名
        - 每个角色返回 {name, description, traits}
        """
        import re
        characters: list[dict] = []
        seen_names = set()  # ponytail: dedup

        # 噪声过滤: 表格分隔线、中文列标题
        _noise = re.compile(
            r"^[-:\s|]+$"
            r"|^(性格|描述|备注|标签|类型|分类|特征|属性|等级|实力|身份|地位|所属|归属|阵营)$"
            r"|^[-=]{3,}$"
        )

        for doc_meta in char_docs:
            doc = await get_doc_content(self.package_id, doc_meta["file"])
            if not doc:
                continue
            content = doc.get("content", "")

            # 策略1: 解析 Markdown 表格
            # 匹配表格行: | 角色名 | 描述 | 标签 |
            # 匹配表格行: | 名称 | 描述 | ... |
            char_rows = re.findall(r'\|\s*([^\|\n]{1,30}?)\s*\|\s*(.{1,200}?)\s*\|', content)
            for name, desc, *traits_col in char_rows:
                traits = traits_col[0] if traits_col else ''
                name = name.strip()
                if name and len(name) >= 1 and len(name) <= 20 and not _noise.match(name):
                    if name not in seen_names:
                        seen_names.add(name)
                        characters.append({
                            "name": name,
                            "description": desc.strip()[:300] if desc else "",
                            "traits": [t.strip() for t in (traits or "").split(",") if t.strip()],
                            "source": doc_meta["file"],
                        })

            # 策略2: 兜底 - 提取 ## 标题作为角色名
            headers = re.findall(r'^## (.+)$', content, re.MULTILINE)
            for h in headers:
                h = h.strip()
                # 过滤明显不是角色名的标题(过长、含特定关键词)
                if len(h) <= 15 and h not in [c["name"] for c in characters]:
                    # 提取标题后的第一段作为描述
                    idx = content.find(h)
                    if idx >= 0:
                        para = self._extract_paragraph(content, idx + len(h))
                        desc = para.replace(h, "").strip().lstrip("#").strip()[:200]
                        if desc:
                            characters.append({
                                "name": h,
                                "description": desc,
                                "traits": [],
                                "source": doc_meta["file"],
                            })

        return characters

    async def _extract_world_info(self, world_docs: list[dict]) -> dict:
        """从世界设定文档提取结构化信息，按维度 key 分组。

        返回 {dimension_key: [{title, summary, keywords}]}
        每份文档提取标题 + 前 500 字摘要 + 关键词
        """
        import re

        # 构建反向映射: category → [dimension_key, ...]
        cat_to_dims: dict = {}
        for dim_key, cats in self.DIMENSION_MAP.items():
            for cat in cats:
                cat_to_dims.setdefault(cat, []).append(dim_key)

        # 关键词提取用简单分词
        kw_splitter = re.compile(r"[，、]")

        world_info: dict = {}
        for doc_meta in world_docs:
            doc = await get_doc_content(self.package_id, doc_meta["file"])
            if not doc:
                continue
            content = doc.get("content", "")
            cat = doc_meta.get("category", "meta")
            title = doc_meta.get("title", "")
            description = doc_meta.get("description", "")

            # 摘要: 取前 500 字符
            summary = content[:500]

            # 关键词: 从 title + description 用逗号/顿号分词
            kw_source = f"{title} {description}"
            keywords = [k.strip() for k in kw_splitter.split(kw_source) if k.strip()]
            # 去重保序
            seen = set()
            dedup_keywords = []
            for kw in keywords:
                if kw not in seen:
                    seen.add(kw)
                    dedup_keywords.append(kw)

            entry = {
                "title": title,
                "summary": summary,
                "keywords": dedup_keywords[:20],
            }

            # 按维度分组
            dim_keys = cat_to_dims.get(cat, [cat])
            for dim in dim_keys:
                if dim not in world_info:
                    world_info[dim] = []
                world_info[dim].append(entry)

        return world_info

    @staticmethod
    def _extract_paragraph(text: str, pos: int) -> str:
        """提取 pos 所在段落（以双换行分界）"""
        start = text.rfind("\n\n", 0, max(pos, 0))
        start = start + 2 if start >= 0 else 0
        end = text.find("\n\n", pos)
        if end < 0:
            end = len(text)
        return text[start:end].strip()

    async def _extract_foreshadows(self, plot_docs: list[dict]) -> list[dict]:
        """从 plot/meta/style 类文档提取伏笔。

        提取策略：
        - 匹配「伏笔」「foreshadow」「埋设」「触发」「回收」等关键词段落
        - 每份文档按双换行分段，含关键词的段落作为一条伏笔
        """
        import re
        foreshadow_keywords = re.compile(
            r"(伏笔|foreshadow|埋设|埋伏|暗示|铺垫|伏线|回收伏笔|触发伏笔)",
            re.IGNORECASE,
        )
        foreshadows: list[dict] = []
        for doc_meta in plot_docs:
            doc = await get_doc_content(self.package_id, doc_meta["file"])
            if not doc:
                continue
            content = doc.get("content", "")
            # 按双换行分段
            paragraphs = content.split("\n\n")
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue
                m = foreshadow_keywords.search(para)
                if m:
                    # 提取段落中前 300 字作为描述
                    desc = re.sub(r"^#+\s*", "", para)[:300]
                    foreshadows.append({
                        "description": desc,
                        "source": doc_meta["file"],
                        "category": doc_meta.get("category", ""),
                    })
        return foreshadows

    async def _extract_review_rules(self, review_docs: list[dict]) -> list[str]:
        """从 meta/style 文档提取审查规则。

        提取策略：
        - 匹配「审查」「评分」「标准」「维度」「检查」「review」「check」「score」等标题/段落
        - 按行提取含关键词的行
        """
        import re
        review_keywords = re.compile(
            r"(审查|评分|评级|维度|检查项|review|score|standard|criteria|六维|门禁|gate)",
            re.IGNORECASE,
        )
        rules: list[str] = []
        for doc_meta in review_docs:
            doc = await get_doc_content(self.package_id, doc_meta["file"])
            if not doc:
                continue
            content = doc.get("content", "")
            for line in content.split("\n"):
                line = line.strip()
                if not line:
                    continue
                m = review_keywords.search(line)
                if m:
                    clean = line.lstrip("#-*•1234567890. |>\\t ")
                    if len(clean) >= 6 and len(clean) <= 300:
                        rules.append(clean)
        return rules

    async def _upsert_novel(
        self,
        title: str,
        taboos: list[str],
        style_convention: dict,
        characters: list[dict],
        world_info: dict,
        foreshadows: list[dict] | None = None,
        review_rules: list[str] | None = None,
        genre_pack_id: str = "",
    ) -> None:
        """创建或更新 Novel 记录（含伏笔 + 审查规则）"""
        now = datetime.now(timezone.utc).isoformat()
        chars_json = json.dumps(characters, ensure_ascii=False)
        info_json = json.dumps(world_info, ensure_ascii=False)
        async with get_db() as db:
            # 安全迁移: 添加 foreshadows / review_rules 列 (若已存在则跳过)
            for col, default in [("foreshadows", "'[]'"), ("review_rules", "'[]'")]:
                try:
                    await db.execute(
                        f"ALTER TABLE novels ADD COLUMN {col} TEXT NOT NULL DEFAULT {default}"
                    )
                except Exception:
                    pass  # column already exists
            existing = await db.execute_fetchall(
                "SELECT id FROM novels WHERE id = ?", (self.novel_id,)
            )
            if existing:
                await db.execute(
                    """UPDATE novels SET
                        taboos = ?, style_convention = ?,
                        characters = ?, world_info = ?,
                        foreshadows = ?, review_rules = ?,
                        updated_at = ?
                       WHERE id = ?""",
                    (
                        json.dumps(taboos, ensure_ascii=False),
                        json.dumps(style_convention, ensure_ascii=False),
                        chars_json,
                        info_json,
                        json.dumps(foreshadows or [], ensure_ascii=False),
                        json.dumps(review_rules or [], ensure_ascii=False),
                        now,
                        self.novel_id,
                    ),
                )
            else:
                await db.execute(
                    """INSERT INTO novels (id, title, subculture_package_id, genre_pack_id,
                       taboos, style_convention, characters, world_info,
                       foreshadows, review_rules, status, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'planning', ?, ?)""",
                    (
                        self.novel_id,
                        title,
                        self.package_id,
                        genre_pack_id,
                        json.dumps(taboos, ensure_ascii=False),
                        json.dumps(style_convention, ensure_ascii=False),
                        chars_json,
                        info_json,
                        json.dumps(foreshadows or [], ensure_ascii=False),
                        json.dumps(review_rules or [], ensure_ascii=False),
                        now,
                        now,
                    ),
                )
            await db.commit()

    @staticmethod
    def _infer_genre_pack(compatible_genres: list[str]) -> str:
        """从亚文化包的兼容题材推断 genre_pack"""
        genre_to_pack = {
            "玄幻": "xuanhuan",
            "都市": "dushi",
            "言情": "romance",
        }
        for genre in compatible_genres:
            pack = genre_to_pack.get(genre)
            if pack:
                return pack
        return "base"


# ============================================================================
# 便捷函数
# ============================================================================


async def create_novel_with_subculture(
    title: str,
    package_id: str,
    novel_id: str | None = None,
) -> dict:
    """创建 Novel 并导入亚文化包世界观。

    这是取消 AutoBibleGenerator 后的统一入口。
    用户必须先有亚文化包才能创建 Novel。
    """
    nid = novel_id or str(uuid.uuid4())[:12]

    importer = SubcultureWorldImporter(novel_id=nid, package_id=package_id, title=title)
    result = await importer.import_to_novel()

    return result
