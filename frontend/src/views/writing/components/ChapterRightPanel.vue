<template>
  <!-- 1. 章节信息 -->
  <div class="cw-right-section" v-if="activeChapter">
    <div class="cw-right-title">章节信息</div>
    <div class="cw-right-grid">
      <div class="cw-right-item"><span class="cw-right-label">章号</span><span class="cw-right-val">第 {{ activeChapter }} 章</span></div>
      <div class="cw-right-item"><span class="cw-right-label">标题</span><span class="cw-right-val">{{ currentChapter?.title || '未命名' }}</span></div>
      <div class="cw-right-item"><span class="cw-right-label">状态</span><span class="cw-right-val">{{ currentChapter?.status === 'completed' ? '已收稿' : '草稿' }}</span></div>
      <div class="cw-right-item"><span class="cw-right-label">字数</span><span class="cw-right-val">{{ fmtWords(currentDraft.length) }}</span></div>
      <div class="cw-right-item"><span class="cw-right-label">保存</span><span class="cw-right-val">{{ lastSavedTime || '未保存' }}</span></div>
    </div>
  </div>
  <div v-else class="cw-right-section"><n-empty description="选择章节" size="small" /></div>

  <!-- 2. 亚文化上下文 -->
  <div class="cw-right-section cw-context-doc" v-if="contextData">
    <div class="cw-ctx-doc-header">
      <span class="cw-ctx-doc-title"># 亚文化上下文</span>
      <n-button v-if="packageId" text size="tiny" @click="router.push('/packages/' + packageId)" class="cw-ctx-doc-link">
        查看包详情 &rarr;
      </n-button>
    </div>
    <div class="cw-ctx-doc-block" v-if="contextData.taboos?.length">
      <div class="cw-ctx-doc-heading">## 宪法规约 <span class="cw-ctx-doc-count">({{ contextData.taboos.length }} 条)</span></div>
      <div class="cw-ctx-doc-list">
        <div v-for="(t, i) in contextData.taboos.slice(0, showAllTaboos ? contextData.taboos.length : 5)" :key="i" class="cw-ctx-doc-item">
          <span class="cw-ctx-doc-num">{{ (i as number) + 1 }}.</span>
          <span class="cw-ctx-doc-text">{{ t }}</span>
        </div>
      </div>
      <n-button v-if="contextData.taboos.length > 5" text size="tiny" @click="$emit('update:showAllTaboos', !showAllTaboos)" class="cw-ctx-doc-expand">
        {{ showAllTaboos ? '收起' : `展开全部 ${contextData.taboos.length} 条` }}
      </n-button>
    </div>
    <div class="cw-ctx-doc-block" v-if="contextData.style_convention && Object.keys(contextData.style_convention).length">
      <div class="cw-ctx-doc-heading">## 文风公约 <span class="cw-ctx-doc-count">({{ Object.keys(contextData.style_convention).length }} 项)</span></div>
      <div class="cw-ctx-doc-kv-list">
        <div v-for="(v, k) in contextData.style_convention" :key="k" class="cw-ctx-doc-kv-item">
          <span class="cw-ctx-doc-kv-key">{{ k }}</span>
          <span class="cw-ctx-doc-kv-colon">:</span>
          <span class="cw-ctx-doc-kv-val">{{ v }}</span>
        </div>
      </div>
    </div>
    <div class="cw-ctx-doc-block" v-if="contextData.world_info && Object.keys(contextData.world_info).length">
      <div class="cw-ctx-doc-heading">## 世界观维度 <span class="cw-ctx-doc-count">({{ Object.keys(contextData.world_info).length }} 类)</span></div>
      <div class="cw-ctx-doc-tags">
        <span v-for="(docs, dim) in contextData.world_info" :key="dim" class="cw-ctx-doc-tag">
          {{ dim }} <em>({{ (docs as any[]).length }})</em>
        </span>
      </div>
    </div>
    <div v-if="!contextData.taboos?.length && !Object.keys(contextData.style_convention || {}).length && !Object.keys(contextData.world_info || {}).length" class="cw-ctx-doc-empty">
      暂无亚文化数据，请先导入亚文化包并创建书目
    </div>
  </div>

  <!-- 3. 评估面板 -->
  <n-collapse v-if="activeChapter" :default-expanded-names="[]" class="cw-assessment-group">
    <n-collapse-item name="assessment" title="写作评估">
      <template #header>
        <span style="font-size:12px;font-weight:600">写作评估</span>
      </template>
      <div class="cw-assess-block">
        <div class="cw-assess-label">武戏评分</div>
        <n-button v-if="!combatScoreResult" size="tiny" @click="$emit('runCombatScore')" :loading="combatScoreLoading" quaternary block>评估武戏</n-button>
        <div v-else class="cw-score-result">
          <n-tag size="tiny" :bordered="false" :type="combatScoreResult.grade==='卓越'||combatScoreResult.grade==='优秀'?'success':combatScoreResult.grade==='合格'?'warning':'error'" round>{{ combatScoreResult.grade }}</n-tag>
          <span class="cw-score-num">{{ combatScoreResult.overall_score }}</span>
          <n-progress v-for="(v, k) in combatScoreResult.dimensions" :key="k" :percentage="v.score" :height="14" :color="v.score>=70?'#18a058':v.score>=50?'#f0a020':'#d03050'" style="margin-top:4px">
            <span style="font-size:10px">{{ v.label }} {{ v.score }}</span>
          </n-progress>
        </div>
      </div>
      <div class="cw-assess-block">
        <div class="cw-assess-label">文戏温度</div>
        <n-button v-if="!dramaScoreResult" size="tiny" @click="$emit('runDramaScore')" :loading="dramaScoreLoading" quaternary block>评估文戏</n-button>
        <div v-else class="cw-score-result">
          <n-tag size="tiny" :bordered="false" :type="dramaScoreResult.temperature>=55?'success':dramaScoreResult.temperature>=40?'warning':'error'" round>{{ dramaScoreResult.temperature_band }}</n-tag>
          <span class="cw-score-num">{{ dramaScoreResult.temperature }}&deg;</span>
          <div v-for="(v, k) in dramaScoreResult.dimensions" :key="k" class="cw-drama-dim">
            <span class="cw-drama-dim-label">{{ v.label }}</span>
            <n-progress :percentage="Math.min(100, v.score)" :height="10" :color="v.score>=70?'#18a058':v.score>=50?'#f0a020':'#d03050'" style="flex:1" />
          </div>
        </div>
      </div>
      <div class="cw-assess-block">
        <div class="cw-assess-label">主题一致性</div>
        <n-button v-if="!themeCheckResult" size="tiny" @click="$emit('runThemeCheck')" :loading="themeCheckLoading" quaternary block>检查主题</n-button>
        <div v-else class="cw-score-result">
          <n-tag size="tiny" :bordered="false" :type="themeCheckResult.gate==='PASS'?'success':'error'" round>{{ themeCheckResult.gate }}</n-tag>
          <span class="cw-score-num">{{ themeCheckResult.final_score }}</span>
          <div v-for="(v, k) in themeCheckResult.signals" :key="k" class="cw-theme-signal">
            <span class="cw-theme-signal-name">{{ k }}</span>
            <span class="cw-theme-signal-val">{{ v.flag }}</span>
          </div>
          <div v-if="themeCheckResult.deviations?.length" class="cw-theme-deviations">
            <n-text type="error" style="font-size:10px;font-weight:600">偏离 (扣{{ themeCheckResult.deviation_penalty }}分)</n-text>
            <n-tag v-for="d in themeCheckResult.deviations" :key="d.type" size="tiny" type="error" :bordered="false" round>{{ d.type }} x{{ d.count }}</n-tag>
          </div>
        </div>
      </div>
    </n-collapse-item>
  </n-collapse>

  <!-- 4. 审查结果 -->
  <n-collapse v-if="latestReview" :default-expanded-names="[]" class="cw-review-group">
    <n-collapse-item name="review">
      <template #header>
        <span style="font-size:12px;font-weight:600">审查结果</span>
        <n-tag size="tiny" :bordered="false" :type="latestReview.passed?'success':'warning'" round style="margin-left:8px">{{ latestReview.passed ? 'PASS' : 'FAIL' }}</n-tag>
        <span style="font-size:11px;color:var(--shuxia-text-muted);margin-left:4px">总分 {{ latestReview.overall_score }}</span>
      </template>
      <p class="cw-review-critique" v-if="latestReview.critique">{{ latestReview.critique }}</p>
      <n-collapse v-if="latestReview.dimensions" :default-expanded-names="reviewFailedDims" class="cw-review-dims">
        <n-collapse-item v-for="(score, dim) in latestReview.dimensions" :key="dim" :name="dim">
          <template #header>
            <span class="cw-dim-name">{{ dimLabels[dim] || dim }}</span>
            <n-tag size="tiny" :bordered="false" :type="score>=70?'success':score>=50?'warning':'error'" round style="margin-left:auto">{{ score }}</n-tag>
          </template>
          <div v-if="latestReview.sub_factors && latestReview.sub_factors[dim]" class="cw-subfactors">
            <div v-for="sf in latestReview.sub_factors[dim]" :key="sf.name" class="cw-subfactor" :class="{ fail: !sf.pass }">
              <span class="cw-sf-name">{{ sf.name }}</span>
              <span class="cw-sf-score">{{ sf.score }}<span class="cw-sf-threshold">/{{ sf.threshold || 70 }}</span></span>
            </div>
          </div>
          <div v-else class="cw-subfactors-empty">
            <n-text depth="3" style="font-size:11px">暂无子因子数据</n-text>
          </div>
        </n-collapse-item>
      </n-collapse>
      <div v-if="latestReview.failed_dimensions?.length" class="cw-failed-dims">
        <n-text type="error" style="font-size:11px; font-weight:600">失效维度：</n-text>
        <n-space :size="4" :wrap="true">
          <n-tag v-for="fd in latestReview.failed_dimensions" :key="fd" size="tiny" type="error" :bordered="false" round>{{ dimLabels[fd] || fd }}</n-tag>
        </n-space>
      </div>
    </n-collapse-item>
  </n-collapse>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import {
  NButton, NTag, NCollapse, NCollapseItem, NText, NSpace, NProgress, NEmpty,
} from 'naive-ui'

const router = useRouter()

interface Props {
  novelId: string
  packageId: string
  activeChapter: number | null
  currentChapter: any
  currentDraft: string
  lastSavedTime: string
  contextData: any
  showAllTaboos: boolean
  combatScoreResult: any
  combatScoreLoading: boolean
  dramaScoreResult: any
  dramaScoreLoading: boolean
  themeCheckResult: any
  themeCheckLoading: boolean
  latestReview: any
  dimLabels: Record<string, string>
  reviewFailedDims: string[]
}

defineProps<Props>()

defineEmits<{
  'update:showAllTaboos': [value: boolean]
  runCombatScore: []
  runDramaScore: []
  runThemeCheck: []
}>()

function fmtWords(n: number): string {
  if (!n) return '0'
  if (n >= 10000) return (n / 10000).toFixed(1) + 'w'
  if (n >= 1000) return (n / 1000).toFixed(1) + 'k'
  return String(n)
}
</script>

<style scoped>
/* ── Right Panel Sections ── */
.cw-right-section { background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); padding: 10px 12px; }
.cw-right-title { font-size: 11px; font-weight: 600; margin-bottom: 6px; color: var(--shuxia-text-primary); }
.cw-right-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
.cw-right-item { display: flex; flex-direction: column; gap: 1px; }
.cw-right-label { font-size: 10px; color: var(--shuxia-text-muted); }
.cw-right-val { font-size: 11px; color: var(--shuxia-text-primary); font-weight: 500; }
.cw-review-header { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.cw-review-score { font-size: 12px; font-weight: 600; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); }
.cw-review-critique { font-size: 11px; line-height: 1.5; color: var(--shuxia-text-secondary); margin: 6px 0; }
.cw-review-dims { margin-top: 6px; font-size: 12px; }
.cw-review-dims :deep(.n-collapse-item__header) { padding: 6px 8px; font-size: 12px; }
.cw-dim-name { font-weight: 500; }
.cw-subfactors { padding: 4px 0; }
.cw-subfactor { display: flex; align-items: center; gap: 6px; padding: 3px 8px; font-size: 11px; border-radius: 3px; }
.cw-subfactor.fail { background: var(--shuxia-danger-soft); }
.cw-sf-name { flex: 1; color: var(--shuxia-text-secondary); }
.cw-sf-score { font-family: var(--shuxia-font-mono); font-weight: 600; color: var(--shuxia-accent); }
.cw-sf-threshold { font-weight: 400; color: var(--shuxia-text-muted); font-size: 10px; }
.cw-sf-hint { cursor: help; color: var(--shuxia-warning); font-weight: 700; font-size: 11px; margin-left: 2px; }
.cw-subfactors-empty { padding: 4px 8px; }
.cw-failed-dims { margin-top: 8px; padding: 6px 8px; background: var(--shuxia-danger-soft); border-radius: var(--shuxia-radius-sm); }

/* ── Context Panel ── */
.cw-context-doc { padding: 14px 16px !important; }
.cw-ctx-doc-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.cw-ctx-doc-title { font-family: var(--shuxia-font-mono); font-size: 13px; font-weight: 700; color: var(--shuxia-accent); }
.cw-ctx-doc-link { font-size: 11px !important; }
.cw-ctx-doc-block { margin-top: 12px; padding: 8px 10px; background: var(--shuxia-bg-base); border-radius: var(--shuxia-radius-sm); border: 1px solid var(--shuxia-divider); }
.cw-ctx-doc-block:first-of-type { margin-top: 0; }
.cw-ctx-doc-heading { font-family: var(--shuxia-font-mono); font-size: 11px; font-weight: 700; color: var(--shuxia-accent); margin-bottom: 6px; }
.cw-ctx-doc-count { font-weight: 400; color: var(--shuxia-text-muted); font-family: var(--shuxia-font-mono); }
.cw-ctx-doc-list { display: flex; flex-direction: column; gap: 4px; }
.cw-ctx-doc-item { display: flex; align-items: baseline; gap: 5px; font-size: 11px; line-height: 1.55; }
.cw-ctx-doc-num { font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); font-size: 10px; min-width: 20px; flex-shrink: 0; text-align: right; }
.cw-ctx-doc-text { color: var(--shuxia-text-primary); }
.cw-ctx-doc-expand { margin-top: 6px; font-size: 11px !important; padding: 2px 6px; }
.cw-ctx-doc-kv-list { display: flex; flex-direction: column; gap: 3px; }
.cw-ctx-doc-kv-item { display: flex; gap: 4px; font-size: 11px; line-height: 1.5; }
.cw-ctx-doc-kv-key { color: var(--shuxia-accent); font-weight: 600; font-family: var(--shuxia-font-mono); font-size: 10px; white-space: nowrap; }
.cw-ctx-doc-kv-colon { color: var(--shuxia-text-muted); }
.cw-ctx-doc-kv-val { color: var(--shuxia-text-secondary); }
.cw-ctx-doc-tags { display: flex; flex-wrap: wrap; gap: 4px; }
.cw-ctx-doc-tag { font-size: 10px; padding: 2px 8px; border-radius: 10px; background: var(--shuxia-accent-soft); color: var(--shuxia-accent); border: 1px solid var(--shuxia-accent-border, rgba(24,160,88,0.2)); font-family: var(--shuxia-font-mono); }
.cw-ctx-doc-tag em { font-weight: 400; color: var(--shuxia-text-muted); font-style: normal; font-size: 9px; }
.cw-ctx-doc-empty { font-size: 11px; color: var(--shuxia-text-muted); padding: 8px 0; text-align: center; }

/* ── Collapse Groups ── */
.cw-assessment-group,
.cw-review-group {
  background: var(--shuxia-bg-surface);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  overflow: hidden;
  font-size: 11px;
}
.cw-assessment-group :deep(.n-collapse-item__header),
.cw-review-group :deep(.n-collapse-item__header) {
  padding: 8px 12px;
  font-size: 12px;
}
.cw-assessment-group :deep(.n-collapse-item__content-inner),
.cw-review-group :deep(.n-collapse-item__content-inner) {
  padding: 0 12px 10px;
}
.cw-assess-block { margin-bottom: 10px; }
.cw-assess-block:last-child { margin-bottom: 0; }
.cw-assess-label { font-size: 10px; font-weight: 600; color: var(--shuxia-text-muted); text-transform: uppercase; margin-bottom: 4px; }

/* ── Score Panels ── */
.cw-score-result { margin-top: 4px; }
.cw-score-num { font-size: 14px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); margin-left: 6px; }
.cw-drama-dim { display: flex; align-items: center; gap: 4px; margin-top: 3px; }
.cw-drama-dim-label { font-size: 10px; color: var(--shuxia-text-muted); width: 48px; flex-shrink: 0; }
.cw-theme-signal { display: flex; align-items: center; gap: 4px; padding: 2px 0; font-size: 10px; }
.cw-theme-signal-name { font-family: var(--shuxia-font-mono); color: var(--shuxia-text-secondary); width: 80px; }
.cw-theme-signal-val { color: var(--shuxia-text-primary); }
.cw-theme-deviations { margin-top: 4px; display: flex; flex-wrap: wrap; gap: 2px; align-items: center; }
</style>
