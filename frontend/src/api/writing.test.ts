/**
 * api/writing.ts 新增 Task/Context/File API + SSE 解析 单元测试
 * 覆盖:
 *  - Task API: planTask / runTaskBuilder / executeTemplate
 *  - Context API: getChapterContext / saveContextSnapshot(novelId, data)
 *  - File API: getFileTree / createFileNode / updateFileNode / deleteFileNode / moveFileNode
 *  - SSE 解析: parseSSEBuffer
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'

// ── mock axios client（vi.hoisted 避免 hoisting 引用问题）──
const { apiMock, fetchMock } = vi.hoisted(() => ({
  apiMock: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    patch: vi.fn(),
    defaults: { baseURL: 'http://127.0.0.1:8765/api' },
  },
  fetchMock: vi.fn(),
}))

vi.mock('./client', () => ({ default: apiMock }))
vi.stubGlobal('fetch', fetchMock)

import {
  planTask,
  runTaskBuilder,
  executeTemplate,
  getChapterContext,
  saveContextSnapshot,
  getFileTree,
  createFileNode,
  updateFileNode,
  deleteFileNode,
  moveFileNode,
  parseSSEBuffer,
  type SSEEvent,
} from './writing'

beforeEach(() => {
  apiMock.get.mockReset()
  apiMock.post.mockReset()
  apiMock.put.mockReset()
  apiMock.delete.mockReset()
  apiMock.patch.mockReset()
  fetchMock.mockReset()
})

// ── Task API ──

describe('Task API', () => {
  describe('planTask', () => {
    it('POST /writing/{novelId}/task/plan 携带 instruction', async () => {
      apiMock.post.mockResolvedValueOnce({ data: { tasks: [], plan_summary: '' } })
      await planTask('novel-1', '检查伏笔')
      expect(apiMock.post).toHaveBeenCalledWith(
        '/writing/novel-1/task/plan',
        { instruction: '检查伏笔', context: undefined },
      )
    })

    it('携带 context 参数', async () => {
      apiMock.post.mockResolvedValueOnce({ data: { tasks: [], plan_summary: '' } })
      await planTask('novel-1', '修复OOC', { chapter: 3 })
      expect(apiMock.post).toHaveBeenCalledWith(
        '/writing/novel-1/task/plan',
        { instruction: '修复OOC', context: { chapter: 3 } },
      )
    })
  })

  describe('runTaskBuilder', () => {
    it('返回 AsyncGenerator 并调用 fetch 到 task/builder/run', async () => {
      const sseBody = 'event: task_started\ndata: {"task_id":"t1"}\n\nevent: all_done\ndata: {}\n\n'
      const encoder = new TextEncoder()
      fetchMock.mockResolvedValueOnce({
        ok: true,
        body: new ReadableStream({
          start(controller) {
            controller.enqueue(encoder.encode(sseBody))
            controller.close()
          },
        }),
      })

      const gen = runTaskBuilder('novel-1', [
        { id: 't1', label: '任务1', agent_id: 'chapter-reviewer', instruction: '扫描', depends_on: [], status: 'pending', on_failure: 'stop_all' },
      ])

      const events: SSEEvent[] = []
      for await (const ev of gen) events.push(ev)

      expect(fetchMock).toHaveBeenCalledTimes(1)
      const [url, init] = fetchMock.mock.calls[0]
      expect(String(url)).toBe('http://127.0.0.1:8765/api/writing/novel-1/task/builder/run')
      expect(init.method).toBe('POST')
      expect(events).toHaveLength(2)
      expect(events[0].event).toBe('task_started')
      expect(events[0].data).toBe('{"task_id":"t1"}')
      expect(events[1].event).toBe('all_done')
    })
  })

  describe('executeTemplate', () => {
    it('返回 AsyncGenerator 并调用 fetch 到 task/templates/{id}/execute', async () => {
      const sseBody = 'event: task_completed\ndata: {"task_id":"t1"}\n\n'
      const encoder = new TextEncoder()
      fetchMock.mockResolvedValueOnce({
        ok: true,
        body: new ReadableStream({
          start(controller) {
            controller.enqueue(encoder.encode(sseBody))
            controller.close()
          },
        }),
      })

      const gen = executeTemplate('novel-1', 'tpl-9')
      const events: SSEEvent[] = []
      for await (const ev of gen) events.push(ev)

      const [url, init] = fetchMock.mock.calls[0]
      expect(String(url)).toBe('http://127.0.0.1:8765/api/writing/novel-1/task/templates/tpl-9/execute')
      expect(init.method).toBe('POST')
      expect(events[0].event).toBe('task_completed')
    })
  })
})

// ── Context API ──

describe('Context API', () => {
  describe('getChapterContext', () => {
    it('GET /writing/{novelId}/chapter/{n}/context', async () => {
      apiMock.get.mockResolvedValueOnce({ data: { t0_hard: {}, full_prompt: '' } })
      await getChapterContext('novel-1', 5)
      expect(apiMock.get).toHaveBeenCalledWith('/writing/novel-1/chapter/5/context')
    })
  })

  describe('saveContextSnapshot (novel 级)', () => {
    it('POST /writing/{novelId}/context/snapshots', async () => {
      apiMock.post.mockResolvedValueOnce({ data: { snapshot_id: 's1', created_at: 'now' } })
      await saveContextSnapshot('novel-1', { characters: [], foreshadows: [] })
      expect(apiMock.post).toHaveBeenCalledWith(
        '/writing/novel-1/context/snapshots',
        { characters: [], foreshadows: [] },
      )
    })
  })
})

// ── File API ──

describe('File API', () => {
  it('getFileTree → GET /writing/{novelId}/files/tree', async () => {
    apiMock.get.mockResolvedValueOnce({ data: [] })
    await getFileTree('novel-1')
    expect(apiMock.get).toHaveBeenCalledWith('/writing/novel-1/files/tree')
  })

  it('createFileNode → POST /writing/{novelId}/files', async () => {
    apiMock.post.mockResolvedValueOnce({ data: { id: 'f1' } })
    await createFileNode('novel-1', { name: 'chap.md', parent_id: null, kind: 'file' })
    expect(apiMock.post).toHaveBeenCalledWith(
      '/writing/novel-1/files',
      { name: 'chap.md', parent_id: null, kind: 'file' },
    )
  })

  it('updateFileNode → PUT /writing/{novelId}/files/{id}', async () => {
    apiMock.put.mockResolvedValueOnce({ data: { id: 'f1' } })
    await updateFileNode('novel-1', 'f1', { name: 'renamed.md' })
    expect(apiMock.put).toHaveBeenCalledWith('/writing/novel-1/files/f1', { name: 'renamed.md' })
  })

  it('deleteFileNode → DELETE /writing/{novelId}/files/{id}', async () => {
    apiMock.delete.mockResolvedValueOnce({ data: { success: true } })
    await deleteFileNode('novel-1', 'f1')
    expect(apiMock.delete).toHaveBeenCalledWith('/writing/novel-1/files/f1')
  })

  it('moveFileNode → POST /writing/{novelId}/files/{id}/move', async () => {
    apiMock.post.mockResolvedValueOnce({ data: { success: true } })
    await moveFileNode('novel-1', 'f1', 'parent-2')
    expect(apiMock.post).toHaveBeenCalledWith(
      '/writing/novel-1/files/f1/move',
      { new_parent_id: 'parent-2' },
    )
  })
})

// ── SSE 解析 ──

describe('parseSSEBuffer', () => {
  it('解析单个完整事件', () => {
    const buf = 'event: task_started\ndata: {"task_id":"t1"}\n\n'
    const { events, rest } = parseSSEBuffer(buf)
    expect(events).toHaveLength(1)
    expect(events[0].event).toBe('task_started')
    expect(events[0].data).toBe('{"task_id":"t1"}')
    expect(rest).toBe('')
  })

  it('解析多个事件', () => {
    const buf = 'event: a\ndata: 1\n\nevent: b\ndata: 2\n\n'
    const { events, rest } = parseSSEBuffer(buf)
    expect(events).toHaveLength(2)
    expect(events[0].event).toBe('a')
    expect(events[1].event).toBe('b')
    expect(rest).toBe('')
  })

  it('多行 data 用换行拼接', () => {
    const buf = 'event: msg\ndata: line1\ndata: line2\n\n'
    const { events } = parseSSEBuffer(buf)
    expect(events[0].data).toBe('line1\nline2')
  })

  it('未完成事件保留在 rest 中', () => {
    const buf = 'event: a\ndata: 1\n\nevent: b\ndata: 2'
    const { events, rest } = parseSSEBuffer(buf)
    expect(events).toHaveLength(1)
    expect(events[0].event).toBe('a')
    expect(rest).toBe('event: b\ndata: 2')
  })

  it('缺省 event 字段默认为 message', () => {
    const buf = 'data: hello\n\n'
    const { events } = parseSSEBuffer(buf)
    expect(events[0].event).toBe('message')
    expect(events[0].data).toBe('hello')
  })

  it('忽略注释行（以:开头）', () => {
    const buf = ': keepalive\n\nevent: a\ndata: 1\n\n'
    const { events } = parseSSEBuffer(buf)
    expect(events).toHaveLength(1)
    expect(events[0].event).toBe('a')
  })
})
