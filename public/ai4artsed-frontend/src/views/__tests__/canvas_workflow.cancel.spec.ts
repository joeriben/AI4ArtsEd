/**
 * The Canvas: while a batch runs, the trigger stops it (UCD-771, 2026-12-14).
 *
 * The trigger's press is the batch's own abort (POST /api/canvas/abort-batch),
 * which the server reads before each run and after each node. A single run is
 * not stopped from the trigger: the store keeps no handle on it and the server
 * runs it as a background job (stores/canvas.ts, services/canvas_run_service.py).
 * Held here:
 *
 * - the trigger is cancellable while a batch runs, and not otherwise;
 * - the press sends the abort for that batch, once, and says "stopping" until
 *   the batch's stream has ended; the batch ends without an error;
 * - a press before the batch has its id sends nothing and can be repeated.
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
let batch: { push: (frame: string) => void; end: () => void } | null = null

function fetchCalls(path: string) {
  return (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls.filter(c => String(c[0]).endsWith(path))
}

beforeEach(() => {
  batch = null
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn((url: string) => {
    const u = String(url)
    if (u.endsWith('/api/canvas/execute-batch')) {
      const encoder = new TextEncoder()
      const body = new ReadableStream<Uint8Array>({
        start(controller) {
          batch = {
            push: (frame) => controller.enqueue(encoder.encode(frame)),
            end: () => controller.close(),
          }
        },
      })
      return Promise.resolve({ ok: true, status: 200, statusText: 'OK', body })
    }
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
