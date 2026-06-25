# Tasks: 小说管理

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：小说 CRUD 后端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| N1.1 | 🔴RED 测试: novels 表 CRUD 全生命周期 | 2h | 🔴 | 创建/列表/详情/更新/删除 + 级联删除验证 |
| N1.2 | 🔴RED 测试: 创建时校验 subculture_package_id 存在性 | 1h | 🔴 | 不存在返回 422 |
| N1.3 | 🟢GREEN 实现: novels CRUD 路由 | 3h | 🟢 | POST/GET/GET:id/PUT/DELETE + 外键校验 |
| N1.4 | 🟢GREEN 实现: 创建时自动导入亚文化包元数据 | 2h | 🟢 | taboos/style_convention/characters/world_info 导入 |

### 阶段二：三步创建表单前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| N2.1 | 🟢GREEN 实现: NovelCreateWizard 三步弹窗骨架 | 3h | 🟢 | Step 1-3 切换 + 摘要面板 |
| N2.2 | 🟢GREEN 实现: Step 1 题材包选择联动 | 2h | 🟢 | 调用 genre-packs API + 摘要展示 |
| N2.3 | 🟢GREEN 实现: Step 2 亚文化包选择 + 映射预览 | 3h | 🟢 | 调用 /packages/{id}/preview + 六类映射展示 |
| N2.4 | 🟢GREEN 实现: Step 3 标题填写 + 提交 | 1h | 🟢 | 校验 title 非空 + 创建 API 调用 |

### 阶段三：小说管理前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| N3.1 | 🟢GREEN 实现: NovelManage 列表视图 | 2h | 🟢 | 卡片网格 + 新建按钮 |
| N3.2 | 🟢GREEN 实现: NovelSettings 设置面板 | 2h | 🟢 | 标题编辑 + 状态切换 + 删除确认 |
| N3.3 | 🟢GREEN 实现: 小说切换器（TopBar） | 2h | 🟢 | 下拉切换当前小说 + Pinia store 更新 |

---

## 依赖顺序

```
N1.1 → N1.2 → N1.3 → N1.4
                        ↓
                  N2.1 → N2.2 → N2.3 → N2.4
                                          ↓
                                    N3.1 → N3.2 → N3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
