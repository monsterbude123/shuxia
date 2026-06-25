# subculture-source-tracing

> L1-050
> 来源 Proposal: specs/06-26-subculture-ux-refactor/proposal.md
> 状态: draft

库条目 SHALL 携带其源文档路径（`source_doc_file`），支持"条目 → 原文"与"原文 → 引用条目"双向回溯，使亚文化库从黑盒变为可审计资产。历史无源字段条目 SHALL 优雅降级，不阻塞浏览。

## ADDED Requirements

### Requirement: 库条目持久化源文档路径

`subculture_library` 表 SHALL 新增 `source_doc_file TEXT` 列；`extract_library` 在生成 entries 时 SHALL 把文档 `file` 字段保留到每个 entry 中（不只保留 `key/value`），并在条目级别记录代表性源文件。

#### Scenario: 新导入包提取条目携带源文档

- **GIVEN** 包 `pkg-001` 含 3 份 `style` 分类文档（`yiuti.md`/`neon-glitch.md`/`chromance.md`）
- **WHEN** 调用 `POST /api/v1/subculture-library/extract` 且 `package_id=pkg-001`
- **THEN** 系统 SHALL 为 `style` 分类生成 1 条库条目
- **AND** 该条目 `content.entries` 数组中每个 entry SHALL 包含 `source_doc_file` 字段
- **AND** `source_doc_file` SHALL 等于对应 `documents.file` 值（如 `yiuti.md`）
- **AND** 响应 SHALL NOT 丢失现有 `key/value/tags` 字段

#### Scenario: 历史条目无 source_doc_file

- **GIVEN** 数据库中存在 `source_doc_file IS NULL` 的旧条目（迁移前导入）
- **WHEN** 前端请求该条目详情
- **THEN** 系统 SHALL 返回条目数据，`source_doc_file` 字段为 `null`
- **AND** SHALL NOT 抛出错误或 500

### Requirement: 条目 → 原文跳转

前端在库条目详情视图 SHALL 提供"查看原文"入口，仅当 `source_doc_file` 非空时显示；点击 SHALL 跳转到 DocViewer。

#### Scenario: 点击查看原文跳转 DocViewer

- **GIVEN** 用户在亚文化库选中条目 `item-abc`，其 `source_doc_file="yiuti.md"`、`source_package_id="pkg-001"`
- **WHEN** 用户点击"查看原文"按钮
- **THEN** 系统 SHALL 在新浏览器 tab 打开路由 `/packages/pkg-001/docs/yiuti.md`
- **AND** SHALL NOT 离开当前库浏览页

#### Scenario: 历史条目隐藏查看原文按钮

- **GIVEN** 条目 `source_doc_file` 为 `null`
- **WHEN** 渲染该条目详情面板
- **THEN** 系统 SHALL NOT 渲染"查看原文"按钮
- **AND** SHALL NOT 在控制台输出错误

#### Scenario: 源文档已被删除

- **GIVEN** 条目 `source_doc_file="gone.md"` 但 `documents` 表中已无此文件
- **WHEN** 用户点击"查看原文"
- **THEN** 系统 SHALL 跳转到 DocViewer 路由
- **AND** DocViewer SHALL 显示 404 提示"原文已不存在"
- **AND** SHALL NOT 抛出未捕获异常

### Requirement: 原文 → 引用条目反向链接

DocViewer 在展示文档时 SHALL 显示"已被 N 个库条目引用"徽标，N 为以该文档为 `source_doc_file` 的库条目数。

#### Scenario: 文档被多个条目引用

- **GIVEN** `documents(package_id=pkg-001, file=glossary.md)` 存在，且有 2 条库条目的 `source_doc_file=glossary.md`
- **WHEN** 用户在 DocViewer 浏览该文档
- **THEN** 系统 SHALL 显示"已被 2 个库条目引用"徽标
- **AND** 点击徽标 SHALL 跳转到 `/subculture-library?source_doc_file=glossary.md` 并预筛选

#### Scenario: 文档无任何引用

- **GIVEN** 文档 `orphan.md` 在 `subculture_library` 中无任何条目引用
- **WHEN** DocViewer 渲染该文档
- **THEN** 系统 SHALL NOT 显示引用徽标
- **AND** SHALL NOT 显示 N=0 的占位文本

## Open Questions

- `source_doc_file` 是放在条目级别（一条目一文件）还是 entry 级别（一条目多文件）？proposal 提议条目级别，但 extract 当前按分类聚合多文档为一条目，需在 design 阶段决定是用数组 `source_doc_files` 还是只记录首文件。
- 历史条目是否需要批量回填脚本？还是仅对新导入生效、老条目保持 null？
