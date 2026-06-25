# Tasks: 书侠 ShuXia 迭代任务清单

> **版本**: v1.0 | **日期**: 2026-06-23 | **来源**: [spec.md](spec.md) v1.0.0
> **状态**: approved → 执行中

---

## 版本路线总览

| 版本 | 范围 | 目标 | 估算工时 |
|------|------|------|---------|
| **v0.6.0**（当前） | 核心功能 + 部分重要功能 | 验证核心创作管线可行性 | ~150 人天 |
| **v0.8.0** | 全部核心 + 全部重要功能 | 完整创作工具闭环 | ~235 人天 |
| **v1.0.0** | + 全部基础支撑能力达标 | 正式发布，全链路稳定 | ~275 人天 |
| **v1.5.0** | + 增值功能 | 体验提升，差异化成型 | ~330 人天 |
| **v2.0.0** | + 题材市集 + 团队协作 + 多语言 + 云端同步 | 生态扩展，平台化 | ~365 人天 |

---

## v0.6.0 任务（当前）

### Phase 0: 底座修复

| ID | 任务 | 粒度 | 状态 | 关联 Spec |
|----|------|------|------|-----------|
| T0.1 | 修复前端 TypeScript 编译错误 | 2h | 进行中 | — |
| T0.2 | 修复 Vue 组件 console.error | 1h | 进行中 | — |
| T0.3 | Sidecar 启动稳定性修复 | 4h | 待实现 | sidecar-lifecycle |
| T0.4 | 统一错误反馈覆盖所有 API 端点 | 4h | 待实现 | — |

### Phase 1: 沙盒定义

| ID | 任务 | 粒度 | 状态 | 关联 Spec |
|----|------|------|------|-----------|
| T1.1 | 维度管理 CRUD API 端点 | 3h | 待实现 | dimension-management |
| T1.2 | 维度管理前端 Tab 页面 | 4h | 待实现 | dimension-management |
| T1.3 | 映射预览（亚文化→小说 world_info 维度化分组） | 4h | 待实现 | dimension-management |
| T1.4 | 概念注册表 YAML Schema 定义 | 3h | 待实现 | concept-registry |
| T1.5 | 概念注册表 CRUD API | 5h | 待实现 | concept-registry |
| T1.6 | 概念注册表前端视图 | 5h | 待实现 | concept-registry |
| T1.7 | 文档 PATCH 编辑端点（content/category/triggers） | 3h | 待实现 | import-export-roundtrip |
| T1.8 | 文档编辑前端（Markdown 编辑器 + 属性面板） | 4h | 待实现 | import-export-roundtrip |

### Phase 2: 剧情编织 — 规划层

| ID | 任务 | 粒度 | 状态 | 关联 Spec |
|----|------|------|------|-----------|
| T2.1 | 总纲设计 7 步管线全通（outline→storyline→foreshadow→角色+世界观→beat→interrupt） | 8h | 部分实现 | writing-pipeline |
| T2.2 | 人工审阅门禁前端（模态面板 + 通过/驳回/编辑） | 4h | 部分实现 | writing-pipeline |
| T2.3 | 分卷骨架 AI 生成 + 拖拽排序 | 5h | 部分实现 | writing-pipeline |
| T2.4 | 角色分配矩阵（章节-角色映射开关） | 4h | 部分实现 | writing-pipeline |
| T2.5 | 伏笔播种（按 40%/20%/20%/15%/5% 比例） | 4h | 部分实现 | writing-pipeline |
| T2.6 | 角色弧光 CRUD + AI 建议端点 | 5h | 部分实现 | writing-pipeline |
| T2.7 | CastView 弧光编辑 Tab 完善 | 4h | 部分实现 | writing-pipeline |

### Phase 3: 细节降噪

| ID | 任务 | 粒度 | 状态 | 关联 Spec |
|----|------|------|------|-----------|
| T3.1 | 章节 8 维模板 CRUD 端点 + 前端 | 6h | 部分实现 | writing-pipeline |
| T3.2 | 章节写作 10 步管线全通（门禁→上下文→节拍→伏笔→文风→生成→审查→修正） | 8h | 部分实现 | writing-pipeline |
| T3.3 | 6 维审查（宪法/术语/角色/剧情/文风/结构）通过标准调优 | 5h | 待实现 | writing-pipeline |
| T3.4 | 5 轮修正循环超限 → 人工接管逻辑 | 3h | 待实现 | writing-pipeline |
| T3.5 | 导入错误 details 前端友好展示 | 3h | 待实现 | import-export-roundtrip |
| T3.6 | 引用图 ECharts 渲染性能优化（100+ 节点） | 3h | 待实现 | graph-rendering |

### Phase 4: 全局润色

| ID | 任务 | 粒度 | 状态 | 关联 Spec |
|----|------|------|------|-----------|
| T4.1 | 全局审计 5 类 API 端点 | 6h | 待实现 | tool-ecosystem |
| T4.2 | 全局审计前端面板 | 5h | 待实现 | tool-ecosystem |
| T4.3 | 角色动线可视化（时间轴 + 情绪曲线） | 8h | 待实现 | writing-pipeline |
| T4.4 | ChatLog 会话持久化 + 前端分页加载 | 4h | 待实现 | — |
| T4.5 | SSE 流式节点进度统一（PlotDesign + ChapterWriting） | 3h | 待实现 | writing-pipeline |
| T4.6 | 冷启动进度指示（骨架屏 + 进度条） | 3h | 待实现 | sidecar-lifecycle |
| T4.7 | 命令面板 Ctrl+K（模糊搜索 + 跳转） | 4h | 待实现 | — |
| T4.8 | 全局搜索（文档 + 章节 + 规划 + 角色） | 4h | 待实现 | — |

### Phase 5: 质量

| ID | 任务 | 粒度 | 状态 | 关联 Spec |
|----|------|------|------|-----------|
| T5.1 | 单元测试覆盖率 > 80% | 持续 | 进行中 | — |
| T5.2 | E2E 测试覆盖核心链路 | 6h | 待实现 | — |
| T5.3 | roundtrip 测试（导入→导出→导入→导出） | 3h | 待实现 | import-export-roundtrip |
| T5.4 | 术语红线扫描规则 9 组全覆盖 | 3h | 待实现 | term-redline-accuracy |
| T5.5 | 五维验证算法边界测试 | 4h | 待实现 | validation-algorithm |

---

## v0.8.0 任务（下个里程碑）

| ID | 任务 | 粒度 | 依赖 |
|----|------|------|------|
| T0.8.1 | 补齐所有 v0.6 未完成项 | — | v0.6 Phases |
| T0.8.2 | 题材包 4 预置（玄幻/都市/言情/基础）100% 可用 | 5h | genre_packs |
| T0.8.3 | CPMS 80+ 提示词节点全类别覆盖 + 变量模板语法 | 8h | — |
| T0.8.4 | AI 引擎 4 提供商（OpenAI/Anthropic/Gemini/Ark）接入/路由/降级全可用 | 6h | — |
| T0.8.5 | IDE 四区域布局（顶栏 + 左目录树 + 主区 + 右面板 + 底栏）全区域可用 | 8h | — |
| T0.8.6 | 目录树 7 层导航完整（总纲→分卷→角色→伏笔→章节→世界观→动线） | 6h | T1.1 |
| T0.8.7 | 一致性检查 API（跨阶段数据校验） | 6h | T4.1 |
| T0.8.8 | 端到端验收测试（完整创作链路） | 8h | v0.6 全部 |

---

## v1.0.0 任务（正式发布）

| ID | 任务 | 粒度 | 依赖 |
|----|------|------|------|
| T1.0.1 | 桌面壳 Windows/macOS/Linux 三平台构建与签名 | 8h | — |
| T1.0.2 | 进程生命周期（启动/健康/优雅退出/崩溃恢复）健壮性达标 | 6h | sidecar-lifecycle |
| T1.0.3 | 端口降级（8765→8766→8767） | 2h | T1.0.1 |
| T1.0.4 | 语义搜索性能达标（P95 ≤ 2s） | 4h | — |
| T1.0.5 | 19 个视图骨架全部可导航 | 4h | — |
| T1.0.6 | E2E 测试全覆盖核心链路 | 6h | T5.2 |
| T1.0.7 | 单元测试覆盖率 > 95% | 持续 | T5.1 |
| T1.0.8 | 安装包分发（官网 + GitHub Release） | 4h | T1.0.1 |

---

## v1.5.0 任务（体验提升）

| ID | 任务 | 粒度 | 依赖 |
|----|------|------|------|
| T1.5.1 | 概念注册表三层数据源 + author_seed 保护 | 8h | concept-registry |
| T1.5.2 | 审查可视化（雷达图 + 柱状图 + 热力图） | 5h | T3.3 |
| T1.5.3 | 命令面板 Ctrl+K 全功能 | 4h | T4.7 |
| T1.5.4 | 对话历史持久化 + 分页回溯 | 3h | T4.4 |
| T1.5.5 | 全局搜索跨模块并行 | 4h | T4.8 |

---

## v2.0.0 任务（生态扩展）

| ID | 任务 | 粒度 | 依赖 |
|----|------|------|------|
| T2.0.1 | 题材作者工作流（创作→提交→审核→上架→下载） | 12h | — |
| T2.0.2 | 多语言本地化（中文/英文） | 8h | — |
| T2.0.3 | 团队协作（包交换无冲突 + 云端同步冲突解决） | 16h | — |

---

## 业务规则实施清单

| 编号 | 规则 | 验证方式 | 负责 Spec |
|------|------|---------|-----------|
| BR-001 | manifest 配置契约不变 | roundtrip 测试 | import-export-roundtrip |
| BR-002 | 五维验证维度名不可改 | 常量测试 | validation-algorithm |
| BR-003 | 9 组术语红线规则改动需立项 | 代码审查门禁 | term-redline-accuracy |
| BR-004 | 单文件数据存储 | 架构合规检查 | — |
| BR-005 | DDD 四层不允许跨层依赖 | import 路径 lint | — |
| BR-006 | 所有 HTTP 走统一客户端 | 代码审查门禁 | — |
| BR-007 | 螺旋门禁 PASS 才进入下一阶段 | 门禁检查清单 | writing-pipeline |
| BR-008 | roundtrip 一致 | roundtrip 测试 | import-export-roundtrip |
| BR-009 | 5 轮修正超限 → 人工接管 | 配置 + 计数逻辑 | writing-pipeline |
| BR-010 | author_seed 不可被 AI 修改 | provenance 保护 | concept-registry |
| BR-011 | 人工审阅不可跳过 | 代码审查 + 功能测试 | writing-pipeline |
| BR-012 | 维度 key 创建后不可修改 | 后端守卫测试 | dimension-management |
| BR-013 | 题材逻辑走配置不走硬编码 | 代码审查门禁 | — |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v1.0 | 从 `prd.md` 与 `plan-v0.6-full-workflow.md` 聚合创建：5 版本迭代任务清单 |
