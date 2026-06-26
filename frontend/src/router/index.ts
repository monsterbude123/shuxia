import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: () => import('../views/HomeView.vue') },
    { path: '/packages/:id', name: 'package-detail', component: () => import('../views/PackageDetailView.vue') },
    { path: '/packages/:id/docs/:docId', name: 'doc-viewer', component: () => import('../views/DocViewerView.vue') },
    { path: '/packages/:id/graph', name: 'graph', component: () => import('../views/GraphView.vue') },
    { path: '/packages/:id/concepts', name: 'concept-registry', component: () => import('../views/ConceptRegistryView.vue') },
    { path: '/import', name: 'import', component: () => import('../views/ImportView.vue') },
    { path: '/settings', name: 'settings', component: () => import('../views/SettingsView.vue') },
    { path: '/settings/rules', name: 'rule-manager', component: () => import('../views/settings/RuleManager.vue') },
    { path: '/settings/skills', name: 'skill-manager', component: () => import('../views/settings/SkillManager.vue') },
    { path: '/settings/models', name: 'model-settings', component: () => import('@/views/settings/ModelSettings.vue') },
    { path: '/subculture-library', name: 'subculture-library', component: () => import('../views/subculture/SubcultureLibrary.vue') },

    // 世界构建器
    { path: '/world-builder', name: 'world-builder', component: () => import('../views/world-builder/WorldBuilderView.vue') },

    // 写作模块 — 静态路由（优先注册，避免被 /writing/:novelId 误匹配）
    { path: '/writing/novels', name: 'novels', component: () => import('../views/writing/NovelManage.vue') },
    { path: '/writing/packages', name: 'writing-packages', component: () => import('../views/writing/PackageStructure.vue') },
    { path: '/writing/pipeline', name: 'pipeline', component: () => import('../views/writing/PipelineStatus.vue') },
    { path: '/writing/design/:novelId', name: 'plot-design', component: () => import('../views/writing/PlotDesign.vue') },
    { path: '/writing/chapter/:novelId', name: 'chapter-write', component: () => import('../views/writing/ChapterWrite.vue') },

    // 写作模块 — 动态工作台（双模式）
    { path: '/writing/:novelId/home', name: 'writing-home', component: () => import('../views/writing/WritingWorkspaceView.vue') },
    { path: '/writing/:novelId', name: 'writing-workspace', component: () => import('../views/workbench/DynamicWorkbenchRouter.vue') },
    { path: '/writing/:novelId/volume/:n', name: 'volume-design', component: () => import('../views/writing/VolumeDesignView.vue') },
    { path: '/writing/:novelId/volume/:n/cast', name: 'cast-assign', component: () => import('../views/writing/CastAssignView.vue') },
    { path: '/writing/:novelId/trails', name: 'character-trails', component: () => import('../views/writing/CharacterTrailView.vue') },
    { path: '/writing/:novelId/chapter/:n/plan', name: 'chapter-plan', component: () => import('../views/writing/ChapterPlanView.vue') },
    { path: '/writing/:novelId/cast', name: 'cast', component: () => import('../views/writing/CastView.vue') },
    { path: '/writing/:novelId/foreshadows', name: 'foreshadows', component: () => import('../views/writing/ForeshadowView.vue') },
    { path: '/writing/:novelId/overview', name: 'design-overview', component: () => import('../views/writing/DesignOverview.vue') },
    { path: '/writing/:novelId/chapter/:chapterNum', name: 'chapter-read', component: () => import('../views/writing/ChapterRead.vue') },
    { path: '/writing/:novelId/audit', name: 'global-audit', component: () => import('../views/writing/GlobalAuditView.vue') },

    // IDE 工作台 — 统一版 (v0.4, spec: ide-workbench-trae-unified)
    { path: '/workbench-unified', name: 'workbench-unified', component: () => import('../views/workbench/ExpertModeDirect.vue') },

    // IDE 工作台别名（用于开发调试）
    { path: '/workbench', redirect: '/writing/novels' },
    { path: '/workbench/:novelId', redirect: (to) => `/writing/${to.params.novelId}` },
  ],
})

// ── 路由守卫: 强制所有写作子视图从 route.params.novelId 单一来源获取 novelId ──
// 缺失 novelId 的子路由(除 novels 管理页外)统一重定向到书目管理页
// ponytail: 守卫保持最小，仅做 novelId 兜底；触发条件: 接入统一导航 context 时升级
const NOVELID_REQUIRED_PREFIXES = [
  '/writing/design/',
  '/writing/chapter/',
  '/writing/cast/',
  '/writing/foreshadows/',
  '/writing/overview/',
  '/writing/pipeline/',
]
router.beforeEach((to) => {
  if (to.path.startsWith('/writing') && to.path !== '/writing/novels') {
    const hasNovelId = !!to.params.novelId
    if (!hasNovelId) {
      const matchedPrefix = NOVELID_REQUIRED_PREFIXES.find((p) => to.path.startsWith(p))
      if (matchedPrefix) return { path: '/writing/novels' }
    }
  }
  return true
})

export default router
