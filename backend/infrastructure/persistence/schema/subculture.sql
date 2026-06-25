-- 亚文化世界观管理模块 Schema
-- 6 张表：packages / documents / query_chains / categories / validations / settings

CREATE TABLE IF NOT EXISTS packages (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    author TEXT DEFAULT '',
    description TEXT DEFAULT '',
    compatible_genres TEXT DEFAULT '[]',
    entries_count INTEGER DEFAULT 0,
    storage_path TEXT NOT NULL,
    import_time TEXT NOT NULL,
    UNIQUE(name, version)
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id TEXT NOT NULL,
    file TEXT NOT NULL,
    title TEXT DEFAULT '',
    category TEXT DEFAULT '',
    description TEXT DEFAULT '',
    load_triggers TEXT DEFAULT '[]',
    content TEXT DEFAULT '',
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE CASCADE,
    UNIQUE(package_id, file)
);

CREATE TABLE IF NOT EXISTS query_chains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id TEXT NOT NULL,
    question TEXT DEFAULT '',
    chain TEXT DEFAULT '[]',
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id TEXT NOT NULL,
    key TEXT NOT NULL,
    label TEXT NOT NULL,
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE CASCADE,
    UNIQUE(package_id, key)
);

CREATE TABLE IF NOT EXISTS validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id TEXT NOT NULL,
    report_json TEXT NOT NULL,
    validated_at TEXT NOT NULL,
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

INSERT OR IGNORE INTO settings (key, value) VALUES ('theme', 'system');

-- ============================================================================
-- 维度（1:N package）—— 亚文化世界观的显式维度层
-- ============================================================================
CREATE TABLE IF NOT EXISTS dimensions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id TEXT NOT NULL,
    key TEXT NOT NULL,
    label TEXT NOT NULL,
    category TEXT DEFAULT '',
    description TEXT DEFAULT '',
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE CASCADE,
    UNIQUE(package_id, key)
);

-- ============================================================================
-- 亚文化库 —— 创作资源集合，可被 Skill/Agent/Prompt 引用（Spec v0.2.1 §4.5）
-- ============================================================================
CREATE TABLE IF NOT EXISTS subculture_library (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL CHECK(type IN ('terminology','meme','style','reference','preference')),
    name TEXT NOT NULL,
    content TEXT NOT NULL,                     -- JSON {entries: [{key, value, tags, examples, source_doc_file}]}
    tags TEXT DEFAULT '[]',                    -- JSON array of tag strings
    source_package_id TEXT,                    -- 来源亚文化包（可为空）
    source_doc_file TEXT,                      -- 表级源文档（首文件，D1）；历史条目 NULL
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (source_package_id) REFERENCES packages(id)
);
