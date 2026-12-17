/**
 * The LoRA training can be stopped at its trigger (UCD-771, 2026-12-14).
 *
 * The run is the server's trainer process; the stop is the server's stop route
 * (POST /api/training/stop, with its permission check), reached solely through
 * the trigger in the bar after `.lab-stop` was retired (UCD-780). Held here:
 *
 * - the trigger is cancellable and its press sends that stop, once;
 * - the trigger says "stopping" until the training reports it has ended;
 * - a stop the server could not carry out yet (no trainer process: captions
 *   are being written, or the GPU slot is waited for) is sent again;
 * - a refused stop ends the stopping and says so in the protocol;
 * - a stop pressed while the start request is out is sent once it answered;
 * - leaving the page does not stop the training, which outlives it.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const http = vi.hoisted(() => ({ post: vi.fn(), clientGet: vi.fn(), get: vi.fn() }))
vi.mock('axios', () => ({
  default: {
    create: () => ({
      post: http.post, get: http.clientGet,
      interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
    }),
    get: http.get,
    post: vi.fn(),
  },
}))

import TrainingView from '../TrainingView.vue'
import ShellRun from '@/components/ShellRun.vue'

/** The training's event stream, spoken for by the test. */
class FakeEventSource {
  static made: FakeEventSource[] = []
  onmessage: unknown = null
  onerror: unknown = null
  listeners: Record<string, (e: { data: string }) => void> = {}
  closed = false
  constructor(public url: string) { FakeEventSource.made.push(this) }
  addEventListener(name: string, fn: (e: { data: string }) => void) { this.listeners[name] = fn }
  close() { this.closed = true }
  say(name: string, data: unknown) { this.listeners[name]?.({ data: JSON.stringify(data) }) }
}

let wrapper: VueWrapper | null = null
let statusSays: Record<string, unknown> = {}
let stopAnswers: Array<{ ok: boolean; status: number; body: unknown }> = []

function stopCalls() {
  return (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls.filter(c => String(c[0]).endsWith('/api/training/stop'))
}

beforeEach(() => {
  FakeEventSource.made = []
  statusSays = { is_training: true, project_name: 'doors' }
  stopAnswers = []
  http.post.mockReset()
  http.clientGet.mockReset()
  http.get.mockReset()
  http.get.mockResolvedValue({ data: {} })
  vi.stubGlobal('EventSource', FakeEventSource)
  vi.stubGlobal('fetch', vi.fn((url: string) => {
    const u = String(url)
    if (u.endsWith('/api/training/status')) return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(statusSays) })
    if (u.endsWith('/api/training/stop')) {
      const a = stopAnswers.shift() ?? { ok: true, status: 200, body: { success: true } }
      return Promise.resolve({ ok: a.ok, status: a.status, json: () => Promise.resolve(a.body) })
    }
    return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) })
  }))
  Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:picture'), revokeObjectURL: vi.fn() })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)
  wrapper = shallowMount(TrainingView, {
    global: { plugins: [i18n, pinia], stubs: { ShellRun: true, ColumnFold: true } },
  })
  await flushPromises()
  return wrapper
}

describe('LoRA training — the stop at the trigger', () => {
  it('sends the server\'s stop once and says "stopping" until the training reports its end', async () => {
    const view = await mountView()
    const run = view.findComponent(ShellRun)
    expect(run.props('running')).toBe(true)
    expect(run.props('cancellable')).toBe(true)

    run.vm.$emit('cancel')
    run.vm.$emit('cancel')
    await flushPromises()
    expect(stopCalls()).toHaveLength(1)
    expect(stopCalls()[0]![1]).toEqual({ method: 'POST' })
    expect(run.props('stopping')).toBe(true)
    expect(run.props('running')).toBe(true)

    FakeEventSource.made[0]!.say('status', { is_training: false, error: null })
    await flushPromises()
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
  })

  it('no parallel .lab-stop button stands in the column while training runs', async () => {
    const view = await mountView()
    expect(view.find('.lab-stop').exists()).toBe(false)
    expect(view.findComponent({ name: 'ColumnFold' }).props('disabled')).toBeFalsy()
  })

  it('asks again while the server has no trainer process to stop yet', async () => {
    vi.useFakeTimers()
    const view = await mountView()
    stopAnswers = [
      { ok: true, status: 200, body: { success: false } },
      { ok: true, status: 200, body: { success: true } },
    ]
    view.findComponent(ShellRun).vm.$emit('cancel')
    await flushPromises()
    expect(stopCalls()).toHaveLength(1)
    await vi.advanceTimersByTimeAsync(3000)
    await flushPromises()
    expect(stopCalls()).toHaveLength(2)
    await vi.advanceTimersByTimeAsync(6000)
    expect(stopCalls()).toHaveLength(2)
    expect(view.findComponent(ShellRun).props('stopping')).toBe(true)
  })

  it('a refused stop ends the stopping and says so in the protocol', async () => {
    const view = await mountView()
    stopAnswers = [{ ok: false, status: 403, body: { error: 'Forbidden' } }]
    const run = view.findComponent(ShellRun)
    run.vm.$emit('cancel')
    await flushPromises()
    expect(run.props('stopping')).toBe(false)
    expect(run.props('running')).toBe(true)
    const lines = view.findAll('.log-line').map(l => l.text())
    expect(lines[lines.length - 1]).toBe(`Error: ${i18n.global.t('generationError.withStatus', { status: 403 })}`)
  })

  it('a stop pressed while the start request is out is sent once it has answered', async () => {
    statusSays = { is_training: false }
    const view = await mountView()
    const items = ['001', '002', '003', '004', '005'].map((n) => ({ file: `${n}.png`, caption: 'a door', failed: false }))
    http.post.mockResolvedValueOnce({ data: { token: 't1', running: false, items } })
    http.get.mockResolvedValue({ data: { running: false, items } })
    const input = view.find('input[type="file"]')
    const files = ['a', 'b', 'c', 'd', 'e'].map((n) => new File([new Uint8Array([1])], `${n}.png`, { type: 'image/png' }))
    Object.defineProperty(input.element, 'files', { value: files, configurable: true })
    await input.trigger('change')
    await flushPromises()
    await view.find('input.setting-input').setValue('doors')
    http.clientGet.mockResolvedValueOnce({ data: { can_train: true, card_sufficient: true, total_gb: 96, used_gb: 0,
      free_gb: 96, usage_percent: 0, min_required_gb: 35, recommendation: null } })
    let answerStart: (v: unknown) => void = () => {}
    http.post.mockImplementationOnce(() => new Promise((resolve) => { answerStart = resolve }))

    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    await view.find('.proceed-btn').trigger('click')
    await flushPromises()
    expect(run.props('running')).toBe(true)

    run.vm.$emit('cancel')
    await flushPromises()
    expect(run.props('stopping')).toBe(true)
    expect(stopCalls()).toHaveLength(0)

    answerStart({ status: 200, data: { message: 'Training started' } })
    await flushPromises()
    expect(stopCalls()).toHaveLength(1)
  })

  it('leaving the page does not stop the training', async () => {
    const view = await mountView()
    view.unmount()
    wrapper = null
    await flushPromises()
    expect(stopCalls()).toHaveLength(0)
  })
})
