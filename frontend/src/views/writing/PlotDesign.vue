<template>
  <div class="pd-layout">
        <!-- Left: Agent Panel (ChatLog) -->
    <aside class="pd-agent-panel">
      <div class="pd-agent-head">
        <n-icon :size="16"><MessageSquare /></n-icon>
        <span class="pd-agent-title">Agent</span>
        <n-tag v-if="phase === 'executing'" type="warning" :bordered="false" round size="tiny">
          <n-spin :size="10" /> 运行中
        </n-tag>
        <n-tag v-else-if="phase === 'review'" type="info" :bordered="false" round size="tiny">待审阅</n-tag>
        <n-tag v-else-if="phase === 'done'" type="success" :bordered="false" round size="tiny">完成</n-tag>
      </div>
      <ChatLog :messages="chatMessages" />
      <div v-if="phase === 'review'" class="pd-agent-actions">
        <n-space vertical :size="6">
          <n-button type="primary" block @click="handleConfirm(true)" :loading="confirming" :disabled="confirming" size="small">
            ✓ 确认并保存
          </n-button>
          <n-button block @click="rejectModalOpen = true" size="small">
            ❌ 驳回设计
          </n-button>
        </n-space>
      </div>
    </aside>
<!-- Main Content -->
    <main class="pd-main">
      <!-- Header -->
      <div class="pd-header">
        <n-button text @click="router.push('/writing/novels')">
          <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
          返回书目
        </n-button>
        <n-divider vertical />
        <n-text strong style="font-size:16px">{{ novelTitle || novelId?.slice(0,8) }}</n-text>
        <n-tag v-if="phase === 'executing'" type="warning" :bordered="false" round size="small" style="margin-left:8px">
          <template #icon><n-spin :size="10" /></template>
          运行中
        </n-tag>
        <n-tag v-else-if="phase === 'review'" type="info" :bordered="false" round size="small" style="margin-left:8px">待审阅</n-tag>
      </div>

              <n-space justify="space-between" align="center" style="margin-bottom:12px">
          <n-text depth="3" style="font-size:12px">审阅 AI 产出，可点击展开各卡片查看详情</n-text>
          <n-button size="tiny" :type="editMode ? 'primary' : 'default'" @click="editMode = !editMode">✎ {{ editMode ? '退出编辑' : '编辑' }}</n-button>
        </n-space>
      <!-- Stats top bar -->
      <div class="pd-stats-bar" v-if="designState">
        <div class="pd-stat"><span class="pd-stat-v">{{ completedSteps }}</span><span class="pd-stat-l">已完成</span></div>
        <div class="pd-stat"><span class="pd-stat-v">{{ dsOutline?.volumes?.length || 0 }}</span><span class="pd-stat-l">卷</span></div>
        <div class="pd-stat"><span class="pd-stat-v">{{ dsStorylines?.length || 0 }}</span><span class="pd-stat-l">故事线</span></div>
        <div class="pd-stat"><span class="pd-stat-v">{{ dsForeshadows?.length || 0 }}</span><span class="pd-stat-l">伏笔</span></div>
        <div class="pd-stat"><span class="pd-stat-v">{{ dsCastRelations ? Object.keys(dsCastRelations).length : 0 }}</span><span class="pd-stat-l">角色</span></div>
      </div>

      <!-- Phase 1: PLAN — show pipeline preview, user confirms -->
      <n-card v-if="phase === 'plan'" size="medium" class="pd-card-init">
        <n-space vertical :size="16" align="center">
          <n-icon :size="48" color="var(--shuxia-accent)"><Clapperboard /></n-icon>
          <n-text strong style="font-size:18px">剧情设计工作台</n-text>
          <n-text depth="3" style="text-align:center;max-width:420px">
            基于「{{ novelTitle }}」的梗概和关联亚文化包，AI 将依次执行以下 7 个 Agent：
          </n-text>
        </n-space>

        <!-- Pipeline preview: 7 steps, all pending -->
        <div class="pd-pipeline" style="margin-top:20px">
          <div v-for="(s, i) in pipelinePlanSteps" :key="s.id" class="pd-ps" :class="{ 'pd-ps-done': false }">
            <div class="pd-ps-head" style="cursor:pointer" @click="toggleStep(i)">
              <div class="pd-ps-indicator">
                <span class="pd-ps-num">{{ i + 1 }}</span>
              </div>
              <div class="pd-ps-info">
                <span class="pd-ps-title">{{ s.title }}</span>
                <span class="pd-ps-desc">{{ s.description }}</span>
              </div>
              <n-icon :size="14" :style="{ transform: expandedStep === i ? 'rotate(180deg)' : '', transition: 'transform .2s' }"><ChevronDown /></n-icon>
            </div>
            <div v-if="i < pipelinePlanSteps.length - 1" class="pd-ps-connector" />
            <div v-if="expandedStep === i" class="pd-ps-detail">
              <div class="pd-ps-detail-inner">
                <n-text depth="3" style="font-size:12px">{{ s.detail }}</n-text>
              </div>
            </div>
          </div>
        </div>

        <n-alert type="info" :show-icon="false" style="font-size:12px;max-width:440px;margin:16px auto 0">
          建议先确认亚文化包的宪法公理、文风约定已配置完毕，再启动设计以获得最佳结果。
        </n-alert>
        <n-space justify="center" style="margin-top:16px">
          <!-- @deprecated v0.2.0 — 迁移至 TaskPanel Chat 模式 -->
          <n-button type="primary" @click="startExecution" :loading="loading" size="large" round>
            <template #icon><n-icon :size="18"><Sparkles /></n-icon></template>
            确认并执行
          </n-button>
        </n-space>
      </n-card>

      <!-- Phase 2: EXECUTING — real-time SSE stream -->
      <n-card v-if="phase === 'executing'" size="medium" class="pd-card-result">
        <template #header>
          <n-space align="center" :size="8">
            <n-spin :size="14" />
            <n-text strong>AI 执行中 — {{ executingNode }}...</n-text>
          </n-space>
        </template>
        <div class="pd-pipeline">
          <div v-for="(s, i) in pipelinePlanSteps" :key="s.id" class="pd-ps" :class="{ 'pd-ps-done': s.done, 'pd-ps-running': s.running }">
            <div class="pd-ps-head">
              <div class="pd-ps-indicator" :class="{ 'pd-ps-running': s.running }">
                <n-icon v-if="s.done" :size="12" color="var(--shuxia-success)"><CheckIcon /></n-icon>
                <n-spin v-else-if="s.running" :size="12" />
                <span v-else class="pd-ps-num">{{ i + 1 }}</span>
              </div>
              <div class="pd-ps-info">
                <span class="pd-ps-title">{{ s.title }}</span>
                <span class="pd-ps-desc">{{ s.running ? '执行中...' : s.done ? s.summary || '完成' : s.description }}</span>
              </div>
              <n-tag v-if="s.done" size="tiny" type="success" :bordered="false" round>✓</n-tag>
            </div>
            <div v-if="i < pipelinePlanSteps.length - 1" class="pd-ps-connector" :class="{ 'pd-ps-conn-done': s.done }" />
          </div>
        </div>
      </n-card>

      <!-- Phase 3: REVIEW — interrupt, user confirms -->
      <n-card v-if="phase === 'review'" size="medium" class="pd-card-result">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="18" color="var(--shuxia-warning)"><AlertTriangle /></n-icon>
            <n-text strong>AI 已完成初步设计，请审阅后决定</n-text>
          </n-space>
        </template>
        <n-alert type="warning" :show-icon="false" style="font-size:12px;margin-bottom:12px">
          以下内容由 AI 自动生成。请检查大纲、故事线、伏笔、角色关系是否正确，确认后将写入数据库。
        </n-alert>

        <!-- Structured review cards per agent -->
        <n-space vertical :size="12" style="margin-top:0">
          <!-- 1. Outline -->
          <div class="rv-card" :class="{ 'rv-card--open': reviewOpen.outline }">
            <div class="rv-card-head" @click="reviewOpen.outline = !reviewOpen.outline">
              <n-icon :size="14" color="var(--shuxia-success)"><CheckIcon /></n-icon>
              <span class="rv-card-title">大纲规划师</span>
              <span class="rv-card-summary">{{ dsOutline?.volumes?.length || 0 }} 卷</span>
              <n-icon :size="12" :style="{ transform: reviewOpen.outline ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
            </div>
            <div v-if="reviewOpen.outline" class="rv-card-body">
              <div v-for="(vol, vi) in (dsOutline?.volumes || [])" :key="vi" style="margin-bottom:12px">
                <n-text strong style="font-size:13px">卷{{ Number(vi) + 1 }} · {{ vol.title || '未命名' }}</n-text>
                <n-text depth="3" style="display:block;font-size:11px;margin:2px 0 6px">{{ vol.synopsis || vol.description || '' }}</n-text>
                <div v-for="(part, pi) in (vol.parts || [])" :key="pi" style="margin-left:12px;margin-bottom:4px">
                  <n-text style="font-size:12px">部{{ Number(pi) + 1 }} · {{ part.title || '未命名' }}</n-text>
                  <div v-for="(ch, ci) in (part.chapters || [])" :key="ci" style="margin-left:16px">
                    <n-text depth="3" style="font-size:11px">第{{ ch.number || Number(ci) + 1 }}章 {{ ch.title || '' }}</n-text>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 2. Storylines -->
          <div class="rv-card" :class="{ 'rv-card--open': reviewOpen.storylines }">
            <div class="rv-card-head" @click="reviewOpen.storylines = !reviewOpen.storylines">
              <n-icon :size="14" color="var(--shuxia-success)"><CheckIcon /></n-icon>
              <span class="rv-card-title">故事线设计师</span>
              <span class="rv-card-summary">{{ dsStorylines?.length || 0 }} 条故事线</span>
              <n-icon :size="12" :style="{ transform: reviewOpen.storylines ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
            </div>
            <div v-if="reviewOpen.storylines" class="rv-card-body">
              <div v-for="(sl, si) in (dsStorylines || [])" :key="si" style="padding:8px;margin-bottom:6px;background:var(--shuxia-bg-surface);border-radius:6px">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
                  <n-tag size="tiny" :bordered="false" round :type="sl.type === 'main' ? 'error' : 'info'">{{ sl.type === 'main' ? '主线' : '支线' }}</n-tag>
                  <InlineEditor v-if="editMode" v-model="sl.name" placeholder="故事线名称" @save="saveDesignEdit" />
                  <n-text v-else strong style="font-size:13px">{{ sl.name }}</n-text>
                </div>
                <InlineEditor v-if="editMode" v-model="sl.description" type="textarea" placeholder="描述" @save="saveDesignEdit" />
                  <n-text v-else depth="3" style="font-size:11px;display:block;margin-bottom:2px">{{ sl.description || '' }}</n-text>
                <span style="font-size:10px;color:var(--shuxia-text-muted)">第{{ sl.start_chapter }}章 → 第{{ sl.end_chapter }}章</span>
              </div>
            </div>
          </div>

          <!-- 3. Foreshadows -->
          <div class="rv-card" :class="{ 'rv-card--open': reviewOpen.foreshadows }">
            <div class="rv-card-head" @click="reviewOpen.foreshadows = !reviewOpen.foreshadows">
              <n-icon :size="14" color="var(--shuxia-success)"><CheckIcon /></n-icon>
              <span class="rv-card-title">伏笔设计师</span>
              <span class="rv-card-summary">{{ dsForeshadows?.length || 0 }} 条伏笔</span>
              <n-icon :size="12" :style="{ transform: reviewOpen.foreshadows ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
            </div>
            <div v-if="reviewOpen.foreshadows" class="rv-card-body">
              <div v-for="fs in (dsForeshadows || [])" :key="fs.id" style="display:flex;align-items:center;gap:10px;padding:4px 0;border-bottom:1px solid var(--shuxia-divider);font-size:12px">
                <n-tag size="tiny" :bordered="false" round>{{ fs.id }}</n-tag>
                <span style="flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{{ fs.description || fs.name || '' }}</span>
                <span style="font-size:10px;color:var(--shuxia-text-muted);flex-shrink:0">Ch.{{ fs.planted_chapter || '?' }}</span>
              </div>
            </div>
          </div>

          <!-- 4. Cast Relations -->
          <div class="rv-card" :class="{ 'rv-card--open': reviewOpen.cast }">
            <div class="rv-card-head" @click="reviewOpen.cast = !reviewOpen.cast">
              <n-icon :size="14" color="var(--shuxia-success)"><CheckIcon /></n-icon>
              <span class="rv-card-title">角色关系分析师</span>
              <span class="rv-card-summary">{{ Object.keys(dsCastRelations || {}).length }} 名角色</span>
              <n-icon :size="12" :style="{ transform: reviewOpen.cast ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
            </div>
            <div v-if="reviewOpen.cast" class="rv-card-body">
              <div v-for="(info, name) in (dsCastRelations || {})" :key="name" style="padding:6px 8px;margin-bottom:4px;background:var(--shuxia-bg-surface);border-radius:4px">
                <n-text strong style="font-size:12px">{{ name }}</n-text>
                <n-text depth="3" style="display:block;font-size:11px;margin-top:2px">
                  关联: {{ (info.relations || []).slice(0, 3).join('、') || '暂无' }}
                </n-text>
              </div>
            </div>
          </div>

          <!-- 5. World Check -->
          <div class="rv-card" :class="{ 'rv-card--open': reviewOpen.world }">
            <div class="rv-card-head" @click="reviewOpen.world = !reviewOpen.world">
              <n-icon :size="14" :color="designState?.world_check_result?.passed ? 'var(--shuxia-success)' : 'var(--shuxia-warning)'">
                <CheckIcon v-if="designState?.world_check_result?.passed" />
                <AlertTriangle v-else />
              </n-icon>
              <span class="rv-card-title">世界观校验师</span>
              <span class="rv-card-summary">{{ designState?.world_check_result?.passed ? '校验通过' : '发现问题' }}</span>
              <n-icon :size="12" :style="{ transform: reviewOpen.world ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
            </div>
            <div v-if="reviewOpen.world" class="rv-card-body">
              <n-alert :type="designState?.world_check_result?.passed ? 'success' : 'warning'" :show-icon="false" style="font-size:12px">
                {{ designState?.world_check_result?.passed ? '世界观一致性校验通过' : '存在不一致项，建议检查' }}
              </n-alert>
              <div v-if="designState?.world_check_result?.issues?.length" style="margin-top:8px">
                <n-text depth="3" style="font-size:11px">问题列表：</n-text>
                <n-text v-for="(iss, ii) in designState.world_check_result.issues" :key="ii" style="display:block;font-size:12px;margin-top:4px">• {{ iss }}</n-text>
              </div>
            </div>
          </div>

          <!-- 6. Beat Allocation -->
          <div class="rv-card" :class="{ 'rv-card--open': reviewOpen.beats }">
            <div class="rv-card-head" @click="reviewOpen.beats = !reviewOpen.beats">
              <n-icon :size="14" color="var(--shuxia-success)"><CheckIcon /></n-icon>
              <span class="rv-card-title">节拍分配器</span>
              <span class="rv-card-summary">{{ designState?.beat_allocation?.length || 0 }} 个章节节拍</span>
              <n-icon :size="12" :style="{ transform: reviewOpen.beats ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
            </div>
            <div v-if="reviewOpen.beats" class="rv-card-body" style="max-height:500px;overflow-y:auto">
              <div v-for="(beat, bi) in (designState?.beat_allocation || [])" :key="beat.chapter_number" style="padding:10px;margin-bottom:8px;background:var(--shuxia-bg-surface);border-radius:6px;border:1px solid var(--shuxia-border)">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
                  <n-text strong style="font-size:13px">第{{ beat.chapter_number }}章</n-text>
                  <n-space :size="4" v-if="editMode">
                    <n-button v-if="Number(bi) > 0" text size="tiny" @click="moveBeat(Number(bi), -1)"><n-icon :size="12"><ChevronUp /></n-icon></n-button>
                    <n-button v-if="Number(bi) < (designState?.beat_allocation?.length||0)-1" text size="tiny" @click="moveBeat(Number(bi), 1)"><n-icon :size="12"><ChevronDown /></n-icon></n-button>
                  </n-space>
                </div>
                <!-- Scene sequence -->
                <div style="margin-bottom:6px">
                  <n-text depth="3" style="font-size:10px;display:block;margin-bottom:3px">场景序列</n-text>
                  <div v-for="(sc, sci) in (beat.scene_sequence || [])" :key="sci" style="display:flex;align-items:center;gap:4px;margin-bottom:3px">
                    <n-tag size="tiny" :bordered="false" round>{{ Number(sci)+1 }}</n-tag>
                    <span v-if="!editMode"><n-tag size="tiny" :bordered="false" round>{{ sc }}</n-tag></span>
                    <InlineEditor v-else v-model="beat.scene_sequence[sci]" placeholder="场景名" @save="saveDesignEdit" />
                    <n-button v-if="editMode" text size="tiny" type="error" @click="beat.scene_sequence.splice(sci,1); saveDesignEdit()"><n-icon :size="10"><XIcon /></n-icon></n-button>
                  </div>
                  <n-button v-if="editMode" text size="tiny" @click="if(!beat.scene_sequence)beat.scene_sequence=[]; beat.scene_sequence.push(''); saveDesignEdit()"><n-icon :size="10"><PlusIcon /></n-icon> 添加场景</n-button>
                </div>
                <!-- Characters -->
                <div style="margin-bottom:6px">
                  <n-text depth="3" style="font-size:10px;display:block;margin-bottom:3px">出场角色</n-text>
                  <span v-if="!editMode && beat.characters?.length" style="font-size:11px;color:var(--shuxia-text-muted)">{{ beat.characters.join('、') }}</span>
                  <n-dynamic-tags v-if="editMode" v-model:value="beat.characters" size="tiny" @update:value="saveDesignEdit" />
                </div>
                <!-- Foreshadows -->
                <div style="margin-bottom:6px">
                  <n-text depth="3" style="font-size:10px;display:block;margin-bottom:3px">关联伏笔</n-text>
                  <span v-if="!editMode && beat.foreshadow_ids?.length" style="font-size:11px;color:var(--shuxia-text-muted)">{{ beat.foreshadow_ids.join('、') }}</span>
                  <n-dynamic-tags v-if="editMode" v-model:value="beat.foreshadow_ids" size="tiny" @update:value="saveDesignEdit" />
                </div>
                <!-- Storyline milestone -->
                <div>
                  <n-text depth="3" style="font-size:10px;display:block;margin-bottom:3px">故事线里程碑</n-text>
                  <span v-if="!editMode && beat.storyline_milestones?.length" style="font-size:11px;color:var(--shuxia-text-muted)">{{ beat.storyline_milestones.join('、') }}</span>
                  <n-dynamic-tags v-if="editMode" v-model:value="beat.storyline_milestones" size="tiny" @update:value="saveDesignEdit" />
                </div>
              </div>
            </div>
          </div></n-space>


      </n-card>

      <!-- Phase: DONE -->
      <n-card v-if="phase === 'done'" size="medium" class="pd-card-result">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="18" color="var(--shuxia-success)"><CheckIcon /></n-icon>
            <n-text strong>设计已确认并写入数据库</n-text>
          </n-space>
        </template>
        <n-space vertical :size="12" style="margin-top:8px">
          <n-button type="primary" block @click="router.push(`/writing/${novelId}/overview`)">
            查看设计产出（大纲 · 角色 · 伏笔）
          </n-button>
          <n-button block @click="router.push(`/writing/chapter/${novelId}?ch=1`)">
            从第1章开始写作 →
          </n-button>
        </n-space>
      </n-card>

      <!-- Error -->
      <n-alert v-if="errorMsg" type="error" :show-icon="true" style="margin-bottom:16px" closable @close="errorMsg=''">
        {{ errorMsg }}
      </n-alert>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { ArrowLeft, Sparkles, Check, Clapperboard, ChevronDown, ChevronRight, ChevronUp, AlertTriangle, MessageSquare, X as XIcon, Plus as PlusIcon } from "lucide-vue-next"
import * as writingApi from "../../api/writing"
import { useWritingStore } from "../../stores/writing"
import { NSpace, NText, NDivider } from "naive-ui"
import ChatLog, { type ChatMessage } from "./components/ChatLog.vue"
import InlineEditor from "../../components/shared/InlineEditor.vue"

const route = useRoute()
const router = useRouter()
const store = useWritingStore()
const novelId = computed(() => route.params.novelId as string)

const CheckIcon = Check
const confirming = ref(false)
const rejectModalOpen = ref(false)
const loading = ref(false)
const errorMsg = ref("")
const novelTitle = ref("")
const phase = ref<"idle" | "plan" | "executing" | "review" | "done">("idle")
const refreshing = ref(false)
const executingNode = ref("")
const expandedStep = ref(-1)
const reviewOpen = reactive({ outline: true, storylines: false, foreshadows: false, cast: false, world: false, beats: false })

// ponytail: per-node status tracking for live progress
const nodeStatus = reactive<Record<string, "pending" | "running" | "done">>({
  outline: "pending",
  storyline: "pending",
  foreshadow: "pending",
  cast_rel: "pending",
  world_check: "pending",
  beat_allocate: "pending",
})

const stepOutputs = reactive<Record<number, string>>({})
const chatMessages = ref<ChatMessage[]>([])
const promptSteps = ref<{ id: string; title: string; system_prompt: string }[]>([])
const promptsLoading = ref(false)

interface PlanStep {
  id: string; title: string; description: string; detail: string
  done: boolean; running: boolean; summary: string
}

const pipelinePlanSteps = computed<PlanStep[]>(() => {
  const ds = designState.value
  return [
    {
      id: "outline", title: "大纲规划师", description: "规划故事大纲结构",
      detail: "基于小说标题和亚文化包，生成多卷大纲，包含各卷主题、主要事件和人物弧线。",
      done: nodeStatus.outline === "done", running: nodeStatus.outline === "running",
      summary: ds?.outline ? `${ds.outline.volumes?.length || 0} 卷` : "",
    },
    {
      id: "storyline", title: "故事线设计师", description: "设计主线与支线",
      detail: "基于大纲设计主要故事线和支线，定义各线的起点、转折和终点，确保故事递进合理。",
      done: nodeStatus.storyline === "done", running: nodeStatus.storyline === "running",
      summary: ds?.storylines?.length ? `${ds.storylines.length} 条故事线` : "",
    },
    {
      id: "foreshadow", title: "伏笔设计师", description: "规划伏笔节点",
      detail: "设计伏笔埋设时机和回收节点，确保伏笔分布合理、不遗漏不冗余。",
      done: nodeStatus.foreshadow === "done", running: nodeStatus.foreshadow === "running",
      summary: ds?.foreshadows?.length ? `${ds.foreshadows.length} 条伏笔` : "",
    },
    {
      id: "cast_rel", title: "角色关系分析师", description: "分析角色关系网",
      detail: "与世界观校验师并行执行——基于大纲和伏笔分析角色间关系，构建角色关系图谱。",
      done: nodeStatus.cast_rel === "done", running: nodeStatus.cast_rel === "running",
      summary: ds?.cast_relations ? `${Object.keys(ds.cast_relations).length} 名角色` : "",
    },
    {
      id: "world_check", title: "世界观校验师", description: "世界观一致性校验",
      detail: "与角色关系分析师并行执行——检查大纲、故事线是否与世界观设定和宪法公理一致。",
      done: nodeStatus.world_check === "done", running: nodeStatus.world_check === "running",
      summary: ds?.world_check_result?.passed ? "校验通过" : ds?.world_check_result ? "发现问题" : "",
    },
    {
      id: "beat_allocate", title: "节拍分配器", description: "分配章节节拍",
      detail: "并行结果汇合后，将大纲和故事线分解为每章的节拍（场景序列），形成可执行的写作计划。",
      done: nodeStatus.beat_allocate === "done", running: nodeStatus.beat_allocate === "running",
      summary: ds?.beat_allocation?.length ? `${ds.beat_allocation.length} 个章节节拍` : "",
    },
  ]
})

const designState = computed(() => store.designResult?.result || null)

function updateStoreState(state: any) {
  store.designResult = { success: true, graph_used: "plot_design", thread_id: "novel-" + novelId.value, status: "interrupted", result: state }
}

const dsOutline = computed(() => designState.value?.outline || null)
const dsStorylines = computed(() => designState.value?.storylines || [])
const dsForeshadows = computed(() => designState.value?.foreshadows || [])
const dsCastRelations = computed(() => designState.value?.cast_relations || null)

const completedSteps = computed(() => {
  if (!designState.value) return Object.values(nodeStatus).filter(s => s === "done").length
  const ds = designState.value
  let c = 0
  if (ds.outline) c++
  if (ds.storylines?.length) c++
  if (ds.foreshadows?.length) c++
  if (ds.cast_relations) c++
  if (ds.world_check_result) c++
  if (ds.beat_allocation?.length) c++
  return c
})

function toggleStep(idx: number) {
  expandedStep.value = expandedStep.value === idx ? -1 : idx
}

// ponytail: node name → step output for review details


// ── Phase 1 → 2: show plan, user confirms → start SSE stream ──
// ponytail: show the pipeline plan first, then execute on confirm
async function fetchPrompts() {
  promptsLoading.value = true
  try {
    const { data } = await writingApi.getDesignPrompts()
    promptSteps.value = data.steps || []
  } catch { /* ignore */ }
  finally { promptsLoading.value = false }
}

function showPlan() {
  // Reset all node status to pending
  for (const k of Object.keys(nodeStatus)) { (nodeStatus as any)[k] = "pending" }
  phase.value = "plan"
  errorMsg.value = ""
  fetchPrompts()
}

async function startExecution() {
  phase.value = "executing"
  loading.value = true
  errorMsg.value = ""

  try {
    for await (const sse of writingApi.streamPlotDesign(novelId.value)) {
      try {
        const evt = JSON.parse(sse.data)
        handleStreamEvent(evt)
      } catch { /* skip partial JSON */ }
    }
  } catch (e: any) {
    console.warn("[PlotDesign] stream failed:", e)
    errorMsg.value = e?.message || String(e)
    phase.value = "idle"
  } finally {
    loading.value = false
  }
}

function handleStreamEvent(evt: any) {
  const eventType = evt.event
  const state = evt.state

  if (eventType === "thinking") {
    chatMessages.value.push({
      id: (evt.node || "agent") + "-" + (evt.status || "") + "-" + Date.now(),
      session_id: "",
      role: "thinking",
      content: evt.text || "",
      node_name: evt.node || "Agent",
      created_at: new Date().toISOString(),
    })
  } else if (eventType === "outline") {
    (nodeStatus as any).outline = "done"
    executingNode.value = "大纲规划师"
    stepOutputs[0] = JSON.stringify(state.outline, null, 2)
    updateStoreState(state)
  } else if (eventType === "storyline") {
    (nodeStatus as any).storyline = "done"
    executingNode.value = "故事线设计师"
    stepOutputs[1] = JSON.stringify(state.storylines, null, 2)
    updateStoreState(state)
  } else if (eventType === "foreshadow") {
    (nodeStatus as any).foreshadow = "done"
    executingNode.value = "伏笔设计师"
    stepOutputs[2] = JSON.stringify(state.foreshadows, null, 2)
    updateStoreState(state)
  } else if (eventType === "cast_rel") {
    (nodeStatus as any).cast_rel = "done"
    executingNode.value = "角色关系分析师"
    stepOutputs[3] = JSON.stringify(state.cast_relations, null, 2)
    updateStoreState(state)
  } else if (eventType === "world_check") {
    (nodeStatus as any).world_check = "done"
    executingNode.value = "世界观校验师"
    stepOutputs[4] = JSON.stringify(state.world_check_result || state, null, 2)
    updateStoreState(state)
  } else if (eventType === "beat_allocate") {
    (nodeStatus as any).beat_allocate = "done"
    executingNode.value = "节拍分配器"
    stepOutputs[5] = JSON.stringify(state.beat_allocation || state, null, 2)
    updateStoreState(state)
  } else if (eventType === "interrupted") {
    const hasOutline = state?.outline?.volumes?.length > 0
    const hasStorylines = state?.storylines?.length > 0
    if (!hasOutline || !hasStorylines) {
      errorMsg.value = "AI 产出为空，请检查 LLM_API_KEY 是否配置正确后重试"
      phase.value = "idle"
      return
    }
    store.designResult = { success: true, graph_used: "plot_design", thread_id: "novel-" + novelId.value, status: "interrupted", result: state }
    if (state?.chat_log?.length) chatMessages.value = state.chat_log
    phase.value = "review"
  } else if (eventType === "completed") {
    store.designResult = { success: true, graph_used: "plot_design", thread_id: "novel-" + novelId.value, status: "completed", result: state }
    if (state?.chat_log?.length) chatMessages.value = state.chat_log
    autoSaveOutline()
    phase.value = "done"
  } else if (eventType === "error") {
    errorMsg.value = state?.error || evt.text || "未知错误"
    phase.value = "idle"
  }
}

// ponytail: persist SSE streaming result to backend outline API
async function autoSaveOutline() {
  const state = store.designResult?.result
  if (!state) return
  try {
    await writingApi.saveOutline(novelId.value, state)
  } catch (e) { console.warn('[PlotDesign] autoSaveOutline failed', e) }
}

// ── Phase 3: review → confirm/cancel ──
async function handleConfirm(confirmed: boolean) {
  confirming.value = true; errorMsg.value = ""
  try {
    await store.confirmDesign(novelId.value, confirmed)
    phase.value = confirmed ? "done" : "idle"
    if (confirmed) {
      store.designResult = {
        ...store.designResult,
        status: "completed",
      } as any
    }
  } catch (e: any) {
    errorMsg.value = e?.response?.data?.detail || String(e)
  } finally { confirming.value = false }
}



// ponytail: restore step detail outputs from checkpoint state
function restoreStepOutputs(sv: Record<string, any>) {
  const map: [string, number][] = [
    ["outline", 0], ["storylines", 1], ["foreshadows", 2],
    ["cast_relations", 3], ["world_check_result", 4], ["beat_allocation", 5],
  ]
  for (const [key, idx] of map) {
    if (sv[key]) stepOutputs[idx] = JSON.stringify(sv[key], null, 2)
  }
}

async function refreshPipeline() {
  refreshing.value = true
  try {
    const { data } = await writingApi.getPipelineState(novelId.value)
    if (data?.has_state && data.state_values) {
      const sv = data.state_values
      // ponytail: validate data has real content before showing review
      const hasData = !!(sv.outline?.volumes?.length > 0 && sv.storylines?.length > 0)
      const isPaused = sv.human_review_paused && !sv.human_confirmed
      const isConfirmed = sv.human_confirmed

      if (isPaused && hasData) {
        phase.value = "review"
        store.designResult = { success: true, graph_used: "plot_design", thread_id: "novel-" + novelId.value, status: "interrupted", result: sv }
        restoreStepOutputs(sv)
        if (sv.chat_log?.length) chatMessages.value = sv.chat_log
        for (const k of ["outline","storyline","foreshadow","cast_rel","world_check","beat_allocate"] as const) {
          if (sv[k]) (nodeStatus as any)[k] = "done"
        }
      } else if (isConfirmed || hasData) {
        phase.value = "done"
        store.designResult = { success: true, graph_used: "plot_design", thread_id: "novel-" + novelId.value, status: "completed", result: sv }
        restoreStepOutputs(sv)
        if (sv.chat_log?.length) chatMessages.value = sv.chat_log
        for (const k of ["outline","storyline","foreshadow","cast_rel","world_check","beat_allocate"] as const) {
          if (sv[k]) (nodeStatus as any)[k] = "done"
        }
      } else {
        // Stale checkpoint with empty data — don't show review, reset
        phase.value = "idle"
        errorMsg.value = "设计数据为空，请删除旧记录后重新触发剧情设计"
      }
    }
  } catch { /* ignore */ }
  finally { refreshing.value = false }
}

const editMode = ref(false)
async function saveDesignEdit() {
  if (designState.value) {
    const sv = JSON.parse(JSON.stringify(designState.value))
    store.designResult = { success: true, graph_used: 'plot_design', thread_id: 'novel-' + novelId.value, status: 'review', result: sv }
    try { await store.saveOutline(novelId.value as string) } catch (e) { console.warn('[PlotDesign] saveDesignEdit failed', e) }
  }
}

function moveBeat(index: number, dir: number) {
  const beats = designState.value?.beat_allocation
  if (!beats || index + dir < 0 || index + dir >= beats.length) return
  const tmp = beats[index]
  beats[index] = beats[index + dir]
  beats[index + dir] = tmp
  saveDesignEdit()
}

onMounted(async () => {
  try {
    const { data } = await writingApi.getNovelContext(novelId.value)
    novelTitle.value = data.title || ""
  } catch { /* ignore */ }
  await refreshPipeline()
  // If no active pipeline, show plan
  if (phase.value === "idle" && !store.designResult) {
    showPlan()
  }
})
</script>

<style scoped>
.pd-layout { display: flex; height: 100%; overflow: hidden; }

/* Agent Panel */
.pd-agent-panel {
  width: 320px; flex-shrink: 0;
  border-right: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-elevated);
  display: flex; flex-direction: column;
  padding: 12px;
}
.pd-agent-actions {
  margin-top: 8px; padding-top: 8px;
  border-top: 1px solid var(--shuxia-divider);
}
.pd-agent-head {
  display: flex; align-items: center; gap: 6px;
  font-weight: 600; font-size: 13px;
  margin-bottom: 12px;
  color: var(--shuxia-text-primary);
}


/* Main */
.pd-main { flex: 1; padding: var(--shuxia-space-lg); overflow-y: auto; max-width: 760px; }
.pd-header { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }

.pd-stats-bar {
  display: flex; gap: 0; margin-bottom: 20px;
  border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md);
  overflow: hidden;
}
.pd-stat {
  flex: 1; display: flex; flex-direction: column; align-items: center;
  padding: 12px 8px; gap: 2px;
  border-right: 1px solid var(--shuxia-divider);
  background: var(--shuxia-bg-surface);
}
.pd-stat:last-child { border-right: none; }
.pd-stat-v { font-size: 18px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); }
.pd-stat-l { font-size: 10px; color: var(--shuxia-text-muted); }

.pd-card-init, .pd-card-result { margin-bottom: 16px; }
.pd-card-init { text-align: center; }

/* Pipeline */
.pd-pipeline { padding: 4px 0; }
.pd-ps { position: relative; }
.pd-ps-head {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 0; min-height: 44px;
}
.pd-ps-indicator {
  width: 28px; height: 28px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  background: var(--shuxia-bg-muted); border: 2px solid var(--shuxia-border);
  transition: all .2s;
}
.pd-ps-done .pd-ps-indicator { background: var(--shuxia-success-soft); border-color: var(--shuxia-success); }
.pd-ps-running .pd-ps-indicator { background: var(--shuxia-warning-soft); border-color: var(--shuxia-warning); animation: pulse 1s ease-in-out infinite; }
.pd-ps-num { font-size: 11px; font-weight: 700; color: var(--shuxia-text-muted); }
.pd-ps-info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.pd-ps-title { font-size: 14px; font-weight: 600; color: var(--shuxia-text-primary); }
.pd-ps-desc { font-size: 12px; color: var(--shuxia-text-muted); }
.pd-ps-done .pd-ps-title { color: var(--shuxia-text-secondary); }

.pd-ps-connector {
  width: 2px; height: 12px; background: var(--shuxia-border);
  margin-left: 13px;
}
.pd-ps-conn-done { background: var(--shuxia-success); }

.pd-ps-detail { margin-left: 40px; margin-bottom: 8px; }
.pd-ps-detail-inner {
  padding: 10px; background: var(--shuxia-bg-surface);
  border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-sm);
}
.pd-ps-detail-text {
  white-space: pre-wrap; font-size: 11px; line-height: 1.6;
  color: var(--shuxia-text-secondary); max-height: 260px; overflow-y: auto;
  margin: 0;
  font-family: var(--shuxia-font-mono);
}

/* Review cards */
.rv-card {
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  overflow: hidden;
  transition: border-color .15s;
}
.rv-card--open { border-color: var(--shuxia-accent); }
.rv-card-head {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; cursor: pointer;
  background: var(--shuxia-bg-surface);
  user-select: none;
}
.rv-card-head:hover { background: var(--shuxia-bg-elevated); }
.rv-card-title { font-size: 13px; font-weight: 600; color: var(--shuxia-text-primary); }
.rv-card-summary { font-size: 11px; color: var(--shuxia-text-muted); margin-left: auto; margin-right: 4px; }
.rv-card-body { padding: 12px; border-top: 1px solid var(--shuxia-divider); }
</style>