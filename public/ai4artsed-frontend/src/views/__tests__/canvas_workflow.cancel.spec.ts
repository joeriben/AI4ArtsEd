/**
 * The Canvas: while a run is out, the trigger stops it.
 *
 * For a batch (UCD-771, 2026-12-14) the press is the batch's own abort (POST
 * /api/canvas/abort-batch), which the server reads before each run and after
 * each node. For a single run (UCD-965, 2026-12-28) it ends the job the server
 * runs it as (POST /api/canvas/runs/<id>/cancel). Held here:
 *
 * - the trigger is cancellable while a run is out, and not otherwise;
 * - the press sends the one stop that fits the run, once, and says "stopping"
 *   until the run's stream has ended; the run ends without an error;
 * - a single run keeps what had finished and shows it at once;
 * - a press before the batch has its id sends nothing and can be repeated; one
 *   before the single run has its id goes out as soon as it has;
 * - a stop the server did not take gives the trigger back.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import FlowRunButton from '@/components/FlowRunButton.vue'
import { useCanvasStore } from '@/stores/canvas'
import CanvasWorkflowView from '../canvas_workflow.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

let wrapper: VueWrapper | null = null
interface Stream { push: (frame: string) => void; end: () => void }
let batch: Stream | null = null
let single: Stream | null = null
let cancelAnswer: { ok: boolean; status: number } = { ok: true, status: 200 }

function openStream(hold: (stream: Stream) => void) {
  const encoder = new TextEncoder()
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      hold({
        push: (frame) => controller.enqueue(encoder.encode(frame)),
        end: () => controller.close(),
      })
    },
  })
  return Promise.resolve({ ok: true, status: 200, statusText: 'OK', body })
}

function fetchCalls(path: string) {
  return (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls.filter(c => String(c[0]).endsWith(path))
}

beforeEach(() => {
  batch = null
  single = null
  cancelAnswer = { ok: true, status: 200 }
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn((url: string) => {
    const u = String(url)
    if (u.endsWith('/api/canvas/execute-batch')) return openStream((s) => { batch = s })
    if (u.endsWith('/api/canvas/execute-stream')) return openStream((s) => { single = s })
    if (u.endsWith('/cancel')) return Promise.resolve({ ...cancelAnswer, json: () => Promise.resolve({}) })
    if (u.endsWith('/api/canvas/abort-batch')) {
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ success: true }), text: () => Promise.resolve('') })
    }
    return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}), text: () => Promise.resolve('') })
  }))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
})

async function mountCanvas() {
  wrapper = shallowMount(CanvasWorkflowView, { global: { plugins: [i18n] } })
  await flushPromises()
  return wrapper
}

describe('Canvas — the trigger stops a running batch', () => {
  it('is cancellable only while a batch runs, and its press aborts that batch', async () => {
    const view = await mountCanvas()
    const store = useCanvasStore()
    const trigger = () => view.findComponent(FlowRunButton)
    expect(trigger().props('cancellable')).toBe(false)

    void store.executeBatch(3)
    await flushPromises()
    batch!.push(`event: batch_started\ndata: ${JSON.stringify({ batch_id: 'batch_1', total_runs: 3 })}\n\n`)
    await flushPromises()
    expect(trigger().props('running')).toBe(true)
    expect(trigger().props('cancellable')).toBe(true)

    trigger().vm.$emit('cancel')
    trigger().vm.$emit('cancel')
    await flushPromises()
    const aborts = fetchCalls('/api/canvas/abort-batch')
    expect(aborts).toHaveLength(1)
    expect(JSON.parse(String((aborts[0]![1] as RequestInit).body))).toEqual({ batch_id: 'batch_1' })
    expect(trigger().props('stopping')).toBe(true)

    batch!.push(`event: batch_aborted\ndata: ${JSON.stringify({ batch_id: 'batch_1', aborted_at_run: 1, completed_runs: 1 })}\n\n`)
    batch!.end()
    await flushPromises()
    expect(trigger().props('running')).toBe(false)
    expect(trigger().props('stopping')).toBe(false)
    expect(store.error).toBeNull()
  })

  it('a press before the batch has its id sends nothing and can be repeated', async () => {
    const view = await mountCanvas()
    const store = useCanvasStore()
    const trigger = () => view.findComponent(FlowRunButton)
    void store.executeBatch(2)
    await flushPromises()

    trigger().vm.$emit('cancel')
    await flushPromises()
    expect(fetchCalls('/api/canvas/abort-batch')).toHaveLength(0)
    expect(trigger().props('stopping')).toBe(false)

    batch!.push(`event: batch_started\ndata: ${JSON.stringify({ batch_id: 'batch_2' })}\n\n`)
    await flushPromises()
    trigger().vm.$emit('cancel')
    await flushPromises()
    expect(fetchCalls('/api/canvas/abort-batch')).toHaveLength(1)
    batch!.end()
    await flushPromises()
  })
})

const RUN = 'run_9_canvas'
const CANCEL = `/api/canvas/runs/${RUN}/cancel`

function event(type: string, data: unknown, id?: number) {
  return `${id === undefined ? '' : `id: ${id}\n`}event: ${type}\ndata: ${JSON.stringify(data)}\n\n`
}

/** A board that runs: a text and its translation, and a collector. */
function runnableBoard(store: ReturnType<typeof useCanvasStore>) {
  store.loadWorkflow({
    id: 'w', name: 'Stop', nodes: [
      { id: 'in', type: 'input', x: 0, y: 0, promptText: 'ein roter Kreis' },
      { id: 'tr', type: 'translation', x: 200, y: 0, llmModel: 'local/stub' },
      { id: 'tr2', type: 'translation', x: 400, y: 0, llmModel: 'local/stub' },
      { id: 'all', type: 'collector', x: 600, y: 0 },
    ],
    connections: [
      { sourceId: 'in', targetId: 'tr' }, { sourceId: 'tr', targetId: 'tr2' },
      { sourceId: 'tr2', targetId: 'all' },
    ],
  } as never)
}

const FINISHED = {
  results: {
    in: { type: 'input', output: 'ein roter Kreis', error: null },
    tr: { type: 'translation', output: 'a red circle', error: null },
  },
  collectorOutput: [], cardMeta: {}, executionOrder: ['in', 'tr'], run_id: RUN,
}

describe('Canvas — the trigger stops a running single run', () => {
  async function running() {
    const view = await mountCanvas()
    const store = useCanvasStore()
    runnableBoard(store)
    await flushPromises()
    expect(store.workflowProblems).toEqual([])
    const trigger = () => view.findComponent(FlowRunButton)
    expect(trigger().props('cancellable')).toBe(false)
    trigger().vm.$emit('click')
    await flushPromises()
    return { store, trigger }
  }

  it('ends the job, keeps what had finished and reports no error', async () => {
    const { store, trigger } = await running()
    single!.push(event('run_started', { run_id: RUN }))
    single!.push(event('started', { total_nodes: 4 }))
    single!.push(event('progress', { node_id: 'tr2', node_type: 'translation', status: 'executing', message: '…' }, 4))
    await flushPromises()
    expect(trigger().props('running')).toBe(true)
    expect(trigger().props('cancellable')).toBe(true)

    trigger().vm.$emit('cancel')
    trigger().vm.$emit('cancel')
    await flushPromises()
    expect(fetchCalls(CANCEL)).toHaveLength(1)
    expect((fetchCalls(CANCEL)[0]![1] as RequestInit).method).toBe('POST')
    expect(fetchCalls('/api/canvas/abort-batch')).toHaveLength(0)
    expect(trigger().props('stopping')).toBe(true)
    expect(trigger().props('running')).toBe(true)

    single!.push(event('cancelled', FINISHED, 5))
    await flushPromises()
    expect(trigger().props('running')).toBe(false)
    expect(trigger().props('stopping')).toBe(false)
    expect(trigger().props('cancellable')).toBe(false)
    expect(trigger().props('ready')).toBe(true)
    expect(store.error).toBeNull()
    expect(Object.keys(store.executionResults)).toEqual(['in', 'tr'])
    expect(store.activeNodeId).toBeNull()
    expect(store.executionState?.status).toBe('interrupted')
  })

  it('a press before the run has its id goes out with the id', async () => {
    const { store, trigger } = await running()
    trigger().vm.$emit('cancel')
    await flushPromises()
    expect(fetchCalls('/cancel')).toHaveLength(0)
    expect(trigger().props('stopping')).toBe(true)

    single!.push(event('run_started', { run_id: RUN }))
    await flushPromises()
    expect(fetchCalls(CANCEL)).toHaveLength(1)
    single!.push(event('cancelled', { ...FINISHED, results: {}, executionOrder: [] }, 0))
    await flushPromises()
    expect(trigger().props('running')).toBe(false)
    expect(store.error).toBeNull()
  })

  it('gives the trigger back where the server did not take the stop', async () => {
    const { store, trigger } = await running()
    cancelAnswer = { ok: false, status: 403 }
    single!.push(event('run_started', { run_id: RUN }))
    await flushPromises()
    trigger().vm.$emit('cancel')
    await flushPromises()
    expect(trigger().props('stopping')).toBe(false)
    expect(trigger().props('cancellable')).toBe(true)
    cancelAnswer = { ok: true, status: 200 }
    trigger().vm.$emit('cancel')
    await flushPromises()
    expect(fetchCalls(CANCEL)).toHaveLength(2)
    single!.push(event('cancelled', FINISHED, 1))
    await flushPromises()
    expect(store.error).toBeNull()
  })

  it('a run that ended by itself while the stop was on its way stands as it ended', async () => {
    const { store, trigger } = await running()
    single!.push(event('run_started', { run_id: RUN }))
    await flushPromises()
    trigger().vm.$emit('cancel')
    single!.push(event('complete', FINISHED, 1))
    await flushPromises()
    expect(trigger().props('running')).toBe(false)
    expect(trigger().props('stopping')).toBe(false)
    expect(store.executionState?.status).toBe('completed')
  })
})
