import { describe, it, expect, beforeEach } from "vitest"
import { setActivePinia, createPinia } from "pinia"
import { useTaskPanelStore } from "./taskPanel"

beforeEach(() => {
  setActivePinia(createPinia())
})

describe("useTaskPanelStore", () => {
  it("初始 chatStatus 为 idle", () => {
    const store = useTaskPanelStore()
    expect(store.chatStatus).toBe("idle")
  })

  it("初始 builderStatus 为 draft", () => {
    const store = useTaskPanelStore()
    expect(store.builderStatus).toBe("draft")
  })

  it("sendMessage 添加用户消息并变更状态", () => {
    const store = useTaskPanelStore()
    store.sendMessage("hello")
    expect(store.chatStatus).toBe("streaming")
    expect(store.messages).toHaveLength(1)
    expect(store.messages[0].role).toBe("user")
  })

  it("addBuilderTask 添加任务到列表", () => {
    const store = useTaskPanelStore()
    store.addBuilderTask("测试任务", "测试指令")
    expect(store.tasks).toHaveLength(1)
    expect(store.tasks[0].status).toBe("pending")
  })

  it("可见性和高度默认值", () => {
    const store = useTaskPanelStore()
    expect(store.visible).toBe(true)
    expect(store.height).toBe(240)
  })

  it("acceptDiff 处理 diff 并回到 done", () => {
    const store = useTaskPanelStore()
    store.pendingDiffs.push({
      id: "d1",
      type: "modify",
      suggestion: "test",
      accepted: null,
    })
    store.chatStatus = "waiting_review"
    store.acceptDiff("d1")
    expect(store.pendingDiffs).toHaveLength(0)
    expect(store.chatStatus).toBe("done")
  })
})
