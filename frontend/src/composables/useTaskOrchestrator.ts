/**
 * Builder DAG 执行引擎 — 前端任务编排
 *
 * 功能：
 *  1. 解析 depends_on 构建 DAG
 *  2. 拓扑排序（Kahn 算法）确定并行批次
 *  3. 提交任务 DAG 到后端 task/builder/run，SSE 流式接收执行进度
 *  4. 状态机：pending → waiting_deps → running → completed/failed/cancelled
 *  5. onFailure 策略：stop_all（终止全部）/ skip_continue（跳过下游）
 *  6. 任务模板保存/加载（localStorage）
 *
 * 字段与后端对齐（snake_case）：id/label/agent_id/instruction/depends_on/status/on_failure
 */

import { ref } from 'vue'
import { runTaskBuilder, planTask } from '../api/writing'
import type { SSEEvent } from '../api/writing'

// ── Types ────────────────────────────────────────────────

export interface BuilderTask {
  id: string
  label: string
  agent_id: string
  instruction: string
  depends_on: string[]
  status: 'pending' | 'waiting_deps' | 'running' | 'completed' | 'failed' | 'cancelled'
  on_failure: 'stop_all' | 'skip_continue'
  result?: TaskResult
}

export interface TaskResult {
  diffs: any[]
  tokenUsage: { prompt: number; completion: number }
  duration: number
  error?: string
}

export interface TaskTemplate {
  id: string
  name: string
  description: string
  tasks: BuilderTask[]
}

// ── Internal helpers ─────────────────────────────────────

const TEMPLATE_KEY = 'shuxia-builder-templates'

let _seq = 0
function uid(prefix = 'task'): string { return `${prefix}-${Date.now()}-${++_seq}` }

/**
 * Kahn 拓扑排序，返回并行执行层级。
 * 每层内的任务可并行，层间串行。
 * 检测环：处理后节点数 ≠ 总节点数 → 抛出异常。
 * 检测缺失依赖：depends_on 引用的 id 不存在于任务列表中 → 抛出异常。
 */
export function topologicalLevels(tasks: BuilderTask[]): string[][] {
  const taskMap = new Map(tasks.map(t => [t.id, t]))
  const inDeg = new Map<string, number>()
  const down = new Map<string, string[]>()

  for (const t of tasks) {
    if (!inDeg.has(t.id)) inDeg.set(t.id, 0)
    if (!down.has(t.id)) down.set(t.id, [])
  }

  for (const t of tasks) {
    for (const depId of t.depends_on) {
      if (!taskMap.has(depId)) {
        throw new Error(`Task "${t.id}" depends on unknown task "${depId}"`)
      }
      inDeg.set(t.id, (inDeg.get(t.id) || 0) + 1)
      down.get(depId)!.push(t.id)
    }
  }

  const queue: string[] = []
  for (const [id, d] of inDeg) { if (d === 0) queue.push(id) }

  const levels: string[][] = []
  let done = 0

  while (queue.length > 0) {
    const lvl = [...queue]
    queue.length = 0
    levels.push(lvl)
    done += lvl.length

    for (const id of lvl) {
      for (const next of down.get(id) || []) {
        const nd = inDeg.get(next)! - 1
        inDeg.set(next, nd)
        if (nd === 0) queue.push(next)
      }
    }
  }

  if (done !== tasks.length) {
    throw new Error('DAG cycle detected — cannot schedule tasks')
  }

  return levels
}

// ── Plan From Instruction（接 planTask API）─────────────

/**
 * 从自然语言指令拆解任务列表。
 * 调用后端 POST /task/plan，返回 BuilderTask[]（snake_case，与后端对齐）。
 */
export async function planFromInstruction(
  novelId: string,
  instruction: string,
  context?: Record<string, unknown>,
): Promise<BuilderTask[]> {
  const res = await planTask(novelId, instruction, context)
  const rawTasks = res.data?.tasks ?? []
  return rawTasks.map(t => ({
    id: t.id || uid(),
    label: t.label,
    agent_id: t.agent_id,
    instruction: t.instruction,
    depends_on: t.depends_on ?? [],
    status: 'pending' as const,
    on_failure: t.on_failure ?? 'skip_continue',
  }))
}

// ── Composable ────────────────────────────────────────────

export function useTaskOrchestrator(novelId?: string) {
  const tasks = ref<BuilderTask[]>([])
  const status = ref<'idle' | 'running' | 'paused' | 'completed' | 'failed'>('idle')

  let _abort = false
  let _pause = false
  let _running = false // 防止并发 executeLoop
  let _novelId = novelId

  // ── 内部辅助 ──

  function allDepsMet(t: BuilderTask): boolean {
    return t.depends_on.every(did => {
      const d = tasks.value.find(x => x.id === did)
      return d?.status === 'completed'
    })
  }

  /** 递归取消失败任务的所有下游（skip_continue 策略） */
  function cancelDownstream(failedId: string) {
    const seen = new Set<string>()
    const walk = (id: string) => {
      for (const t of tasks.value) {
        if (t.depends_on.includes(id) && !seen.has(t.id)) {
          seen.add(t.id)
          if (t.status === 'pending' || t.status === 'waiting_deps') {
            t.status = 'cancelled'
          }
          walk(t.id)
        }
      }
    }
    walk(failedId)
  }

  /** 解析 SSE data 字段为对象，空数据返回 {} */
  function parseSSEData(ev: SSEEvent): Record<string, any> {
    if (!ev.data) return {}
    try { return JSON.parse(ev.data) } catch { return {} }
  }

  /** 处理单个 SSE 事件，更新任务状态 */
  function handleSSEEvent(ev: SSEEvent): void {
    const payload = parseSSEData(ev)
    const taskId: string | undefined = payload.task_id
    if (!taskId) return

    const t = tasks.value.find(x => x.id === taskId)
    if (!t) return

    if (ev.event === 'task_started') {
      t.status = 'running'
    } else if (ev.event === 'task_completed') {
      t.status = 'completed'
      if (payload.result) {
        t.result = payload.result as TaskResult
      }
      // 唤醒依赖已满足的 waiting_deps
      for (const x of tasks.value) {
        if (x.status === 'waiting_deps' && allDepsMet(x)) {
          x.status = 'pending'
        }
      }
    } else if (ev.event === 'task_failed') {
      t.status = 'failed'
      if (payload.error) {
        t.result = t.result || { diffs: [], tokenUsage: { prompt: 0, completion: 0 }, duration: 0 }
        t.result.error = String(payload.error)
      }

      if (t.on_failure === 'stop_all') {
        for (const x of tasks.value) {
          if (x.status === 'pending' || x.status === 'waiting_deps' || x.status === 'running') {
            x.status = 'cancelled'
          }
        }
        _abort = true
      } else {
        // skip_continue：取消下游，其余继续
        cancelDownstream(t.id)
      }
    }
  }

  // ── 主执行循环（接 SSE 流）──

  async function executeLoop(currentNovelId: string) {
    if (_running) return
    _running = true
    _abort = false
    _pause = false

    try {
      // 1. DAG 校验（仅对活跃任务）
      const active = tasks.value.filter(
        t => t.status === 'pending' || t.status === 'waiting_deps',
      )
      topologicalLevels(active)

      // 2. 初始化：有未满足依赖的 pending → waiting_deps
      for (const t of tasks.value) {
        if (t.status !== 'pending') continue
        if (t.depends_on.length > 0 && !allDepsMet(t)) {
          t.status = 'waiting_deps'
        }
      }

      status.value = 'running'

      // 3. 提交任务 DAG 到后端，消费 SSE 流
      const payload = tasks.value
        .filter(t => t.status === 'pending' || t.status === 'waiting_deps')
        .map(t => ({
          id: t.id,
          label: t.label,
          agent_id: t.agent_id,
          instruction: t.instruction,
          depends_on: t.depends_on,
          status: t.status,
          on_failure: t.on_failure,
        }))

      const gen = runTaskBuilder(currentNovelId, payload)

      for await (const ev of gen) {
        if (_abort) break

        // 暂停：停止处理事件，等待恢复（后端会缓冲 SSE）
        while (_pause && !_abort) {
          await new Promise<void>(r => setTimeout(r, 100))
        }
        if (_abort) break

        // all_done 事件：后端执行完毕
        if (ev.event === 'all_done') break

        handleSSEEvent(ev)
      }
    } catch (e) {
      console.error('[TaskOrchestrator]', e)
    }

    // 4. 终态判定
    if (!_abort) {
      const hasFailed = tasks.value.some(t => t.status === 'failed')
      const allDone = tasks.value.every(
        t =>
          t.status === 'completed' ||
          t.status === 'cancelled' ||
          t.status === 'failed',
      )
      status.value = hasFailed ? 'failed' : allDone ? 'completed' : 'idle'
    } else {
      status.value = 'failed'
    }

    _running = false
  }

  // ── 公开 API ──

  /** 开始执行所有任务 */
  function runAll(novelIdOverride?: string) {
    const nid = novelIdOverride ?? _novelId
    if (!nid) {
      console.warn('[TaskOrchestrator] runAll 需要 novelId')
      return
    }
    if (status.value === 'running' || _running) return
    // 重置已取消的任务
    for (const t of tasks.value) {
      if (t.status === 'cancelled') t.status = 'pending'
    }
    executeLoop(nid)
  }

  /** 暂停：不处理新 SSE 事件，已运行的由后端决定 */
  function pause() {
    _pause = true
  }

  /** 恢复执行 */
  function resume() {
    if (!_pause) return
    _pause = false
    status.value = 'running'
  }

  /** 重试单个失败/取消任务及其下游 */
  function retryTask(taskId: string) {
    if (_running) return
    const t = tasks.value.find(x => x.id === taskId)
    if (!t) return
    if (t.status !== 'failed' && t.status !== 'cancelled') return

    t.status = 'pending'
    t.result = undefined

    // 同时重置被取消的下游
    for (const x of tasks.value) {
      if (x.status === 'cancelled' && x.depends_on.includes(taskId)) {
        x.status = 'pending'
      }
    }

    if (_novelId) executeLoop(_novelId)
  }

  /** 添加任务 */
  function addTask(task: BuilderTask) {
    tasks.value.push(task)
  }

  /** 移除任务并清理其他任务对它的依赖引用 */
  function removeTask(taskId: string) {
    const idx = tasks.value.findIndex(t => t.id === taskId)
    if (idx < 0) return

    for (const t of tasks.value) {
      t.depends_on = t.depends_on.filter(d => d !== taskId)
    }

    tasks.value.splice(idx, 1)
  }

  /** 拖拽排序 */
  function reorder(fromIdx: number, toIdx: number) {
    if (fromIdx === toIdx) return
    if (fromIdx < 0 || fromIdx >= tasks.value.length) return
    if (toIdx < 0 || toIdx >= tasks.value.length) return

    const [item] = tasks.value.splice(fromIdx, 1)
    tasks.value.splice(toIdx, 0, item)
  }

  /** 保存当前任务列表为模板到 localStorage */
  function saveTemplate(name: string, description = ''): TaskTemplate {
    const tpl: TaskTemplate = {
      id: uid('tpl'),
      name,
      description,
      tasks: JSON.parse(JSON.stringify(tasks.value)),
    }

    try {
      const raw = localStorage.getItem(TEMPLATE_KEY)
      const list: TaskTemplate[] = raw ? JSON.parse(raw) : []
      list.push(tpl)
      localStorage.setItem(TEMPLATE_KEY, JSON.stringify(list))
    } catch { /* localStorage 不可用 */ }

    return tpl
  }

  /** 从模板加载任务列表（会中止当前执行） */
  function loadTemplate(template: TaskTemplate) {
    _abort = true
    _running = false
    tasks.value = JSON.parse(JSON.stringify(template.tasks))
    status.value = 'idle'
  }

  /** 获取所有已保存的模板 */
  function getTemplates(): TaskTemplate[] {
    try {
      const raw = localStorage.getItem(TEMPLATE_KEY)
      return raw ? JSON.parse(raw) : []
    } catch { return [] }
  }

  /** 删除指定模板 */
  function deleteTemplate(templateId: string) {
    try {
      const raw = localStorage.getItem(TEMPLATE_KEY)
      if (!raw) return
      const list: TaskTemplate[] = JSON.parse(raw)
      localStorage.setItem(
        TEMPLATE_KEY,
        JSON.stringify(list.filter(x => x.id !== templateId)),
      )
    } catch { /* localStorage 不可用 */ }
  }

  return {
    tasks,
    status,
    runAll,
    pause,
    resume,
    retryTask,
    addTask,
    removeTask,
    reorder,
    saveTemplate,
    loadTemplate,
    getTemplates,
    deleteTemplate,
    topologicalLevels,
  }
}
