/**
 * The Diffusion Lab instruments that make one direct run per press can be
 * stopped at their trigger (UCD-771, 2026-12-14): Encoder Fusion, Denoising
 * Archaeology, Attention Cartography, Composable Diffusion, Concept Algebra.
 *
 * Held here for each of them:
 * - the trigger in the bar is cancellable;
 * - the run's request carries an AbortSignal, and the press aborts it (its
 *   stream closes, which the direct route reads as the reader leaving and ends
 *   at ComfyUI and at the GPU service);
 * - the run ends (`running` false, `stopping` false) without an error line,
 *   asks nothing further and records nothing (no card);
 * - a failure that is not a stop still writes its line (so the check above
 *   looks at a line that can appear);
 * - leaving the surface stops the run;
 * - a new run after a stop starts cleanly.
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
vi.mock('vue-router', () => ({
  useRoute: () => ({ path: '/', query: {}, params: {} }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import Surrealizer from '../surrealizer.vue'
import DenoisingArchaeology from '../latent_lab/denoising_archaeology.vue'
import AttentionCartography from '../latent_lab/attention_cartography.vue'
import ComposableDiffusion from '../latent_lab/composable_diffusion.vue'
import ConceptAlgebra from '../latent_lab/concept_algebra.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })
// jsdom draws nothing, so it has no scrolling; the error line asks for it.
Element.prototype.scrollIntoView ??= function () {}

interface Call { body: any; signal?: AbortSignal; resolve: (v: any) => void; reject: (e: unknown) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

/** Every direct run waits until the test answers it; an abort rejects it as the transport does. */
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

const SURFACES = [
  {
    name: 'Encoder Fusion',
    component: Surrealizer,
    fill: () => sessionStorage.setItem('lat_lab_ef_prompt', 'a house by a lake'),
    errorLine: '.ef-err',
  },
  {
    name: 'Denoising Archaeology',
    component: DenoisingArchaeology,
    fill: () => sessionStorage.setItem('lat_lab_da_prompt', 'a house by a lake'),
    errorLine: '.da-err',
  },
  {
    name: 'Attention Cartography',
    component: AttentionCartography,
    fill: () => sessionStorage.setItem('lat_lab_ac_prompt', 'a house by a lake'),
    errorLine: '.ac-err',
  },
  {
    name: 'Composable Diffusion',
    component: ComposableDiffusion,
    fill: () => sessionStorage.setItem('lat_lab_cd_concepts',
      JSON.stringify([{ prompt: 'a tree', weight: 1 }, { prompt: 'a house', weight: 1 }])),
    errorLine: '.lab-prep-err',
  },
  {
    name: 'Concept Algebra',
    component: ConceptAlgebra,
    fill: () => {
      sessionStorage.setItem('lat_lab_ca_promptA', 'King')
      sessionStorage.setItem('lat_lab_ca_promptB', 'Man')
      sessionStorage.setItem('lat_lab_ca_promptC', 'Woman')
    },
    errorLine: '.lab-prep-err',
  },
]

beforeEach(() => {
  calls = []
  sessionStorage.clear()
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  http.get.mockImplementation((url: string) =>
    Promise.resolve({ data: String(url).includes('/entities') ? { entities: [] } : {} }))
  http.post.mockImplementation((url: string) => {
    if (String(url).includes('/record/start')) return Promise.resolve({ data: { session_id: 'sitting-1' } })
    if (String(url).includes('/record/save')) return Promise.resolve({ data: { run_id: 'lab_run_1' } })
    return Promise.resolve({ data: {} })
  })
  // The step readout asks the GPU service once a second while a run is out.
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: false, json: async () => ({}) })))
  holdEveryRun()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  vi.clearAllMocks()
})

async function mountSurface(surface: (typeof SURFACES)[number]) {
  surface.fill()
  wrapper = shallowMount(surface.component as any, {
    global: { plugins: [i18n], provide: { shellFrame: false } },
  })
  await flushPromises()
  return wrapper
}

async function press(view: VueWrapper) {
  const run = view.findComponent(ShellRun)
  expect(run.props('ready')).toBe(true)
  run.vm.$emit('run')
  await flushPromises()
  return run
}

describe.each(SURFACES)('$name — the stop at the trigger', (surface) => {
  it('is offered while the run is out, and the press ends it without an error line or a card', async () => {
    const view = await mountSurface(surface)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)

    await press(view)
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)
    expect(calls[0]!.signal!.aborted).toBe(false)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[0]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    // Nothing further is asked, and nothing is recorded for the stopped run.
    expect(calls).toHaveLength(1)
    expect(recordSaves()).toHaveLength(0)
    // A stop is not a failure.
    expect(view.find(surface.errorLine).exists()).toBe(false)
  })

  it('a failure that is not a stop still writes its line', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const view = await mountSurface(surface)
    await press(view)
    calls[0]!.reject(new Error('Network error: the run stream ended without a result'))
    await flushPromises()
    expect(view.findComponent(ShellRun).props('running')).toBe(false)
    expect(view.find(surface.errorLine).exists()).toBe(true)
  })

  it('leaving the surface stops the run that is out', async () => {
    const view = await mountSurface(surface)
    await press(view)
    expect(calls).toHaveLength(1)
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })

  it('a new run after a stop starts cleanly', async () => {
    const view = await mountSurface(surface)
    const run = await press(view)
    run.vm.$emit('cancel')
    await flushPromises()
    expect(run.props('running')).toBe(false)
    await press(view)
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(2)
    expect(calls[1]!.signal!.aborted).toBe(false)
  })
})

describe('Encoder Fusion — a stop while the picture is fetched lays no card', () => {
  it('aborts the entity fetch and records nothing', async () => {
    let entityCall: { signal?: AbortSignal } | null = null
    http.get.mockImplementation((url: string, config: { signal?: AbortSignal } = {}) => {
      if (String(url).includes('/entities')) {
        return Promise.resolve({ data: { entities: [{ type: 'output_image', filename: 'x.png' }] } })
      }
      // The picture itself is held until the stop aborts it.
      entityCall = config
      return new Promise((_resolve, reject) => {
        config.signal?.addEventListener('abort', () => reject(Object.assign(new Error('canceled'), { name: 'CanceledError' })), { once: true })
      })
    })
    const view = await mountSurface(SURFACES[0]!)
    const run = await press(view)
    calls[0]!.resolve({ status: 200, data: { status: 'success', run_id: 'run-1', media_output: { seed: 7 } } })
    await flushPromises()
    expect(entityCall).not.toBeNull()
    expect(run.props('running')).toBe(true)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(entityCall!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(recordSaves()).toHaveLength(0)
    expect(view.find('.ef-err').exists()).toBe(false)
  })
})
