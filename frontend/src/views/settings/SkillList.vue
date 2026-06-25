<template>
  <div class="skill-list">
    <div v-for="skill in skills" :key="skill.id" class="skill-row">
      <div class="skill-info">
        <div class="skill-name-row">
          <n-text depth="1" class="skill-name">{{ skill.name }}</n-text>
          <n-tag size="tiny" :type="skill.is_system ? 'info' : 'warning'" :bordered="false">
            {{ skill.is_system ? '系统' : '用户' }}
          </n-tag>
        </div>
        <n-text depth="3" class="skill-desc">{{ skill.description || '无描述' }}</n-text>
      </div>
      <div class="skill-actions">
        <n-switch
          :value="skill.enabled"
          :disabled="readonly"
          size="small"
          @update:value="$emit('toggle', skill.id)"
        />
        <template v-if="!readonly">
          <n-button text size="tiny" @click="$emit('edit', skill)">
            <template #icon><n-icon :size="14"><Pencil /></n-icon></template>
          </n-button>
          <n-button text size="tiny" type="error" @click="$emit('remove', skill.id)">
            <template #icon><n-icon :size="14"><Trash2 /></n-icon></template>
          </n-button>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { NIcon, NText, NTag, NSwitch, NButton } from 'naive-ui'
import { Pencil, Trash2 } from 'lucide-vue-next'
import type { Skill } from '../../api/skills'

defineProps({
  skills: { type: Array as () => Skill[], required: true },
  readonly: { type: Boolean, default: false },
})

defineEmits<{
  toggle: [id: string]
  edit: [skill: Skill]
  remove: [id: string]
}>()
</script>

<style scoped>
.skill-list { display: flex; flex-direction: column; gap: 8px; }
.skill-row {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 12px;
  background: var(--shuxia-bg-elevated);
  border-radius: var(--shuxia-radius-sm);
  border: 1px solid var(--shuxia-border);
}
.skill-info { flex: 1; min-width: 0; }
.skill-name-row { display: flex; align-items: center; gap: 6px; margin-bottom: 2px; }
.skill-name { font-weight: 500; font-size: 13px; }
.skill-desc { font-size: 12px; }
.skill-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
</style>
