# 模块: 写作引擎 (engine)

> 域: engine | DDD 层: 核心域
> 关联: specs/writing-pipeline/spec.md | specs/tool-ecosystem/spec.md

---

## 职责

通过 LangGraph 多 Agent 管线驱动"总纲→分卷→章节"的全流程 AI 辅助写作，管理角色、伏笔、上下文组装和审查。

## 子模块

| 子模块 | 路径 | 状态 |
|--------|------|------|
| Supervisor | `engine/graph/supervisor.py` | ✅ |
| PlotDesignGraph | `engine/graph/plot_design_graph.py` | ✅ v0.3 |
| PlotDesign Nodes | `engine/graph/plot_design_nodes.py` | ✅ v0.3 |
| ChapterWritingGraph | `engine/graph/chapter_writing_graph.py` | ✅ v0.3 |
| ChapterWriting Nodes | `engine/graph/chapter_writing_nodes.py` | ✅ v0.3 |
| States | `engine/graph/states.py` | ✅ v0.3 |
| Subculture Importer | `engine/graph/subculture_importer.py` | ✅ v0.3 |
| Checkpoint | `engine/graph/checkpoint.py` | ✅ |
| Context Builder | `engine/context/` | ✅ v0.3 |
| CPMS | `infrastructure/ai/cpms/manager.py` | ✅ |
| LLM Providers | `infrastructure/ai/providers/` | ✅ |

## 数据表

| 表 | DDL | 状态 |
|----|-----|------|
| novels | `infrastructure/persistence/schema/writing.sql` | ✅ |
| chapters | 同上 | ✅ |
| beat_sheets | 同上 | ✅ |
| storylines | 同上 | ✅ |
| foreshadows | 同上 | ✅ |
| bibles | 同上 | ✅ |
| prompt_nodes | 同上 | ✅ |
| llm_configs | 同上 | ✅ |
| novel_snapshots | 同上 | ✅ |
| outlines | 同上 | ⚠️ v0.6 |
| volume_skeletons | 同上 | ⚠️ v0.6 |
| chapter_cast | 同上 | ⚠️ v0.6 |
| character_arcs | 同上 | ⚠️ v0.6 |
| character_trails | 同上 | ⚠️ v0.6 |
| chat_logs | 同上 | ⚠️ v0.6 |

## 前端视图

| 视图 | 路径 | 状态 |
|------|------|------|
| WritingWorkspaceView | `views/writing/WritingWorkspaceView.vue` | ⚠️ v0.6 |
| NovelManage | `views/writing/NovelManage.vue` | ⚠️ v0.6 加映射预览 |
| DesignOverview | `views/writing/DesignOverview.vue` | ⚠️ v0.6 |
| PlotDesign | `views/writing/PlotDesign.vue` | ⚠️ v0.6 |
| VolumeDesignView | `views/writing/VolumeDesignView.vue` | ⚠️ v0.6 |
| CastAssignView | `views/writing/CastAssignView.vue` | ⚠️ v0.6 |
| CastView | `views/writing/CastView.vue` | ⚠️ v0.6 |
| ForeshadowView | `views/writing/ForeshadowView.vue` | ⚠️ v0.6 |
| CharacterTrailView | `views/writing/CharacterTrailView.vue` | ❌ v0.6 待开发 |
| ChapterPlanView | `views/writing/ChapterPlanView.vue` | ⚠️ v0.6 |
| ChapterWrite | `views/writing/ChapterWrite.vue` | ✅ |
| ChapterRead | `views/writing/ChapterRead.vue` | ✅ |
| GlobalAuditView | `views/writing/GlobalAuditView.vue` | ✅ |
| PipelineStatus | `views/writing/PipelineStatus.vue` | ✅ |
| WorldBuilderView | `views/world-builder/WorldBuilderView.vue` | ⚠️ v0.6 |

## 管线流程

```
PlotDesignGraph (7 Agent SSE):
  START → 大纲规划师 → 故事线设计师 → 伏笔设计师
  → 并行[角色关系分析师 + 世界观校验师] → merge
  → 节拍分配器 → 人工审阅(interrupt) → END

ChapterWritingGraph (10 Agent + 审查循环):
  START → DOC SYNC GATE → 上下文构建器(T0-T3)
  → 并行[文风分析师 + 节拍规划师 + 伏笔推进器] → merge
  → 正文生成器(SSE) → 六维审查 → {pass→END | fail→修正→回审查}
```

## 关联

- 依赖 `subculture` 域提供 WorldImporter
- 依赖 `infrastructure/ai/cpms` 管理提示词
- 依赖 `infrastructure/ai/providers` 管理 LLM
- 引擎工具生态检查此域的产出
