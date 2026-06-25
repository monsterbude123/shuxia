/**
 * useTaskOrchestrator 去 mock 后单元测试
 * 覆盖:
 *  - runAll 调用 runTaskBuilder SSE 流，按事件更新任务状态
 *  - task_failed + stop_all → 取消全部
 *  - task_failed + skip_continue → 取消下游
 *  - planFromInstruction 调用 planTask API（非关键词 mock）
 *  - topologicalLevels（snake_case 字段）
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'

// ── mock writing API ──
const mockRunTaskBuilder = vi.fn()
const mockPlanTask = vi.fn()

vi.mock('../api/writing', () => ({
  runTaskBuilder: (...args: unknown[]) => mockRunTaskBuilder(...args),
  planTask: (...args: unknown[]) => mockPlanTask(...args),
}))

import {
  useTaskOrchestrator,
  planFromInstruction,
  topologicalLevels,
  type BuilderTask,
} from './useTaskOrchestrator'

beforeEach(() => {
  mockRunTaskBuilder.mockReset()
  mockPlanTask.mockReset()
})

function makeTask(over: Partial<BuilderTask> = {}): BuilderTask {
  return {
    id: 't1',
    label: '任务',
    agent_id: 'chapter-reviewer',
    instruction: 'do something',
    depends_on: [],
    status: 'pending',
    on_failure: 'stop_all',
    ...over,
  }
}

/** 构造一个 yield 固定 SSE 事件的 async generator */
function makeSSEStream(events: { event: string; data: string }[]) {
  return async function* () {
    for (const e of events) yield e
  }
}

// ── topologicalLevels（snake_case）──

describe('topologicalLevels', () => {
  it('使用 depends_on 字段构建 DAG', () => {
    const tasks: BuilderTask[] = [
      makeTask({ id: 'a', depends_on: [] }),
      makeTask({ id: 'b', depends_on: ['a'] }),
      makeTask({ id: 'c', depends_on: ['a'] }),
      makeTask({ id: 'd', depends_on: ['b', 'c'] }),
    ]
    const levels = topologicalLevels(tasks)
    expect(levels[0]).toContain('a')
    expect(levels[1].sort()).toEqual(['b', 'c'])
    expect(levels[2]).toEqual(['d'])
  })

  it('缺失依赖抛出异常', () => {
    const tasks: BuilderTask[] = [makeTask({ id: 'a', depends_on: ['ghost'] })]
    expect(() => topologicalLevels(tasks)).toThrow(/unknown task/)
  })

  it('检测环', () => {
    const tasks: BuilderTask[] = [
      makeTask({ id: 'a', depends_on: ['b'] }),
      makeTask({ id: 'b', depends_on: ['a'] }),
    ]
    expect(() => topologicalLevels(tasks)).toThrow(/cycle/)
  })
})

// ── runAll 接 SSE ──

describe('useTaskOrchestrator.runAll — SSE 流式', () => {
  it('task_started → running, task_completed → completed', async () => {
    mockRunTaskBuilder.mockImplementationOnce(
      makeSSEStream([
        { event: 'task_started', data: JSON.stringify({ task_id: 't1' }) },
        { event: 'task_completed', data: JSON.stringify({ task_id: 't1', result: { diffs: [] } }) },
        { event: 'all_done', data: '{}' },
      ]),
    )

    const orch = useTaskOrchestrator('novel-1')
    orch.tasks.value = [makeTask({ id: 't1' })]

    orch.runAll()
    await vi.waitFor(() => expect(orch.status.value).toBe('completed'))

    expect(mockRunTaskBuilder).toHaveBeenCalledWith(
      'novel-1',
      expect.arrayContaining([expect.objectContaining({ id: 't1' })]),
    )
    expect(orch.tasks.value[0].status).toBe('completed')
  })

  it('task_failed + stop_all → 失败任务标记 failed，其余 cancelled', async () => {
    mockRunTaskBuilder.mockImplementationOnce(
      makeSSEStream([
        { event: 'task_started', data: JSON.stringify({ task_id: 't1' }) },
        { event: 'task_failed', data: JSON.stringify({ task_id: 't1', error: 'boom' }) },
        { event: 'all_done', data: '{}' },
      ]),
    )

    const orch = useTaskOrchestrator('novel-1')
    orch.tasks.value = [
      makeTask({ id: 't1', on_failure: 'stop_all' }),
      makeTask({ id: 't2', depends_on: ['t1'] }),
    ]

    orch.runAll()
    await vi.waitFor(() => expect(orch.status.value).toBe('failed'))

    expect(orch.tasks.value[0].status).toBe('failed')
    expect(orch.tasks.value[1].status).toBe('cancelled')
  })

  it('task_failed + skip_continue → 仅取消下游，无依赖任务不受影响', async () => {
    mockRunTaskBuilder.mockImplementationOnce(
      makeSSEStream([
        { event: 'task_started', data: JSON.stringify({ task_id: 't1' }) },
        { event: 'task_failed', data: JSON.stringify({ task_id: 't1', error: 'boom' }) },
        { event: 'task_started', data: JSON.stringify({ task_id: 't3' }) },
        { event: 'task_completed', data: JSON.stringify({ task_id: 't3' }) },
        { event: 'all_done', data: '{}' },
      ]),
    )

    const orch = useTaskOrchestrator('novel-1')
    orch.tasks.value = [
      makeTask({ id: 't1', on_failure: 'skip_continue' }),
      makeTask({ id: 't2', depends_on: ['t1'] }),
      makeTask({ id: 't3' }),
    ]

    orch.runAll()
    await vi.waitFor(() => expect(orch.status.value).toBe('failed'))

    expect(orch.tasks.value[0].status).toBe('failed')
    expect(orch.tasks.value[1].status).toBe('cancelled')
    expect(orch.tasks.value[2].status).toBe('completed')
  })
})

// ── planFromInstruction 接 planTask API ──

describe('planFromInstruction — 接 planTask API', () => {
  it('调用 planTask 并返回后端任务列表', async () => {
    mockPlanTask.mockResolvedValueOnce({
      data: {
        tasks: [
          { id: 'be-1', label: '后端任务1', agent_id: 'plot-designer', instruction: '分析', depends_on: [], on_failure: 'stop_all' },
          { id: 'be-2', label: '后端任务2', agent_id: 'style-cop', instruction: '审查', depends_on: ['be-1'], on_failure: 'skip_continue' },
        ],
        plan_summary: '后端拆解',
      },
    })

    const tasks = await planFromInstruction('novel-1', '检查伏笔一致性')
    expect(mockPlanTask).toHaveBeenCalledWith('novel-1', '检查伏笔一致性', undefined)
    expect(tasks).toHaveLength(2)
    expect(tasks[0].id).toBe('be-1')
    expect(tasks[0].agent_id).toBe('plot-designer')
    expect(tasks[1].depends_on).toEqual(['be-1'])
  })

  it('支持 context 参数', async () => {
    mockPlanTask.mockResolvedValueOnce({ data: { tasks: [], plan_summary: '' } })
    await planFromInstruction('novel-1', '修复OOC', { chapter: 3 })
    expect(mockPlanTask).toHaveBeenCalledWith('novel-1', '修复OOC', { chapter: 3 })
  })

  it('后端返回空 tasks 时返回空数组', async () => {
    mockPlanTask.mockResolvedValueOnce({ data: { tasks: [], plan_summary: '' } })
    const tasks = await planFromInstruction('novel-1', '空指令')
    expect(tasks).toEqual([])
  })
})
