<template>
  <span class="inline-editor" :class="{ 'ie-editing': editing }" @dblclick="startEdit">
    <!-- display mode -->
    <template v-if="!editing">
      <slot name="display" :value="modelValue">
        <span class="ie-display-value">{{ modelValue }}</span>
      </slot>
      <n-button
        text
        size="tiny"
        class="ie-edit-trigger"
        @click.stop="startEdit"
      >
        <template #icon><n-icon :size="12"><EditIcon /></n-icon></template>
      </n-button>
    </template>
    <!-- edit mode -->
    <template v-else>
      <component
        :is="tagName"
        v-bind="bindings"
        ref="inputRef"
        :value="localValue"
        @update:value="onLocalChange"
        @keydown.enter="commit"
        @keydown.esc="cancel"
        @keydown.ctrl.z.prevent="undo"
        @blur="commit"
      />
      <n-space :size="4" class="ie-actions">
        <n-button text size="tiny" type="primary" @click.stop="commit">
          <template #icon><n-icon :size="12"><CheckIcon /></n-icon></template>
        </n-button>
        <n-button text size="tiny" @click.stop="cancel">
          <template #icon><n-icon :size="12"><CloseIcon /></n-icon></template>
        </n-button>
      </n-space>
    </template>
  </span>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, watch } from "vue"
import { NButton, NIcon } from "naive-ui"
import { Edit as EditIcon, Check as CheckIcon, X as CloseIcon } from "lucide-vue-next"

const props = withDefaults(defineProps<{
  modelValue: string
  type?: "text" | "textarea" | "number" | "select"
  options?: { label: string; value: string }[]
  placeholder?: string
  disabled?: boolean
}>(), {
  type: "text",
  options: () => [],
  placeholder: "",
  disabled: false,
})

const emit = defineEmits<{
  "update:modelValue": [value: string]
  save: [value: string]
  cancel: []
}>()

const editing = ref(false)
const localValue = ref(props.modelValue)
const inputRef = ref<any>(null)

const tagName = computed(() => {
  if (props.type === "textarea") return "n-input"
  if (props.type === "select") return "n-select"
  return "n-input"
})

const bindings = computed(() => {
  const base: any = {
    placeholder: props.placeholder || "输入内容...",
    size: "small",
  }
  if (props.type === "textarea") {
    base.type = "textarea"
    base.autosize = { minRows: 2, maxRows: 6 }
  }
  if (props.type === "select") {
    base.options = props.options
    base.filterable = true
  }
  return base
})

watch(() => props.modelValue, (v) => {
  if (!editing.value) localValue.value = v
})

const prevValue = ref('')
function startEdit() {
  prevValue.value = props.modelValue
  if (props.disabled) return
  localValue.value = props.modelValue
  editing.value = true
  nextTick(() => {
    inputRef.value?.focus?.()
  })
}

function onLocalChange(v: string) {
  localValue.value = v
}

function commit() {
  if (!editing.value) return
  editing.value = false
  if (localValue.value !== props.modelValue) {
    emit("update:modelValue", localValue.value)
    emit("save", localValue.value)
  }
}

function undo() {
  localValue.value = prevValue.value
}
function cancel() {
  editing.value = false
  localValue.value = props.modelValue
  emit("cancel")
}
</script>

<style scoped>
.inline-editor {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-width: 20px;
  cursor: pointer;
  border-radius: 4px;
  padding: 2px 4px;
  transition: background .15s;
}
.inline-editor:hover {
  background: var(--n-action-color);
}
.inline-editor.ie-editing {
  background: transparent;
  cursor: default;
}
.ie-edit-trigger {
  opacity: 0;
  transition: opacity .15s;
}
.inline-editor:hover .ie-edit-trigger {
  opacity: 1;
}
.ie-display-value {
  min-width: 20px;
  min-height: 14px;
}
.ie-actions {
  flex-shrink: 0;
}
</style>
