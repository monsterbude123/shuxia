# import-extract-merge

> L3-150
> 来源 Proposal: specs/06-26-subculture-ux-refactor/proposal.md
> 状态: draft

ImportView SHALL 在 ZIP/文件夹导入成功后自动触发 `extract_library`，并跳转到 `/subculture-library?package={id}`，消除当前"导入 → 包详情 → 手动去库 → 点提取"的四步割裂。PackageDetailView SHALL 保留"提取到库"入口以兼容老包。

## MODIFIED Requirements

### Requirement: 导入成功自动触发提取

> 来源: frontend/src/views/ImportView.vue::doImport / doFolderImport（当前 `setTimeout(() => router.push('/packages/' + pkgId), 1000)`）
> 变更: 导入成功后调用 `POST /api/v1/subculture-library/extract`，再跳转 `/subculture-library?package={id}`

#### Scenario: ZIP 导入成功后自动提取并跳库

- **GIVEN** 用户在 ImportView 选择 `cyberpunk.zip` 并点击"确认导入"
- **WHEN** `POST /packages/import/zip` 返回 `package.id=pkg-001` 成功
- **THEN** 前端 SHALL 立即调用 `POST /api/v1/subculture-library/extract` body `{package_id: "pkg-001"}`
- **AND** extract 返回后 SHALL 跳转到 `/subculture-library?package=pkg-001`
- **AND** SHALL NOT 跳转到 `/packages/pkg-001`
- **AND** 顶部 SHALL 显示 toast "导入成功，已提取 N 个条目"

#### Scenario: 文件夹导入走相同流程

- **GIVEN** 用户填写文件夹路径并点击"导入文件夹"
- **WHEN** `POST /packages/import/folder` 返回 `package.id=pkg-002`
- **THEN** 前端 SHALL 调用 extract 接口
- **AND** 跳转目标 SHALL 与 ZIP 模式一致（`/subculture-library?package=pkg-002`）

#### Scenario: 导入失败不触发 extract

- **WHEN** `POST /packages/import/zip` 返回错误（如 ZIP 损坏、manifest 缺失）
- **THEN** 前端 SHALL NOT 调用 extract 接口
- **AND** SHALL 显示错误详情（保留现有 n-collapse 错误列表）
- **AND** SHALL NOT 跳转

### Requirement: extract 失败回退到包详情

extract 调用失败时 SHALL 回退跳转到包详情页并显示错误提示，确保用户能看到导入的包。

#### Scenario: extract 接口返回错误

- **GIVEN** 导入成功，`package.id=pkg-001`
- **WHEN** `POST /api/v1/subculture-library/extract` 返回 5xx 或网络超时
- **THEN** 前端 SHALL 跳转到 `/packages/pkg-001`
- **AND** SHALL 显示 toast "导入成功但提取失败，可手动在包详情页触发"
- **AND** SHALL NOT 抛出未捕获异常

#### Scenario: extract 返回 0 条条目

- **GIVEN** 导入成功，但包内所有文档分类均映射为已存在的条目（幂等跳过）
- **WHEN** extract 返回 `created_count=0`
- **THEN** 前端 SHALL 仍跳转到 `/subculture-library?package=pkg-001`
- **AND** toast SHALL 显示"导入成功，库中已有该包的条目"
- **AND** SHALL NOT 视为错误

### Requirement: SubcultureLibrary 顶部入口跳转导入

SubcultureLibrary 顶部"导入新包"按钮 SHALL 跳转到 `/import`。

#### Scenario: 点击导入新包

- **GIVEN** 用户位于 `/subculture-library`
- **WHEN** 点击顶部"导入新包"按钮
- **THEN** 系统 SHALL 跳转到 `/import`
- **AND** SHALL NOT 弹出模态或抽屉

### Requirement: PackageDetailView 保留手动提取入口

PackageDetailView SHALL 在操作区提供"提取到库"按钮，触发 extract 后跳转库页面，兼容老包与重试场景。

#### Scenario: 手动触发提取

- **GIVEN** 用户位于 `/packages/pkg-001`（老包，库中无该包条目）
- **WHEN** 用户点击"提取到库"按钮
- **THEN** 系统 SHALL 调用 `POST /api/v1/subculture-library/extract` body `{package_id: "pkg-001"}`
- **AND** 成功后 SHALL 跳转 `/subculture-library?package=pkg-001`
- **AND** SHALL 显示 toast "已提取 N 个条目到库"

#### Scenario: 老包已存在条目

- **GIVEN** 包 `pkg-001` 已在库中有 5 个条目
- **WHEN** 用户点击"提取到库"
- **THEN** extract 接口 SHALL 幂等返回（不产生重复条目）
- **AND** 前端 SHALL 跳转 `/subculture-library?package=pkg-001`
- **AND** toast SHALL 显示"该包条目已存在，未产生新条目"

#### Scenario: 提取失败留在包详情

- **WHEN** extract 接口返回错误
- **THEN** 系统 SHALL NOT 跳转
- **AND** SHALL 显示错误 toast
- **AND** "提取到库"按钮 SHALL 恢复可点击

### Requirement: 移除 SubcultureLibrary 的"从亚文化包提取"模态

原 SubcultureLibrary 顶部的"从亚文化包提取"2 步模态（选包 → 预览 → 确认）SHALL 移除，由 PackageDetailView 的"提取到库"按钮替代。

#### Scenario: 不再渲染提取模态

- **WHEN** 渲染 SubcultureLibrary 页面
- **THEN** SHALL NOT 渲染"从亚文化包提取"按钮
- **AND** SHALL NOT 渲染 2 步提取模态（`importModalOpen` / `importStep` 状态）
- **AND** 顶部 SHALL 仅保留"导入新包"与"新建条目"两个 CTA

## Open Questions

- 导入后自动 extract 是否应改为可选（用户在 ImportView 勾选"导入后自动提取"）？强制提取可能让只想导入文档的用户感到冗余。
- extract 失败回退到包详情后，是否需要在包详情顶部显示"上次提取失败，点击重试"横幅？
- 是否保留 SubcultureLibrary 的"从亚文化包提取"入口作为隐藏功能（如 `?legacy=1`）以兼容老用户习惯？proposal 倾向完全移除。
