/**
 * LLM 状态轮询 Composable
 *
 * 用途：在写作工作台中持续轮询 /api/settings/ai-status，
 * 将 Provider 名称和连接状态推送到 writing store，供 BottomBar 展示。
 *
 * ponytail: 简单轮询，无后台事件总线；触发条件: 接入 WebSocket/SSE 后可重构
 */
import { onMounted, onUnmounted } from "vue"
import api from "../api/client"
import { useWritingStore } from "../stores/writing"

const POLL_INTERVAL_MS = 30000

export function useLlmStatus() {
  const writingStore = useWritingStore()
  let timer: ReturnType<typeof setInterval> | null = null

  async function checkAiStatus() {
    try {
      const { data } = await api.get<{
        all_configured: boolean
        items: { key: string; configured: boolean; source: string }[]
      }>("/settings/ai-status")
      const llmItem = data.items.find((it) => it.key === "llm_model")
      const providerName = llmItem?.configured ? "LLM" : "未配置"
      if (data.all_configured) {
        writingStore.setLlmStatus("online", providerName)
      } else {
        writingStore.setLlmStatus("offline", providerName)
      }
    } catch {
      writingStore.setLlmStatus("offline", "离线")
    }
  }

  onMounted(() => {
    checkAiStatus()
    timer = setInterval(checkAiStatus, POLL_INTERVAL_MS)
  })

  onUnmounted(() => {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  })
}
