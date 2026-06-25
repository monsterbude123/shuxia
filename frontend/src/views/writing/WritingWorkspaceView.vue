<template>
  <div class="ww-root">
    <header class="ww-topbar">
      <span class="ww-topbar-title">写作概览</span>
      <div class="ww-topbar-spacer" />
      <WorkbenchModeSwitch />
    </header>
    <div class="ww-hero">
      <n-icon :size="48" color="var(--shuxia-accent)"><BookOpen /></n-icon>
      <n-text strong style="font-size:22px;margin-top:8px">{{ novelTitle || novelId?.slice(0,8) }}</n-text>
      <n-text depth="3" style="max-width:400px;text-align:center;margin-top:4px">
        选择下方入口开始你的创作流程
      </n-text>
    </div>

    <div class="ww-cards">
      <n-card v-for="card in cards" :key="card.key" size="medium" hoverable
        class="ww-card" @click="router.push(card.route)"
      >
        <template #header>
          <div class="ww-card-head">
            <n-icon :size="20" :color="card.color"><component :is="card.icon" /></n-icon>
            <n-text strong style="font-size:15px;margin-left:8px">{{ card.label }}</n-text>
          </div>
        </template>
        <n-text depth="3" style="font-size:12px">{{ card.desc }}</n-text>
        <n-space :size="4" style="margin-top:8px;flex-wrap:wrap">
          <n-tag v-for="t in card.tags" :key="t" size="tiny" :bordered="false" type="info" round>{{ t }}</n-tag>
        </n-space>
      </n-card>
    </div>

    <div class="ww-stats" v-if="stats">
      <n-space :size="24">
        <div class="ww-stat"><span class="ww-stat-v">{{ stats.totalChapters || 0 }}</span><span class="ww-stat-l">章节</span></div>
        <div class="ww-stat"><span class="ww-stat-v">{{ stats.totalWords || 0 }}</span><span class="ww-stat-l">字数</span></div>
        <div class="ww-stat"><span class="ww-stat-v">{{ stats.completedChapters || 0 }}</span><span class="ww-stat-l">已完成</span></div>
      </n-space>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BookOpen, Clapperboard, Users, MapPin, Target, FileText, GitBranch } from 'lucide-vue-next'
import * as writingApi from '../../api/writing'
import { useToast } from '../../composables/useToast'
import WorkbenchModeSwitch from '@/components/layout/WorkbenchModeSwitch.vue'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const novelId = computed(() => route.params.novelId as string)
const novelTitle = ref('')
const stats = ref<any>(null)

const cards = computed(() => [
  { key:'outline', label:'剧情设计', desc:'AI 生成大纲、故事线、伏笔、角色关系、节拍分配', icon:Clapperboard, color:'#6366F1', route:'/writing/design/'+novelId.value, tags:['大纲','故事线','伏笔','7 Agent'] },
  { key:'volume', label:'分卷骨架', desc:'逐卷设计章节骨架、故事线、伏笔分配', icon:GitBranch, color:'#F59E0B', route:'/writing/'+novelId.value+'/volume/1', tags:['骨架','故事线','伏笔'] },
  { key:'cast', label:'角色管理', desc:'角色关系图、弧光编辑、分卷角色分配', icon:Users, color:'#10B981', route:'/writing/'+novelId.value+'/cast', tags:['关系图','弧光','分配'] },
  { key:'trails', label:'角色动线', desc:'追踪角色在各地图节点上的移动路径', icon:MapPin, color:'#EC4899', route:'/writing/'+novelId.value+'/trails', tags:['动线','追踪','地图'] },
  { key:'plan', label:'章节细化', desc:'8 维模板编辑器：场景、节拍、情感、节奏', icon:Target, color:'#8B5CF6', route:'/writing/'+novelId.value+'/chapter/1/plan', tags:['8维','节拍','情感','节奏'] },
  { key:'write', label:'开始写作', desc:'章节正文写作 + AI 辅助生成 + 六维审查', icon:FileText, color:'#EF4444', route:'/writing/'+novelId.value, tags:['写作','审查','AI'] },
])

onMounted(async () => {
  try {
    const { data } = await writingApi.getNovelContext(novelId.value)
    novelTitle.value = data.title || ''
  } catch { toast.error('加载小说信息失败') }
  try {
    const { data } = await writingApi.listNovels()
    const n = data.novels.find((n:any) => n.id === novelId.value)
    if (n) stats.value = n
  } catch { toast.error('加载统计信息失败') }
})
</script>

<style scoped>
.ww-root { height: 100%; overflow-y: auto; padding: var(--shuxia-space-xl); }
.ww-topbar {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 36px;
  flex-shrink: 0;
  margin: calc(var(--shuxia-space-xl) * -1) calc(var(--shuxia-space-xl) * -1) 0;
  padding: 0 12px;
  background: var(--shuxia-bg-code);
  border-bottom: 1px solid var(--shuxia-border);
}
.ww-topbar-title {
  font-family: var(--shuxia-font-mono);
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
}
.ww-topbar-spacer {
  flex: 1;
}
.ww-hero { display: flex; flex-direction: column; align-items: center; padding: 40px 0 32px; }
.ww-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; max-width: 1000px; margin: 0 auto; }
.ww-card { cursor: pointer; transition: box-shadow 0.2s, transform 0.15s; }
.ww-card:hover { box-shadow: var(--shuxia-shadow-md); transform: translateY(-2px); }
.ww-card-head { display: flex; align-items: center; }
.ww-stats { display: flex; justify-content: center; padding: 24px 0; border-top: 1px solid var(--shuxia-divider); margin-top: 32px; }
.ww-stat { display: flex; flex-direction: column; align-items: center; }
.ww-stat-v { font-size: 20px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); }
.ww-stat-l { font-size: 11px; color: var(--shuxia-text-muted); margin-top: 2px; }
</style>
