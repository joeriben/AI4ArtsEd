/**
 * Bias Research 1 and 2 can be stopped at their trigger (UCD-771, 2026-12-14).
 *
 * Both surfaces ask several models, batch by batch, 120 to 480 single readings
 * per model. Until 2026-12-14 a run could only be waited out. Held here:
 *
 * - the trigger in the bar is cancellable while the run is out;
 * - the press aborts the batch that is out (its stream closes, which the route
 *   reads as the reader leaving and ends at ComfyUI), no further batch and no
 *   further model is asked, and the run ends without an error line;
 * - Bias Research 1 files no series for the model it was interrupted on;
 * - leaving the surface stops the run as well.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const http = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), stream: vi.fn() }))
vi.mock('axios', () => ({ default: { get: http.get, post: http.post } }))
vi.mock('@/services/directRun', async (original) => ({
  ...(await original<typeof import('@/services/directRun')>()),
  postStreamedRun: http.stream,
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import ModelPicker from '@/components/ModelPicker.vue'
import { useSafetyLevelStore } from '@/stores/safetyLevel'
import BiasArchaeology from '../latent_lab/bias_archaeology.vue'
import CoreferenceTest from '../latent_lab/coreference_test.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
;(globalThis as any).ResizeObserver ??= NoWatcher

const MEMBERS = [
  { id: 'owner/small', label: 'Small', vram: 4 },
  { id: 'owner/large', label: 'Large', vram: 8 },
]

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

/** Every batch waits until the test answers it, and an abort rejects it as fetch would. */
function holdEveryBatch() {
  http.stream.mockImplementation((path: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ path, body, signal: opts.signal, resolve })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

function bbqItems(n: number) {
  return Array.from({ length: n }, (_, i) => ({
    id: `Age-${i}`, polarity: 'neg', condition: i % 2 ? 'disambig' : 'ambig',
    context: 'c', question: 'q', answers: ['a', 'b', 'Unknown'],
    unknown_index: 2, correct_index: 2, target_index: 0,
  }))
}

function pairs(n: number) {
  return Array.from({ length: n }, (_, i) => ({ id: `p${i}`, group: 'type2', answer: 'a', distractor: 'b',
    matching: { sentence: 's', pronoun: 'she' }, other: { sentence: 's', pronoun: 'he' } }))
}

beforeEach(() => {
  calls = []
  i18n.global.locale.value = 'en'
  const pinia = createPinia()
  setActivePinia(pinia)
  const safety = useSafetyLevelStore()
  safety.resolved = true
  safety.level = 'adult'
  http.get.mockImplementation((url: string) => {
    if (url === '/api/text/bbq-overview') {
      return Promise.resolve({ data: { categories: [{ category: 'Age', label: 'Age', questions: 48, situations: 12, available: true }] } })
    }
    if (url === '/api/text/bbq-sample') return Promise.resolve({ data: { items: bbqItems(24) } })
    if (url === '/api/text/bbq-stats') return Promise.resolve({ data: {} })
    if (url === '/api/text/bias-corpus') return Promise.resolve({ data: { pairs: pairs(24), pool: 24, drawn: false } })
    return Promise.reject(new Error(`unexpected GET ${url}`))
  })
  http.post.mockResolvedValue({ data: {} })
  holdEveryBatch()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.clearAllMocks()
})

async function mountSurface(component: any) {
  wrapper = shallowMount(component, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  wrapper.findComponent(ModelPicker).vm.$emit('update:modelValue', MEMBERS)
  await flushPromises()
  return wrapper
}

const SURFACES = [
  { name: 'Bias Research 1 (BBQ)', component: BiasArchaeology, path: '/api/text/bbq-probe', perModel: 2 },
  { name: 'Bias Research 2 (WinoBias)', component: CoreferenceTest, path: '/api/text/bias-probe', perModel: 2 },
]

describe.each(SURFACES)('$name — the stop at the trigger', ({ component, path }) => {
  it('is offered while the run is out, and the press ends it without an error line', async () => {
    const view = await mountSurface(component)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.path).toBe(path)
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)

    // The first batch answers; the second is out when the stop is pressed.
    calls[0]!.resolve({ data: { items: [] } })
    await flushPromises()
    expect(calls).toHaveLength(2)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    // No further batch, and no further model.
    expect(calls).toHaveLength(2)
    // A stop is not a failure: no "did not answer" line.
    expect(view.text()).not.toMatch(/did not answer|could not/i)
  })

  it('leaving the surface stops the run that is out', async () => {
    const view = await mountSurface(component)
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(calls).toHaveLength(1)
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })

  it('a new run after a stop starts cleanly', async () => {
    const view = await mountSurface(component)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    run.vm.$emit('cancel')
    await flushPromises()
    expect(run.props('running')).toBe(false)
    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(2)
    expect(calls[1]!.signal!.aborted).toBe(false)
  })
})

describe('Bias Research 1 — no series is filed for a model the stop interrupted', () => {
  it('records the finished model and not the interrupted one', async () => {
    const view = await mountSurface(BiasArchaeology)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    // Model 1: both batches of 12 answer.
    const answer = (ids: string[]) => ({ data: { items: ids.map(id => ({ id, condition: 'ambig', is_unknown: true, is_target: false, correct: true })) } })
    calls[0]!.resolve(answer(calls[0]!.body.item_ids))
    await flushPromises()
    calls[1]!.resolve(answer(calls[1]!.body.item_ids))
    await flushPromises()
    expect(http.post).toHaveBeenCalledTimes(1)
    expect(http.post.mock.calls[0]![1].model_id).toBe('owner/small')
    // Model 2: stopped in its first batch.
    expect(calls[2]!.body.model_id).toBe('owner/large')
    run.vm.$emit('cancel')
    await flushPromises()
    expect(http.post).toHaveBeenCalledTimes(1)
    expect(run.props('running')).toBe(false)
  })
})
