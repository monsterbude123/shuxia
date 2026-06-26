# reparse-library-sync

> L1-051
> 来源 Proposal: specs/06-26-subculture-ux-refactor/proposal.md
> 状态: draft

`api_reparse_package` SHALL 在更新 `documents.category` 后自动按 `source_package_id` 重建该包对应的库条目，消除"旧条目含已废弃 category、新条目并存"的孤儿状态。重建 SHALL 幂等且返回三计数审计结果。

## MODIFIED Requirements

### Requirement: 重新解析联动重建库条目

> 来源: backend/subculture/routers/packages.py::api_reparse_package（当前仅 UPDATE documents.category + manifest，完全不触碰 subculture_library）
> 变更: documents.category 更新成功后，按 source_package_id 同步删除旧条目并按新分类重新提取

#### Scenario: category 变化触发条目重建

- **GIVEN** 包 `pkg-001` 当前有库条目 `pkg-001 · style`（基于旧分类 `style`）
- **AND** reparse 后 `yiuti.md` 的 category 从 `style` 改为 `technique`
- **WHEN** 调用 `POST /api/packages/pkg-001/reparse`
- **THEN** 系统 SHALL 在 documents UPDATE 提交后，扫描 `subculture_library WHERE source_package_id=pkg-001`
- **AND** SHALL 删除所有旧条目（name 含已不存在的 category 组合）
- **AND** SHALL 按 extract_library 的 `_CATEGORY_TO_TYPE` 聚合逻辑生成新条目
- **AND** 新条目 `name` SHALL 反映新 category（如 `pkg-001 · technique`）

#### Scenario: category 未变化的条目保留

- **GIVEN** 包 `pkg-001` 有 2 个分类的文档：`physics`（reparse 后仍是 physics）+ `style`（reparse 后变 technique）
- **WHEN** reparse 完成
- **THEN** `pkg-001 · physics` 条目 SHALL 被保留（或重建为等价条目）
- **AND** `pkg-001 · style` 条目 SHALL 被删除
- **AND** `pkg-001 · technique` 条目 SHALL 被创建

#### Scenario: 重建幂等

- **GIVEN** 包 `pkg-001` 已完成一次 reparse + 重建
- **WHEN** 立即再次调用 reparse（无文档内容变化）
- **THEN** 系统 SHALL NOT 产生重复条目
- **AND** `deleted_items` 与 `created_items` 计数 SHALL 均为 0

#### Scenario: reparse 失败时不破坏旧条目

- **GIVEN** reparse 过程中 embedding API 超时
- **WHEN** `_infer_category` 抛出未恢复异常
- **THEN** 系统 SHALL 回滚 documents UPDATE 与 subculture_library 重建到 reparse 前状态
- **AND** SHALL NOT 留下"documents 已更新但 library 仍旧"的中间态

### Requirement: 返回三计数审计结果

`api_reparse_package` 响应 SHALL 包含 `updated_docs` / `deleted_items` / `created_items` 三个整数字段，使用户可验证重建是否生效。

#### Scenario: 响应结构

- **WHEN** reparse 成功返回
- **THEN** 响应 JSON SHALL 包含字段：`success: bool`、`reclassified: int`（保留）、`total: int`（保留）、`updated_docs: int`、`deleted_items: int`、`created_items: int`
- **AND** `updated_docs` SHALL 等于 `documents.category` 实际被 UPDATE 的行数
- **AND** `deleted_items` SHALL 等于本次从 `subculture_library` 删除的行数
- **AND** `created_items` SHALL 等于本次 INSERT 到 `subculture_library` 的行数

#### Scenario: 三计数全为 0

- **GIVEN** 包内所有文档 category 均未变化，且库中无该包条目
- **WHEN** reparse 完成
- **THEN** `updated_docs=0`、`deleted_items=0`、`created_items=0`
- **AND** 响应 HTTP 状态 SHALL 仍为 200

### Requirement: 用户手动新建条目不受重建影响

仅由 extract 流程产生的条目（`source_package_id` 非空且 name 匹配 `{pkg_name} · {cat}` 模式）SHALL 参与重建；用户手动新建的条目（`source_package_id` 为空）SHALL 保留。

#### Scenario: 手动条目保留

- **GIVEN** 用户在库中手动新建了条目 `my-style`（`source_package_id=NULL`）
- **AND** 该条目与 `pkg-001` 无来源关系
- **WHEN** 对 `pkg-001` 触发 reparse 重建
- **THEN** `my-style` 条目 SHALL NOT 被删除
- **AND** `deleted_items` 计数 SHALL NOT 包含它

## Open Questions

- 重建策略是"全删全建"还是"diff 重建"（只删变化的 category 对应条目）？前者实现简单但会丢失用户对自动条目的手动编辑；后者需在条目上记录 `last_extracted_at` 或 hash。
- 是否需要把重建逻辑下沉到 `import_service` 或新建 `library_sync_service`，避免 `packages.py` 路由层承担业务逻辑？design 阶段决定。
