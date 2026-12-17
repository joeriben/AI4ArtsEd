/**
 * The three Prompt Interception instruments can be stopped at their trigger
 * (UCD-771, 2026-12-14).
 *
 * Interception across Models, Perspectives on a Template and Aesthetic Poles
 * run the same series (composables/useInterceptionSeries.ts): phase 1 writes
 * one text per row, phase 2 adapts and draws one picture per cell. Held here:
 *
 * - each trigger is cancellable, shows the series' `stopping`, and its
 *   `cancel` is the series' `stop`;
 * - on Perspectives on a Template, end to end: the press aborts the row's
 *   request that is out, the run ends without a line, no adaption or picture
 *   is asked after it, and leaving the surface stops the run.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const net = vi.hoisted(() => {
  const answer = async () => ({ data: {} })
  const ax: any = {
    get: answer, post: answer, put: answer, delete: answer,
    isAxiosError: () => false,
    interceptors: { request: { use: () => 0 }, response: { use: () => 0 } },
    defaults: { headers: { common: {} } },
  }
  ax.create = () => ax
  return { ax, stream: vi.fn(), generation: vi.fn(), series: [] as any[] }
})
vi.mock('axios', () => ({ default: net.ax }))
vi.mock('@/services/directRun', async (original) => ({
  ...(await original<typeof import('@/services/directRun')>()),
  postStreamedRun: net.stream,
}))
// The picture itself is not what this file is about.
vi.mock('@/composables/useGenerationStream', async (original) => ({
  ...(await original<Record<string, unknown>>()),
  useGenerationStream: () => ({ reset: () => {}, executeWithStreaming: net.generation }),
}))
// The real series, kept within reach of the test.
vi.mock('@/composables/useInterceptionSeries', async (original) => {
  const real = await original<typeof import('@/composables/useInterceptionSeries')>()
  return {
    ...real,
    useInterceptionSeries: (options: Parameters<typeof real.useInterceptionSeries>[0]) => {
      const series = real.useInterceptionSeries(options)
      net.series.push(series)
      return series
    },
  }
})

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import MediaInputBox from '@/components/MediaInputBox.vue'
import InterceptionPresetOverlay from '@/components/InterceptionPresetOverlay.vue'
import InterceptionModels from '../latent_lab/interception_models.vue'
import PerspectivesTemplate from '../latent_lab/perspectives_template.vue'
import AestheticPoles from '../latent_lab/aesthetic_poles.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
;(globalThis as any).ResizeObserver ??= NoWatcher

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

function holdEveryRequest() {
  net.stream.mockImplementation((path: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ path, body, signal: opts.signal, resolve })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

beforeEach(() => {
  calls = []
  net.series.length = 0
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, status: 200, json: async () => ({}) })))
  holdEveryRequest()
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
  { name: 'Interception across Models', component: InterceptionModels },
  { name: 'Perspectives on a Template', component: PerspectivesTemplate },
  { name: 'Aesthetic Poles', component: AestheticPoles },
]

describe.each(SURFACES)('$name - the trigger is the series\' stop', ({ component }) => {
  it('is cancellable, shows the series\' stopping, and its cancel is the series\' stop', async () => {
    const view = await mountSurface(component)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    expect(run.props('stopping')).toBe(false)

    const series = net.series.at(-1)
    expect(series).toBeTruthy()
    const stop = vi.spyOn(series, 'stop')
    run.vm.$emit('cancel')
    expect(stop).toHaveBeenCalledTimes(1)

    series.stopping.value = true
    await nextTick()
    expect(run.props('stopping')).toBe(true)
  })
})

describe('Perspectives on a Template - the stop, end to end', () => {
  async function mountReady() {
    const view = await mountSurface(PerspectivesTemplate)
    view.findComponent(MediaInputBox).vm.$emit('update:value', 'a house at the edge of a field')
    view.findComponent(InterceptionPresetOverlay).vm.$emit('preset-selected', {
      configId: 'some-perspective', context: 'from far away', configName: 'Far away',
    })
    await flushPromises()
    return view
  }

  it('aborts the row that is being written, and ends without a line or a further request', async () => {
    const view = await mountReady()
    const run = view.findComponent(ShellRun)
    expect(run.props('ready')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.path).toBe('/api/schema/pipeline/stage2')
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[0]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    // No adaption and no picture after the stop.
    expect(calls).toHaveLength(1)
    expect(net.generation).not.toHaveBeenCalled()
    // A stop is not a failure: no line under the controls.
    expect(view.find('.lab-prep-err').exists()).toBe(false)
    // The row stays unwritten, so the next press writes it.
    expect(run.props('ready')).toBe(true)
  })

  it('leaving the surface stops the run', async () => {
    const view = await mountReady()
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(calls).toHaveLength(1)
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })
})
