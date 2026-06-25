-- 写作引擎模块 Schema
-- State-first 设计：字段从 WriterState / PlotDesignState 反推
-- 9 张核心表：novels / outlines / storylines / foreshadows / cast_relations
--              chapters / beat_sheets / chapter_drafts / chapter_reviews
--
-- 设计决策：
-- 1. 只建核心写作链路必需的表，排除 PlotPilot 的 DAG/自动驾驶/编年史等
-- 2. novels.subculture_package_id → packages.id，亚文化包与世界绑定
-- 3. JSON 字段存 TEXT（SQLite 无原生 JSON 类型）
-- 4. 状态机由 LangGraph Checkpoint 管理，不在 schema 重复

-- ============================================================================
-- 小说（1:1 亚文化包）
-- ============================================================================
CREATE TABLE IF NOT EXISTS novels (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    subculture_package_id TEXT NOT NULL,
    genre_pack_id TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft',      -- draft | planning | writing | completed
    taboos TEXT NOT NULL DEFAULT '[]',         -- JSON [约束规则]，从亚文化包 meta 文档导入
    style_convention TEXT NOT NULL DEFAULT '{}', -- JSON {style, tone, pov, ...}
    characters TEXT NOT NULL DEFAULT '[]',       -- JSON [{name, description, traits}]
    world_info TEXT NOT NULL DEFAULT '{}',       -- JSON {category: [{title, summary, keywords}]}
    foreshadows TEXT NOT NULL DEFAULT '[]',      -- JSON [{description, planted_chapter, ...}]
    review_rules TEXT NOT NULL DEFAULT '[]',     -- JSON [审查规则]
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (subculture_package_id) REFERENCES packages(id)
);

-- ============================================================================
-- 大纲（1:1 novel）
-- ============================================================================
CREATE TABLE IF NOT EXISTS outlines (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL UNIQUE,
    content TEXT NOT NULL,                     -- JSON {volumes: [{number, title, parts: [...]}]}
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ============================================================================
-- 故事线（N:1 novel）
-- ============================================================================
CREATE TABLE IF NOT EXISTS storylines (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    name TEXT NOT NULL,
    start_chapter INTEGER,
    end_chapter INTEGER,
    arc_type TEXT DEFAULT '',                  -- 弧光类型
    milestones TEXT NOT NULL DEFAULT '[]',     -- JSON [{chapter, event}]
    created_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ============================================================================
-- 伏笔（N:1 novel）
-- ============================================================================
CREATE TABLE IF NOT EXISTS foreshadows (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    description TEXT NOT NULL,
    planted_chapter INTEGER NOT NULL,          -- 布设章号
    trigger_chapter INTEGER,                   -- 触发节点章号
    resolved_chapter INTEGER,                  -- 回收节点章号
    status TEXT NOT NULL DEFAULT 'planted',    -- planted | triggered | resolved
    created_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ============================================================================
-- 角色关系（N:1 novel）
-- ============================================================================
CREATE TABLE IF NOT EXISTS cast_relations (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    relations TEXT NOT NULL DEFAULT '[]',      -- JSON [{target, type, description}]
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ============================================================================
-- 章节（N:1 novel）
-- ============================================================================
CREATE TABLE IF NOT EXISTS chapters (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    number INTEGER NOT NULL,                   -- 章号
    title TEXT DEFAULT '',
    scene_description TEXT DEFAULT '',         -- 场景描述
    characters_in_scene TEXT NOT NULL DEFAULT '[]', -- JSON [角色名]
    plan_data TEXT NOT NULL DEFAULT '{}',            -- JSON {foreshadow_ids, emotional_temperature, ...}
    status TEXT NOT NULL DEFAULT 'pending',    -- pending | drafting | reviewing | completed
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, number)
);

-- ============================================================================
-- 节拍（1:1 chapter）—— 由节拍规划师产出
-- ============================================================================
CREATE TABLE IF NOT EXISTS beat_sheets (
    id TEXT PRIMARY KEY,
    chapter_id TEXT NOT NULL UNIQUE,
    beats TEXT NOT NULL,                       -- JSON [{beat_number, type, description, pov}]
    created_at TEXT NOT NULL,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
);

-- ============================================================================
-- 章稿版本（N:1 chapter）—— 每一轮生成存一个版本
-- ============================================================================
CREATE TABLE IF NOT EXISTS chapter_drafts (
    id TEXT PRIMARY KEY,
    chapter_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    content TEXT NOT NULL,
    word_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE,
    UNIQUE(chapter_id, version)
);

-- ============================================================================
-- 章审查记录（N:1 chapter）—— 每轮审查一条记录
-- ============================================================================
CREATE TABLE IF NOT EXISTS chapter_reviews (
    id TEXT PRIMARY KEY,
    chapter_id TEXT NOT NULL,
    draft_id TEXT,
    passed BOOLEAN NOT NULL,
    overall_score REAL DEFAULT 0.0,            -- 0-100
    dimensions TEXT NOT NULL DEFAULT '{}',     -- JSON {维度名: 得分}
    failed_dimensions TEXT NOT NULL DEFAULT '[]', -- JSON [违规维度名]
    critique TEXT DEFAULT '',
    revision_number INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE,
    FOREIGN KEY (draft_id) REFERENCES chapter_drafts(id)
);

-- ============================================================================
-- 角色弧光（N:1 novel:1 volume）—— 角色分卷成长轨迹
-- ============================================================================
CREATE TABLE IF NOT EXISTS character_arcs (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    volume INTEGER NOT NULL,
    start_state TEXT NOT NULL,
    end_state TEXT NOT NULL,
    key_events TEXT NOT NULL DEFAULT '[]',  -- JSON [{chapter, event}]
    arc_type TEXT DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ============================================================================
-- 角色动线（N:1 novel:1 volume:1 chapter）—— 逐章定位与事件摘要
-- ============================================================================
CREATE TABLE IF NOT EXISTS character_trails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    volume INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    location TEXT NOT NULL,
    location_key TEXT DEFAULT '',
    event_summary TEXT DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ============================================================================
-- 聊天日志（N：1 novel）—— Agent 对话持久化，支持分页查询
-- ============================================================================
CREATE TABLE IF NOT EXISTS chat_logs (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    session_id TEXT NOT NULL DEFAULT '',
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    node_name TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ============================================================================
-- 章节角色分配（N:1 novel）—— 分卷章节 → 角色映射
-- ============================================================================
CREATE TABLE IF NOT EXISTS chapter_cast (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    novel_id TEXT NOT NULL,
    volume INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    character_name TEXT NOT NULL,
    role TEXT DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, volume, chapter, character_name)
);

-- ============================================================================
-- IDE 工作台 AI 透明化升级 — 新增表（Spec v0.2.1 §4 数据模型）
-- ============================================================================

-- ============================================================================
-- Skill 升级版（v2）—— 从提示词模板升级为可执行工作流
-- ============================================================================
CREATE TABLE IF NOT EXISTS skills (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    category TEXT NOT NULL DEFAULT 'custom' CHECK(category IN ('writing','review','worldbuilding','style','custom')),
    prompt_template TEXT NOT NULL,
    variables TEXT DEFAULT '[]',              -- JSON SkillVariable[]
    tool_chain TEXT DEFAULT '[]',             -- JSON ToolStep[]
    context_selector TEXT NOT NULL,           -- JSON ContextSelector
    post_process TEXT DEFAULT '{}',           -- JSON PostProcessConfig
    trigger_conditions TEXT DEFAULT '[]',     -- JSON TriggerCondition[]
    enabled INTEGER DEFAULT 1,
    is_system INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================================
-- 规则分层 —— Global / Project / File / Inline 四级
-- ============================================================================
CREATE TABLE IF NOT EXISTS rules (
    id TEXT PRIMARY KEY,
    scope TEXT NOT NULL CHECK(scope IN ('global','project','file','inline')),
    novel_id TEXT,                            -- NULL for global scope
    file_path TEXT,                           -- file-scoped
    priority INTEGER NOT NULL DEFAULT 100,    -- 越低越优先
    label TEXT NOT NULL,
    content TEXT NOT NULL,
    enabled INTEGER DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id)
);

-- ============================================================================
-- Agent 定义 —— 可配置的 AI 角色实体
-- ============================================================================
CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    persona TEXT NOT NULL,
    context_config TEXT NOT NULL,             -- JSON ContextSelector
    default_model TEXT DEFAULT 'deepseek-v3',
    is_system INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================================
-- Agent-Skill 多对多关联
-- ============================================================================
CREATE TABLE IF NOT EXISTS agent_skills (
    agent_id TEXT NOT NULL,
    skill_id TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,             -- 执行顺序
    PRIMARY KEY (agent_id, skill_id),
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

-- ============================================================================
-- Agent-Tool 多对多关联
-- ============================================================================
CREATE TABLE IF NOT EXISTS agent_tools (
    agent_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,                  -- 工具名称（与 Tools 模块注册名一致）
    PRIMARY KEY (agent_id, tool_name),
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE
);

-- ============================================================================
-- Agent-Rule 多对多关联
-- ============================================================================
CREATE TABLE IF NOT EXISTS agent_rules (
    agent_id TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    PRIMARY KEY (agent_id, rule_id),
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
);

-- ============================================================================
-- 任务历史 —— Chat / Builder 模式共用
-- ============================================================================
CREATE TABLE IF NOT EXISTS task_history (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    mode TEXT NOT NULL CHECK(mode IN ('chat', 'batch')),
    agent_id TEXT,
    skill_id TEXT,
    instruction TEXT NOT NULL,
    context_snapshot TEXT,                    -- JSON 执行时的上下文快照
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','running','completed','failed','cancelled')),
    result TEXT,                              -- JSON {diffs: [], suggestions: [], errors: []}
    token_usage TEXT,                         -- JSON {prompt_tokens, completion_tokens, total_tokens}
    started_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id)
);

-- ============================================================================
-- 上下文快照 —— 保存/恢复 AI 上下文配置
-- ============================================================================
CREATE TABLE IF NOT EXISTS context_snapshots (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    chapter_num INTEGER,
    label TEXT NOT NULL,
    context_config TEXT NOT NULL,             -- JSON 完整上下文配置（锁定/权重/注入）
    prompt_preview TEXT,                      -- 当时生成的完整 Prompt
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id)
);

-- ============================================================================
-- Builder 任务模板 —— 可复用的任务编排方案
-- ============================================================================
CREATE TABLE IF NOT EXISTS task_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    tasks_json TEXT NOT NULL,                 -- JSON BuilderTask[]
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================================
-- IDE 工作台 v0.4 — 文件归档树（Spec §6）
-- 文件树作为主组织维度，支持嵌套文件夹 + 阶段/分类/维度/智能文件夹类型
-- ============================================================================
CREATE TABLE IF NOT EXISTS file_tree (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    parent_id TEXT,                            -- NULL = 根节点
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('file','folder')),
    folder_type TEXT DEFAULT 'normal',         -- normal|stage|category|dimension|smart
    file_ref TEXT,                             -- file 类型时关联的文档/章节 ID
    tags TEXT DEFAULT '[]',                    -- JSON 多标签归属
    status TEXT DEFAULT 'drafting',            -- drafting|completed|reviewing
    sort_order INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES file_tree(id) ON DELETE CASCADE
);

-- ============================================================================
-- IDE 工作台 v0.4 — 章节上下文配置（Spec §6）
-- 透明化必需：锁定/权重/移除/注入/编辑 五种干预手段的持久化
-- ============================================================================
CREATE TABLE IF NOT EXISTS chapter_context_config (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    chapter_num INTEGER NOT NULL,
    locked_items TEXT DEFAULT '[]',            -- JSON 锁定的上下文项 ID
    weight_overrides TEXT DEFAULT '{}',        -- JSON {itemId: weight}
    removed_items TEXT DEFAULT '[]',           -- JSON 临时移除的项
    injected_rules TEXT DEFAULT '[]',          -- JSON 临时注入的规则
    edited_items TEXT DEFAULT '{}',            -- JSON 临时编辑的项 {itemId: newContent}
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, chapter_num)
);
