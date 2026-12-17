/**
 * Language Understanding, Model Comparison and Image Understanding can be
 * stopped at their trigger (UCD-771, 2026-12-14).
 *
 * Each press runs a gate and then one generation (or one reading) per column,
 * and until 2026-12-14 only leaving the page ended it. Held here:
 *
 * - the trigger is cancellable;
 * - a stop at the gate aborts it, and nothing further is sent;
 * - a stop while the columns run aborts the generation (the reading) that is
 *   out through the column's own controller, starts no further column, ends
 *   the run without an error line and without a failed column, and writes no
 *   comparison context into the runs that came back;
 * - Model Comparison stops a Commons lookup that is still out;
 * - Image Understanding keeps what a reading wrote before the stop, marked
 *   as stopped in its quiet note;
 * - leaving the surface aborts what is out.
 *
 * Nothing here reaches the network: the streamed transport, the generation
 * stream and fetch are stand-ins, and every child component is stubbed.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const net = vi.hoisted(() => ({ stream: vi.fn(), gen: vi.fn(), get: vi.fn(), post: vi.fn(), fetch: vi.fn() }))

vi.mock('axios', () => {
  const client: Record<string, unknown> = {
    get: (...a: unknown[]) => net.get(...a),
    post: (...a: unknown[]) => net.post(...a),
    isAxiosError: () => false,
    interceptors: { request: { use: () => 0 }, response: { use: () => 0 } },
    defaults: { headers: { common: {} } },
  }
  client.create = () => client
  return { default: client, ...client }
})
vi.mock('@/services/directRun', async (original) => ({
  ...(await original<typeof import('@/services/directRun')>()),
  postStreamedRun: (...a: unknown[]) => net.stream(...a),
}))
vi.mock('@/composables/useGenerationStream', async (original) => {
  const real = await original<typeof import('@/composables/useGenerationStream')>()
  const { ref } = await import('vue')
  return {
    ...real,
    useGenerationStream: () => ({
      isExecuting: ref(false),
      generationProgress: ref(0),
      previewImage: ref(null),
      modelMeta: ref(null),
      stage4DurationMs: ref(0),
      executeWithStreaming: (params: unknown, opts: unknown) => net.gen(params, opts),
    }),
  }
})

import ShellRun from '@/components/ShellRun.vue'
import MediaGridCell from '@/components/MediaGridCell.vue'
import MediaInputBox from '@/components/MediaInputBox.vue'
import WikimediaFoundRow from '@/components/WikimediaFoundRow.vue'
import { RunAbortedError } from '@/services/directRun'
import LanguageComparison from '../compare/language_comparison.vue'
import ModelComparison from '../compare/model_comparison.vue'
import VlmAnalysisComparison from '../compare/vlm_analysis_comparison.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let streams: Call[] = []
let gens: Call[] = []
let readings: { body: any; signal?: AbortSignal; push: (ev: unknown) => void }[] = []
let holdGate = false
let holdLookup = false
let wrapper: VueWrapper | null = null

/** A streamed call that waits for the test; an abort rejects it as the transport does. */
function heldStream(path: string, body: any, opts: { signal?: AbortSignal } = {}) {
  return new Promise((resolve, reject) => {
    if (opts.signal?.aborted) return reject(new RunAbortedError())
    streams.push({ path, body, signal: opts.signal, resolve })
    opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
  })
}

function answerStream(path: string, body: any, opts: { signal?: AbortSignal } = {}) {
  if (path === '/api/schema/pipeline/stage2') {
    if (holdGate) return heldStream(path, body, opts)
    return Promise.resolve({ status: 200, data: { success: true, stage2_result: body.input_text } })
  }
  if (path === '/api/schema/pipeline/translate') {
    return Promise.resolve({ status: 200, data: { status: 'success', translated_text: `[${body.target_language}] ${body.text}` } })
  }
  if (path === '/api/commons/lookup' && holdLookup) return heldStream(path, body, opts)
  return Promise.resolve({ status: 200, data: { state: 'nothing_found', images: [] } })
}

/** A generation that waits for the test; an abort resolves it as 'cancelled', as the stream does. */
function heldGeneration(params: any, opts: { signal?: AbortSignal } = {}) {
  return new Promise((resolve) => {
    if (opts.signal?.aborted) return resolve({ status: 'cancelled' })
    gens.push({ path: 'generation', body: params, signal: opts.signal, resolve })
    opts.signal?.addEventListener('abort', () => resolve({ status: 'cancelled' }), { once: true })
  })
}

/** An image reading that streams what the test pushes, and breaks off when its fetch is aborted. */
function heldReading(body: any, signal?: AbortSignal) {
  const enc = new TextEncoder()
  const queue: Uint8Array[] = []
  let wake: (() => void) | null = null
  let failed: Error | null = null
  signal?.addEventListener('abort', () => { failed = new DOMException('Aborted', 'AbortError'); wake?.() })
  const reader = {
    async read() {
      for (;;) {
        if (queue.length) return { done: false, value: queue.shift()! }
        if (failed) throw failed
        await new Promise<void>(r => { wake = r })
      }
    },
    cancel: async () => {},
    releaseLock() {},
  }
  readings.push({ body, signal, push: (ev) => { queue.push(enc.encode(`data: ${JSON.stringify(ev)}\n\n`)); wake?.() } })
  return {
    ok: true,
    status: 200,
    headers: { get: () => 'text/event-stream' },
    body: { getReader: () => reader },
    json: async () => ({}),
  }
}

function answerFetch(input: unknown, init: { body?: string; signal?: AbortSignal } = {}) {
  const url = String(input)
  if (url.includes('/api/chat/vlm-models')) {
    return Promise.resolve({ ok: true, status: 200, json: async () => ({ models: [
      { id: 'local/reader-a', label: 'Reader A' },
      { id: 'local/reader-b', label: 'Reader B' },
    ] }) })
  }
  if (url.includes('/api/models/register')) {
    return Promise.resolve({ ok: true, status: 200, json: async () => ({ models: {}, lineups: { sameSize: ['reader-a', 'reader-b'] } }) })
  }
  if (url.includes('/api/schema/compare/analyze-image')) {
    if (init.signal?.aborted) return Promise.reject(new DOMException('Aborted', 'AbortError'))
    return Promise.resolve(heldReading(JSON.parse(init.body || '{}'), init.signal))
  }
  return Promise.resolve({ ok: false, status: 404, json: async () => ({}) })
}

const contextWrites = () => net.fetch.mock.calls.filter(c => String(c[0]).includes('/context'))

beforeEach(() => {
  streams = []
  gens = []
  readings = []
  holdGate = false
  holdLookup = false
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  net.fetch.mockImplementation(answerFetch)
  vi.stubGlobal('fetch', net.fetch)
  net.get.mockResolvedValue({ data: {} })
  net.post.mockResolvedValue({ data: {} })
  net.stream.mockImplementation(answerStream)
  net.gen.mockImplementation(heldGeneration)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

async function mountSurface(component: any) {
  wrapper = shallowMount(component, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  return wrapper
}

async function mountWithPrompt(component: any) {
  const view = await mountSurface(component)
  view.findComponent(MediaInputBox).vm.$emit('update:value', 'a house at the edge of a field')
  await flushPromises()
  return view
}

const IMAGE_SURFACES = [
  { name: 'Language Understanding', component: LanguageComparison, error: '.lab-prep-err' },
  { name: 'Model Comparison', component: ModelComparison, error: '.cmp-err' },
]

describe.each(IMAGE_SURFACES)('$name — the stop at the trigger', ({ component, error }) => {
  it('a stop at the gate aborts it and sends nothing further', async () => {
    holdGate = true
    const view = await mountWithPrompt(component)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    const gate = streams.find(s => s.path === '/api/schema/pipeline/stage2')!
    expect(gate.signal).toBeInstanceOf(AbortSignal)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(gate.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(gens).toHaveLength(0)
    expect(net.stream.mock.calls.filter(c => c[0] !== '/api/schema/pipeline/stage2')).toHaveLength(0)
    expect(view.find(error).exists()).toBe(false)
  })

  it('a stop while the columns run aborts what is out, without a line or a failed column', async () => {
    const view = await mountWithPrompt(component)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    expect(gens.length).toBeGreaterThan(0)

    gens[0]!.resolve({ status: 'success', media_output: { url: '/api/media/one.png' }, run_id: 'run-1' })
    await flushPromises()
    const out = gens.slice(1)
    expect(out.length).toBeGreaterThan(0)
    const asked = gens.length

    run.vm.$emit('cancel')
    await flushPromises()

    for (const g of out) expect(g.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    // No further column is started after the stop.
    expect(gens).toHaveLength(asked)
    expect(view.find(error).exists()).toBe(false)
    const cells = view.findAllComponents(MediaGridCell)
    expect(cells.filter(c => c.props('note'))).toHaveLength(0)
    expect(cells.filter(c => c.props('url'))).toHaveLength(1)
    // Nothing is written into the run that came back.
    expect(contextWrites()).toHaveLength(0)
  })

  it('leaving the surface aborts the generation that is out', async () => {
    const view = await mountWithPrompt(component)
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(gens.length).toBeGreaterThan(0)
    view.unmount()
    wrapper = null
    for (const g of gens) expect(g.signal!.aborted).toBe(true)
  })
})

describe('Language Understanding — the stop between cells', () => {
  it('asks for no further cell after the stop', async () => {
    const view = await mountWithPrompt(LanguageComparison)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    // One cell at a time: two models by two languages make four, one is out.
    expect(gens).toHaveLength(1)
    run.vm.$emit('cancel')
    await flushPromises()
    expect(gens[0]!.signal!.aborted).toBe(true)
    expect(gens).toHaveLength(1)
  })
})

describe('Model Comparison — the Commons lookup', () => {
  it('a lookup still out is stopped with the run, and its row goes', async () => {
    holdLookup = true
    const view = await mountWithPrompt(ModelComparison)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    const lookup = streams.find(s => s.path === '/api/commons/lookup')!
    expect(view.findComponent(WikimediaFoundRow).props('state')).toBe('loading')

    run.vm.$emit('cancel')
    await flushPromises()

    expect(lookup.signal!.aborted).toBe(true)
    expect(view.findComponent(WikimediaFoundRow).props('state')).toBe('idle')
    expect(view.find('.cmp-queue').exists()).toBe(false)
  })
})

describe('Image Understanding — the stop at the trigger', () => {
  async function mountReady() {
    const view = await mountSurface(VlmAnalysisComparison)
    const boxes = view.findAllComponents(MediaInputBox)
    boxes[0]!.vm.$emit('image-uploaded', { image_path: '/uploads/tmp/a.png', preview_url: 'blob:a' })
    boxes[1]!.vm.$emit('update:value', 'Describe the picture.')
    await flushPromises()
    return view
  }

  it('keeps what the reading wrote, marks it as stopped, and asks no further reader', async () => {
    const view = await mountReady()
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    expect(run.props('ready')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(readings).toHaveLength(1)
    readings[0]!.push({ type: 'token', text: 'A house stands at a field.\n\n' })
    await flushPromises()

    run.vm.$emit('cancel')
    await flushPromises()

    expect(readings[0]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(readings).toHaveLength(1)
    expect(view.find('.vla-error').exists()).toBe(false)
    expect(view.find('.vla-reading').text()).toBe('A house stands at a field.')
    expect(view.find('.vla-note').text()).toBe(i18n.global.t('common.stopped'))
    // The reader the stop came before does not stand there waiting.
    expect(view.find('.lab-readcol-wait').exists()).toBe(false)
  })

  it('leaving the surface aborts the reading that is out', async () => {
    const view = await mountReady()
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(readings).toHaveLength(1)
    view.unmount()
    wrapper = null
    expect(readings[0]!.signal!.aborted).toBe(true)
  })
})
