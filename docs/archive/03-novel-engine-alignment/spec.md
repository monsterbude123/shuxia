# Spec: 菜单重构 + 文档系统对齐 skill-novel-engine 工作习惯

> **版本**: 0.1.0
> **状态**: implemented
> **创建**: 2026-06-24
> **最后更新**: 2026-06-24

---

## 1. 背景与目标

### 1.1 背景

当前系统存在两个核心偏差：

1. **菜单组织按技术功能分而非创作流水线分**。全局菜单 `首页 → 导入 → 写作 → 亚文化包 → 设置` 是通用后台管理风格，不符合 `docs/refs/skill-novel-engine` 定义的 P0-P4 五阶段创作流水线（沙盒定义 → 骨架搭建 → 剧情编织 → 细节降噪 → 全局润色）。

2. **`docs/refs/skill-novel-engine` 仅作参考资料存在**，未被工程化集成。门禁协议（PASS/CONDITIONAL/FAIL）、Agent 切换协议、工作流文档（P0-P4 + W_*）、涟漪引擎/枚举引擎脚本均未在实际系统中落地。

Vision Audit 证明：菜单截图（`frontend/debug/image-1.png`）主区域空白，缺少引导和阶段进度可视化。

### 1.2 目标

| 编号 | 目标 | 量化标准 |
|------|------|---------|
| G-01 | 全局菜单按 P0-P4 创作流水线重组 | 用户从首页到任意创作阶段 ≤ 2 次点击 |
| G-02 | 工作台侧边栏树与 P0-P4 阶段对应 | SidebarTree 分组名体现阶段名 |
| G-03 | 门禁状态在 UI 中可视化 | 每个阶段节点展示 PASS/CONDITIONAL/FAIL 徽章 |
| G-04 | 生成 P0-P4 工作流文档 | `docs/workflows/` 目录含 5 个阶段 + W_ONBOARD 文档 |
| G-05 | 文档系统消除差距 | 所有差距项（见前次审计 §三）生成为文档骨架 |

### 1.3 Non-Goals

- ❌ 不修改后端 API 结构（本次仅动前端菜单 + 补文档）
- ❌ 不实现涟漪/枚举引擎脚本的完整后端集成（那是独立 Spec）
- ❌ 不改变现有路由路径（向后兼容）
- ❌ 不新增数据库表

---

## 2. 范围定义

### 2.1 In Scope

- 重构 `App.vue` 中全局菜单为 P0-P4 阶段分组
- 重构 `SidebarTree.vue` 中树分组标签为创作阶段名
- 每个阶段节点显示门禁状态徽章（PASS/CONDITIONAL/FAIL）
- 生成 `docs/workflows/` 目录，含 6 个阶段工作流文档
- 从 `docs/refs/skill-novel-engine` 提取关键文档索引到 `docs/workflows/README.md`

### 2.2 Out of Scope

- 后端 API 新增/修改
- 涟漪引擎/枚举引擎的 code 实现
- 新 E2E 测试（现有测试维持通过即可）
- design-system 页面设计文档更新

---

## 3. 用户故事

### 3.1 角色: 创作者（作者）

- 作为创作者，当我打开书侠时，我希望菜单按"我的创作阶段"组织，以便我知道下一步该做什么。
- 作为创作者，当我完成沙盒定义后，我希望看到门禁状态变为 PASS，以便我有信心进入骨架搭建。
- 作为创作者，当我在某个阶段卡住时，我希望点击对应阶段能看到工作流指南。

### 3.2 角色: 开发者

- 作为开发者，我希望菜单结构从统一的配置源生成，以便修改菜单不需要同时改 App.vue 和 SidebarTree.vue。
- 作为开发者，我希望 `docs/workflows/` 与 `docs/refs/skill-novel-engine/workflows/` 的约定对齐。

---

## 4. 业务规则

| 编号 | 规则 | 优先级 | 来源 |
|------|------|--------|------|
| BR-01 | 菜单项必须按创作阶段顺序排列：P0→P1→P2→P3→P4 | P0 | skill-novel-engine |
| BR-02 | 阶段不可跳过，下一阶段门禁未通过时显示锁定/待完成状态 | P1 | skill-novel-engine gate_protocol |
| BR-03 | 门禁三级制：PASS(>=85) / CONDITIONAL(60-84) / FAIL(<60) | P0 | skill-novel-engine gate_protocol |
| BR-04 | 全局菜单最多两级深度 | P1 | UX |

---

## 5. 接口（菜单配置）

```typescript
// 全局菜单配置（从当前硬编码提取为类型）
interface MenuConfig {
  phase: 'P0' | 'P1' | 'P2' | 'P3' | 'P4';
  label: string;        // 阶段中文名
  icon: string;         // lucide 图标名
  route: string;        // Vue Router path
  gateStatus: 'PASS' | 'CONDITIONAL' | 'FAIL' | 'LOCKED';
  children?: MenuConfig[];
}

// 期望的全局菜单结构
const MENU_PIPELINE: MenuConfig[] = [
  { phase: 'P0', label: '沙盒定义', icon: 'Globe', route: '/writing/:novelId/overview', gateStatus: 'CONDITIONAL',
    children: [
      { phase: 'P0', label: '世界观', icon: 'Globe', route: '/writing/:novelId/overview' },
      { phase: 'P0', label: '宪法公理', icon: 'ScrollText', route: '/writing/:novelId/overview' },
      { phase: 'P0', label: '角色种子', icon: 'Users', route: '/writing/:novelId/cast' },
    ]
  },
  { phase: 'P1', label: '骨架搭建', icon: 'GitBranch', route: '/writing/design/:novelId', gateStatus: 'LOCKED',
    children: [
      { phase: 'P1', label: '大纲编辑', icon: 'ScrollText', route: '/writing/design/:novelId' },
      { phase: 'P1', label: '分卷管理', icon: 'Library', route: '/writing/:novelId/volume/:n' },
      { phase: 'P1', label: '伏笔播种', icon: 'Target', route: '/writing/:novelId/foreshadows' },
    ]
  },
  { phase: 'P2', label: '剧情编织', icon: 'Columns3', route: '/writing/:novelId/chapter/:n/plan', gateStatus: 'LOCKED',
    children: [
      { phase: 'P2', label: '章节规划', icon: 'Columns3', route: '/writing/:novelId/chapter/:n/plan' },
      { phase: 'P2', label: '可能性枚举', icon: 'Network', route: '/writing/:novelId/chapter/:n/plan' },
    ]
  },
  { phase: 'P3', label: '细节降噪', icon: 'Edit', route: '/writing/chapter/:novelId', gateStatus: 'LOCKED',
    children: [
      { phase: 'P3', label: '章节写作', icon: 'Edit', route: '/writing/chapter/:novelId' },
      { phase: 'P3', label: '场景分镜', icon: 'Monitor', route: '/writing/:novelId/chapter/:n/plan' },
    ]
  },
  { phase: 'P4', label: '全局润色', icon: 'CheckCircle', route: '/writing/:novelId/audit', gateStatus: 'LOCKED',
    children: [
      { phase: 'P4', label: '伏笔回收', icon: 'Target', route: '/writing/:novelId/foreshadows' },
      { phase: 'P4', label: '节奏审查', icon: 'Activity', route: '/writing/:novelId/audit' },
      { phase: 'P4', label: '六维评估', icon: 'BarChart3', route: '/writing/:novelId/audit' },
    ]
  },
];

// 应保留的原始顶级项（不属于流水线）
const MENU_EXTRA = [
  { label: '亚文化包', icon: 'Package', route: '/writing/packages' },
  { label: '设置', icon: 'Settings', route: '/settings' },
];
```

---

## 6. 文档产物

| 文件 | 内容 | 状态 |
|------|------|------|
| `docs/workflows/README.md` | 工作流总览 + 文档索引 | 新建 |
| `docs/workflows/P0_沙盒定义.md` | 沙盒定义阶段指南 | 新建 |
| `docs/workflows/P1_骨架搭建.md` | 骨架搭建阶段指南 | 新建 |
| `docs/workflows/P2_剧情编织.md` | 剧情编织阶段指南 | 新建 |
| `docs/workflows/P3_细节降噪.md` | 细节降噪阶段指南 | 新建 |
| `docs/workflows/P4_全局润色.md` | 全局润色阶段指南 | 新建 |
| `docs/workflows/W_ONBOARD_新会话接入.md` | 新会话接入协议 | 新建 |

---

## 7. 验收标准

### 7.1 功能验收

- [ ] 全局菜单项按 P0→P1→P2→P3→P4 顺序排列，有阶段标签
- [ ] 每个阶段节点显示门禁状态（PASS=绿勾 / CONDITIONAL=黄感叹 / FAIL=红叉 / LOCKED=灰锁）
- [ ] 未选择作品时菜单仍可正常展示，点击阶段跳转到选书页面
- [ ] SidebarTree 分组标签包含阶段名（如"P0·世界观"、"P1·分卷"）
- [ ] `docs/workflows/` 目录存在，含 6 个阶段文档 + README
- [ ] 现有 28 条路由全部保持可用

### 7.2 非功能验收

- [ ] 类型检查通过（`npm run typecheck`）
- [ ] Lint 通过（`npm run lint`）
- [ ] 现有 E2E 测试无回归

---

## 8. 技术约束

| 维度 | 约束 | 理由 |
|------|------|------|
| 技术栈 | Vue 3 + Naive UI + TypeScript | 项目锁定 |
| 菜单组件 | n-menu (Naive UI) | 项目已用 |
| 图标库 | lucide-vue-next | 项目已用 |
| 路由兼容 | 不改变现有路由 path | 向后兼容 |
| 文档格式 | Markdown | 项目约定 |

---

## 9. 变更记录

| 日期 | 版本 | 变更 | 作者 |
|------|------|------|------|
| 2026-06-24 | 0.1.0 | 初始草稿 | AI Agent |
