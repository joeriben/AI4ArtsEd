/**
 * Cultural (Un)Known and LoRA Explorer can be stopped at their trigger
 * (UCD-771, 2026-12-14).
 *
 * Both surfaces fill a raster one picture at a time through the direct run
 * (composables/useRasterRun.ts), a run of nine to several dozen pictures. Until
 * 2026-12-14 a run could only be waited out or left. Held here:
 *
 * - the trigger in the bar is cancellable;
 * - the press aborts the picture that is out (its stream closes, which the
 *   direct route reads as the reader leaving and ends at ComfyUI and the GPU
 *   service), no further picture is asked for, and the run ends without an
 *   error line and without a failed cell;
 * - the pictures that came back before the stop stay, and the next press
 *   starts with the cell that was cut off;
 * - leaving the surface aborts the picture that is out.
 *
 * Nothing here reaches the network: the direct run, axios and fetch are
 * stand-ins, and every child component is stubbed.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const net = vi.hoisted(() => ({ direct: vi.fn(), stream: vi.fn(), get: vi.fn(), post: vi.fn() }))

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
  postDirectRun: (...a: unknown[]) => net.direct(...a),
  postStreamedRun: (...a: unknown[]) => net.stream(...a),
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import MediaGridCell from '@/components/MediaGridCell.vue'
import DefaultCensus from '../latent_lab/default_census.vue'
import LoraReach from '../latent_lab/lora_reach.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

interface Call { body: any; signal?: AbortSignal; resolve: (v: any) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

/** Every picture waits until the test answers it; an abort rejects it as the transport does. */
function holdEveryPicture() {
  net.direct.mockImplementation((body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ body, signal: opts.signal, resolve })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

function picture(n: number) {
  return { data: { media_output: { url: `/api/media/p${n}.png`, seed: 42, run_id: `run-${n}` } } }
}

beforeEach(() => {
  calls = []
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 404, json: async () => ({}) })))
  net.get.mockImplementation((url: string) => {
    if (url.endsWith('/api/training/loras')) {
      return Promise.resolve({ data: { loras: [
        { file: 'proj_final.safetensors', project: 'proj', epoch: null, size_mb: 1, modified: 0, trigger: 'solarization' },
      ] } })
    }
    return Promise.resolve({ data: {} })
  })
  net.post.mockResolvedValue({ data: {} })
  net.stream.mockResolvedValue({ status: 200, data: {} })
  holdEveryPicture()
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

const SURFACES = [
  { name: 'Cultural (Un)Known', component: DefaultCensus },
  { name: 'LoRA Explorer', component: LoraReach },
]

describe.each(SURFACES)('$name — the stop at the trigger', ({ component }) => {
  it('aborts the picture that is out and ends the run without a line or a failed cell', async () => {
    const view = await mountSurface(component)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    expect(run.props('ready')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)

    // The first picture comes back; the second is out when the stop is pressed.
    calls[0]!.resolve(picture(0))
    await flushPromises()
    expect(calls).toHaveLength(2)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    // No further picture is asked for.
    expect(calls).toHaveLength(2)
    // A stop is not a failure: no line under the controls, no cell saying
    // that nothing came back. The picture that came back stays.
    expect(view.find('.lab-prep-err').exists()).toBe(false)
    const cells = view.findAllComponents(MediaGridCell)
    expect(cells.filter(c => c.props('note'))).toHaveLength(0)
    expect(cells.filter(c => c.props('url'))).toHaveLength(1)
  })

  it('the next press starts with the cell that was cut off', async () => {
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
    expect(calls[1]!.body.prompt).toBe(calls[0]!.body.prompt)
  })

  it('leaving the surface aborts the picture that is out', async () => {
    const view = await mountSurface(component)
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(calls).toHaveLength(1)
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })
})
