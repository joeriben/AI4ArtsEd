/**
 * The three instruments of the Crossmodal Lab can be stopped at their trigger
 * (UCD-771, 2026-12-14).
 *
 * Each run is one streamed POST to /api/cross_aesthetic/*, and the route ends
 * the node's prompt at ComfyUI when that stream closes. Held here:
 *
 * - the trigger in the bar is cancellable;
 * - the press aborts the request that is out, the run ends (`running` false,
 *   `stopping` false) without an error line, and no further request is sent;
 * - nothing is recorded for the stopped run;
 * - MMAudio and ImageBind Guidance keep the row of the stopped run, which
 *   says "Stopped."; the Audio Synth keeps the sound it had;
 * - the Audio Synth's wavetable sweep stops at its own button and loads no
 *   part of the sweep;
 * - leaving the surface stops the run.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const http = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), stream: vi.fn() }))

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
  postStreamedRun: (...args: unknown[]) => http.stream(...args),
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import MMAudio from '../latent_lab/mmaudio.vue'
import ImageBindGuidance from '../latent_lab/imagebind_guidance.vue'
import AudioSynth from '../latent_lab/audio_synth.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

/** Every request waits until the test answers it; an abort rejects it as the transport does. */
function holdEveryRequest() {
  http.stream.mockImplementation((path: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ path, body, signal: opts.signal, resolve })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

function recordSaves() {
  return http.post.mock.calls.filter(c => String(c[0]).includes('/record/save'))
}

beforeEach(() => {
  calls = []
  sessionStorage.clear()
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  http.get.mockResolvedValue({ data: {} })
  http.post.mockImplementation((url: string) => {
    if (String(url).includes('/record/start')) return Promise.resolve({ data: { session_id: 'sitting-1' } })
    if (String(url).includes('/record/save')) return Promise.resolve({ data: { run_id: 'lab_take' } })
    return Promise.resolve({ data: {} })
  })
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) })))
  holdEveryRequest()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

async function mountSurface(component: any, prepare: (vm: any) => void) {
  wrapper = shallowMount(component, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  prepare(wrapper.vm as any)
  await flushPromises()
  return wrapper
}

const ROW_SURFACES = [
  {
    name: 'MMAudio',
    component: MMAudio,
    path: '/api/cross_aesthetic/mmaudio',
    prepare: (vm: any) => { vm.mmaudio.prompt = 'typing on a keyboard' },
  },
  {
    name: 'ImageBind Guidance',
    component: ImageBindGuidance,
    path: '/api/cross_aesthetic/image_guided_audio',
    prepare: (vm: any) => { vm.handleImageUpload({ image_path: '/tmp/x.png', preview_url: 'data:image/png;base64,AA' }) },
  },
]

describe.each(ROW_SURFACES)('$name — the stop at the trigger', ({ component, path, prepare }) => {
  it('aborts the request that is out and ends the run without an error line', async () => {
    const view = await mountSurface(component, prepare)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.path).toBe(path)
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[0]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(calls).toHaveLength(1)
    // The row stays and says it was stopped; no failure sentence, nothing recorded.
    const rows = (view.vm as any).rows
    expect(rows).toHaveLength(1)
    expect(rows[0].note).toBe(i18n.global.t('common.stopped'))
    expect(view.text()).not.toMatch(/went wrong|could not/i)
    expect(recordSaves()).toHaveLength(0)
  })

  it('leaving the surface stops the run that is out', async () => {
    const view = await mountSurface(component, prepare)
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(calls).toHaveLength(1)
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })

  it('a new run after a stop starts cleanly', async () => {
    const view = await mountSurface(component, prepare)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    run.vm.$emit('cancel')
    await flushPromises()
    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(2)
    expect(calls[1]!.signal!.aborted).toBe(false)
  })
})

describe('Latent Audio Synth — the stop at the trigger', () => {
  const prepare = (vm: any) => { vm.synth.promptA = 'a bell' }

  it('aborts the request that is out, says no error and keeps what the surface held', async () => {
    const view = await mountSurface(AudioSynth, prepare)
    const vm = view.vm as any
    const before = { mean: 0.5 }
    vm.embeddingStats = before
    vm.resultSeed = 7
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.path).toBe('/api/cross_aesthetic/synth')
    expect(vm.embeddingStats).toBeNull()

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[0]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(vm.error).toBe('')
    expect(vm.embeddingStats).toEqual(before)
    expect(vm.resultSeed).toBe(7)
    expect(calls).toHaveLength(1)
    expect(recordSaves()).toHaveLength(0)
  })

  it('leaving the surface stops the run that is out', async () => {
    const view = await mountSurface(AudioSynth, prepare)
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })

  it('the wavetable sweep stops at its own button, asks no further frame and loads none', async () => {
    const view = await mountSurface(AudioSynth, (vm: any) => {
      vm.engineMode = 'wavetable'
      vm.wtMode = 'semantic'
      vm.wtBuildAxis = 'bright_dark'
      vm.wtBuildFrameCount = 8
    })
    const vm = view.vm as any
    await flushPromises()
    void vm.buildSemanticWavetable()
    await flushPromises()
    expect(vm.wtBuilding).toBe(true)
    expect(calls).toHaveLength(1)

    const button = view.find('.wt-build-btn')
    expect(button.text()).toBe(i18n.global.t('common.stop'))
    await button.trigger('click')
    await flushPromises()

    expect(calls[0]!.signal!.aborted).toBe(true)
    expect(vm.wtBuilding).toBe(false)
    expect(vm.wtStopping).toBe(false)
    expect(vm.error).toBe('')
    expect(calls).toHaveLength(1)
  })
})
