# Tasks: 概念注册表与术语红线系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：概念注册表 YAML 引擎

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| C1.1 | 🔴RED 概念 CRUD + 校验测试 | `tests/test_concepts.py` | 🔴 | CRUD + validate 端点全覆盖 |
| C1.2 | 🟢GREEN ConceptRegistry 服务类 | `backend/subculture/services/concept_registry.py` | 🟢 | YAML 加载/保存/校验 |
| C1.3 | 🟢GREEN 概念 CRUD 路由 | `backend/subculture/routers/concepts.py` | 🟢 | GET/POST/PUT/DELETE /concepts |
| C1.4 | 🟢GREEN 概念校验端点 | `backend/subculture/routers/concepts.py` | 🟢 | orphan/duplicate/broken_ref/alias_conflict |
| C1.5 | 🟢GREEN author_seed 不可修改保护 | `backend/subculture/routers/concepts.py` | 🟢 | provenance=author_seed 拒绝 AI 修改 |

### 阶段二：术语红线三层数据源

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| C2.1 | 🔴RED term_scanner 模块测试 | `tests/test_term_scanner.py` | 🔴 | 100 条标注测试集 |
| C2.2 | 🟢GREEN TermScanner 独立模块 | `backend/subculture/services/term_scanner.py` | 🟢 | 三层数据源扫描 |
| C2.3 | 🟢GREEN 违规分拣规则 (R1-R4) | `backend/subculture/services/term_scanner.py` | 🟢 | 引号豁免/代码块豁免/别名匹配/正则匹配 |
| C2.4 | 🟢GREEN 白名单机制 (skf.yaml) | `backend/subculture/services/term_scanner.py` | 🟢 | whitelist_terms + exclude |
| C2.5 | 🟢GREEN validation_service 重构引用 term_scanner | `backend/subculture/services/validation_service.py` | 🟢 | 解耦，组合调用 |

### 阶段三：概念间依赖图

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| C3.1 | 🔴RED 依赖图构建测试 | `tests/test_concept_graph.py` | 🔴 | related 字段 → 图结构 |
| C3.2 | 🟢GREEN 概念依赖图服务 | `backend/subculture/services/concept_graph.py` | 🟢 | related 遍历 + 递归查询 |
| C3.3 | 🟢GREEN 涟漪传播集成 | `backend/subculture/services/concept_graph.py` | 🟢 | 四层分层 + 严重度 |

### 阶段四：前端

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| C4.1 | 🟢GREEN ConceptRegistryPanel 组件 | `frontend/src/components/package/ConceptRegistryPanel.vue` | 🟢 | 可搜索表格 + 展开卡片 + 创建/编辑对话框 |
| C4.2 | 🟢GREEN TermRedlinePanel 组件 | `frontend/src/components/package/TermRedlinePanel.vue` | 🟢 | 扫描触发 + 违规分组 + 上下文高亮 |

---

## 依赖顺序

```
C1.1 → C1.2 → C1.3 → C1.4 → C1.5
                              ↓
C2.1 → C2.2 → C2.3 → C2.4 → C2.5
                              ↓
          C3.1 → C3.2 → C3.3
                    ↓
              C4.1 → C4.2
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
