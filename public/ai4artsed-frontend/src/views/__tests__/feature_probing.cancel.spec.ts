/**
 * Dimension Explorer (feature_probing.vue) can be stopped at its two numbered
 * triangles (UCD-771, 2026-12-14).
 *
 * ▶ 1 measures and makes prompt A's picture; ▶ 2 makes prompt B's picture
 * where none stands, then the mix. Held here:
 * - both triangles are cancellable, and `cancel` names the step whose run is out;
 * - the press aborts the request that is out (its stream closes, which the
 *   direct route reads as the reader leaving);
 * - the run ends without an error line and records nothing for the stopped
 *   picture; what was made before the stop stays recorded;
 * - a stop during prompt B's picture starts no mix;
 * - leaving the surface stops the run.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const http = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), direct: vi.fn(), stream: vi.fn() }))

vi.mock('axios', () => {
  const client: Record<string, unknown> = {
    get: (...args: unknown[]) => http.get(...args),
    post: (...args: unknown[]) => http.post(...args),
    isAxiosError: () => false,
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
    defaults: { headers: { common: {} } },
  }
  client.create = () => client
  return { default: client, ...client }
})
vi.mock('@/services/directRun', async (original) => ({
  ...(await original<typeof import('@/services/directRun')>()),
  postDirectRun: (...args: unknown[]) => http.direct(...args),
  postStreamedRun: (...args: unknown[]) => http.stream(...args),
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun, { type ShellRunStep } from '@/components/ShellRun.vue'
import FeatureProbing from '../latent_lab/feature_probing.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

interface Call { body: any; signal?: AbortSignal; resolve: (v: any) => void; reject: (e: unknown) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

function holdEveryRun() {
  http.direct.mockImplementation((body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ body, signal: opts.signal, resolve, reject })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

function recordSaves() {
  return http.post.mock.calls.filter(c => String(c[0]).includes('/record/save'))
}

/** A measurement with enough ranked dimensions for the default range (13..1156). */
function measured() {
  const dims = Array.from({ length: 40 }, (_, i) => i)
  return {
    status: 200,
    data: {
      status: 'success',
      media_output: { seed: 7 },
      probing_data: { image_base64: 'AAAA', top_dims: dims, top_values: dims.map(i => 1 - i / 100) },
    },
  }
}

const picture = { status: 200, data: { status: 'success', media_output: { seed: 7 }, probing_data: { image_base64: 'BBBB' } } }

beforeEach(() => {
  calls = []
  sessionStorage.clear()
  sessionStorage.setItem('lat_lab_fp_promptA', 'a red chair in a classroom')
  sessionStorage.setItem('lat_lab_fp_promptB', 'a blue chair in a classroom')
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  http.get.mockResolvedValue({ data: {} })
  http.post.mockImplementation((url: string) => {
    if (String(url).includes('/record/start')) return Promise.resolve({ data: { session_id: 'sitting-1' } })
    if (String(url).includes('/record/save')) return Promise.resolve({ data: { run_id: `lab_${recordSaves().length}` } })
    return Promise.resolve({ data: {} })
  })
  holdEveryRun()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.restoreAllMocks()
  vi.clearAllMocks()
})

async function mountSurface() {
  wrapper = shallowMount(FeatureProbing, { global: { plugins: [i18n], provide: { shellFrame: false } } })
  await flushPromises()
  return wrapper
}

const steps = (view: VueWrapper) => view.findComponent(ShellRun).props('steps') as ShellRunStep[]

/** ▶ 1 measured and its picture kept, so ▶ 2 is ready. */
async function measure(view: VueWrapper) {
  view.findComponent(ShellRun).vm.$emit('run', 0)
  await flushPromises()
  calls.at(-1)!.resolve(measured())
  await flushPromises()
  expect(steps(view)[1]!.ready).toBe(true)
}

describe('Dimension Explorer — the stop at the numbered triangles', () => {
  it('▶ 1: both triangles are cancellable; the press on ▶ 1 ends the measurement quietly', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    expect(steps(view).map(s => s.cancellable)).toEqual([true, true])

    run.vm.$emit('run', 0)
    await flushPromises()
    expect(steps(view)[0]!.running).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)

    // A cancel naming the step that is not out stops nothing.
    run.vm.$emit('cancel', 1)
    await flushPromises()
    expect(calls[0]!.signal!.aborted).toBe(false)

    run.vm.$emit('cancel', 0)
    await flushPromises()
    expect(calls[0]!.signal!.aborted).toBe(true)
    expect(steps(view)[0]!.running).toBe(false)
    expect(steps(view)[0]!.stopping).toBe(false)
    expect(run.props('running')).toBe(false)
    expect(calls).toHaveLength(1)
    expect(recordSaves()).toHaveLength(0)
    expect(view.find('.lab-prep-err').exists()).toBe(false)
  })

  it('a failure that is not a stop still writes its line', async () => {
    const view = await mountSurface()
    view.findComponent(ShellRun).vm.$emit('run', 0)
    await flushPromises()
    calls[0]!.reject(new Error('Network error: the run stream ended without a result'))
    await flushPromises()
    expect(view.find('.lab-prep-err').exists()).toBe(true)
  })

  it('▶ 2: a stop during prompt B\'s picture starts no mix', async () => {
    const view = await mountSurface()
    await measure(view)
    expect(recordSaves()).toHaveLength(1)
    const run = view.findComponent(ShellRun)

    run.vm.$emit('run', 1)
    await flushPromises()
    expect(steps(view)[1]!.running).toBe(true)
    expect(calls).toHaveLength(2)
    // Prompt B's own picture: the prompts swapped.
    expect(calls[1]!.body.prompt).toBe('a blue chair in a classroom')

    run.vm.$emit('cancel', 1)
    await flushPromises()
    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(steps(view)[1]!.running).toBe(false)
    expect(steps(view)[1]!.stopping).toBe(false)
    // No mix, nothing recorded beyond the measurement, no line.
    expect(calls).toHaveLength(2)
    expect(recordSaves()).toHaveLength(1)
    expect(view.find('.lab-prep-err').exists()).toBe(false)
  })

  it('▶ 2: a stop during the mix keeps prompt B\'s picture and records no mix', async () => {
    const view = await mountSurface()
    await measure(view)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run', 1)
    await flushPromises()
    calls[1]!.resolve(picture)
    await flushPromises()
    expect(recordSaves()).toHaveLength(2)
    expect(calls).toHaveLength(3)
    expect(calls[2]!.body.transfer_dims?.length).toBeGreaterThan(0)

    run.vm.$emit('cancel', 1)
    await flushPromises()
    expect(calls[2]!.signal!.aborted).toBe(true)
    expect(steps(view)[1]!.running).toBe(false)
    expect(recordSaves()).toHaveLength(2)
    expect(calls).toHaveLength(3)
    expect(view.find('.lab-prep-err').exists()).toBe(false)
  })

  it('leaving the surface stops the run that is out', async () => {
    const view = await mountSurface()
    view.findComponent(ShellRun).vm.$emit('run', 0)
    await flushPromises()
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })
})
