<template>
  <n-card size="small" class="wf-card">
    <template #header>
      <n-space align="center" :size="6">
        <n-icon :size="16" color="var(--shuxia-warning)"><Swords /></n-icon>
        <span class="wf-title">赢面评估</span>
        <n-tag :type="scoreTag" size="small" :bordered="false" round>{{ scoreLabel }}</n-tag>
      </n-space>
    </template>
    <div class="wf-layout">
      <div class="wf-col">
        <n-text depth="2" class="wf-col-title">主角侧因子</n-text>
        <div v-for="f in heroFactors" :key="f.key" class="wf-slider-row">
          <span class="wf-slider-label">{{ f.label }}</span>
          <n-slider v-model:value="hero[f.key]" :min="0" :max="10" :step="1" :marks="{ 0: '0', 5: '5', 10: '10' }" />
        </div>
      </div>
      <div class="wf-col">
        <n-text depth="2" class="wf-col-title">敌人侧因子</n-text>
        <div v-for="f in enemyFactors" :key="f.key" class="wf-slider-row">
          <span class="wf-slider-label">{{ f.label }}</span>
          <n-slider v-model:value="enemy[f.key]" :min="0" :max="10" :step="1" :marks="{ 0: '0', 5: '5', 10: '10' }" />
        </div>
      </div>
    </div>
    <n-divider style="margin:8px 0" />
    <n-space justify="space-between" align="center">
      <n-text depth="3" style="font-size:11px">环境侧: 灵压 {{ env.pressure }}/10 · 地形 {{ env.terrain }}/10 · 时机 {{ env.timing }}/10</n-text>
      <n-text strong :style="{ color: scoreColor, fontSize: '16px' }">赢面 {{ winScore }}%</n-text>
    </n-space>
  </n-card>
</template>

<script setup lang="ts">
import { reactive, computed } from "vue"
import { NCard, NSpace, NIcon, NTag, NText, NSlider, NDivider } from "naive-ui"
import { Swords } from "lucide-vue-next"

const hero = reactive<Record<string, number>>({
  cognition: 5,     // 认知纵深
  info: 5,          // 信息不对称
  tech: 5,          // 技术代偿
  allies: 5,        // 盟友网络
  prep: 5,          // 准备程度
  ai: 5,            // 小真协处理器
})

const enemy = reactive<Record<string, number>>({
  power: 7,         // 力量优势（默认更强）
  blind: 5,         // 系统性盲区
  internal: 5,      // 内部管理问题
  cognition: 5,     // 认知框架限制
  decay: 5,         // 执行链衰减
  path: 5,          // 路径依赖
})

const env = reactive({ pressure: 5, terrain: 5, timing: 5 })

const heroFactors = [
  { key: "cognition", label: "认知纵深" },
  { key: "info", label: "信息不对称" },
  { key: "tech", label: "技术代偿" },
  { key: "allies", label: "盟友网络" },
  { key: "prep", label: "准备程度" },
  { key: "ai", label: "小真协处理器" },
]

const enemyFactors = [
  { key: "power", label: "力量优势" },
  { key: "blind", label: "系统性盲区" },
  { key: "internal", label: "内部管理问题" },
  { key: "cognition", label: "认知框架限制" },
  { key: "decay", label: "执行链衰减" },
  { key: "path", label: "路径依赖" },
]

const winScore = computed(() => {
  const heroSum = Object.values(hero).reduce((a, b) => a + b, 0)  // 0-60
  const enemySum = Object.values(enemy).reduce((a, b) => a + b, 0) // 0-60
  const envBonus = (env.pressure + env.terrain + env.timing) / 3 * 0.5 // 0-5
  // 赢面 = 主角/(主角+敌人) * 100 + 环境加成
  const base = heroSum / (heroSum + enemySum + 1) * 100
  return Math.round(Math.min(100, Math.max(0, base + envBonus)))
})

const scoreTag = computed(() => {
  if (winScore.value >= 60) return "success" as const
  if (winScore.value >= 35) return "warning" as const
  return "error" as const
})

const scoreLabel = computed(() => {
  if (winScore.value >= 60) return "PASS"
  if (winScore.value >= 35) return "BORDERLINE"
  return "FAIL"
})

const scoreColor = computed(() => {
  if (winScore.value >= 60) return "var(--shuxia-success)"
  if (winScore.value >= 35) return "var(--shuxia-warning)"
  return "var(--shuxia-error)"
})
</script>

<style scoped>
.wf-card { border: 1px solid var(--shuxia-warning-border); }
.wf-title { font-weight: 600; font-size: 14px; }
.wf-layout { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.wf-col { }
.wf-col-title { font-size: 12px; font-weight: 500; margin-bottom: 6px; display: block; }
.wf-slider-row { margin-bottom: 4px; }
.wf-slider-label { font-size: 11px; color: var(--shuxia-text-muted); display: block; margin-bottom: 2px; }
</style>
