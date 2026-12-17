/**
 * Representation Engineering can be stopped at its trigger (UCD-771,
 * 2026-12-14).
 *
 * A press sends three requests at once, one per strength, each reading every
 * layer of the chosen model. Held here:
 *
 * - the trigger in the bar is cancellable while the run is out;
 * - the press aborts every request still out (their streams close, which the
 *   route reads as the reader leaving and ends at ComfyUI), and the run ends
 *   without an error line;
 * - a cell that came back before the stop keeps its text, a cell that was cut
 *   off stays empty and is not marked as failed;
 * - a stopped run is not filed with the recorder, a finished one is;
 * - leaving the surface stops the run.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const http = vi.hoisted(() => ({ stream: vi.fn(), record: vi.fn() }))
vi.mock('@/services/directRun', async (original) => ({
  ...(await original<typeof import('@/services/directRun')>()),
  postStreamedRun: http.stream,
}))
vi.mock('@/composables/useLatentLabRecorder', () => ({
  useLatentLabRecorder: () => ({ record: http.record }),
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import RepresentationEngineering from '../latent_lab/representation_engineering.vue'

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

function holdEveryRequest() {
  http.stream.mockImplementation((path: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ path, body, signal: opts.signal, resolve })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

function answerFor(call: Call, text: string) {
  return {
    status: 200,
    data: {
      target_layer: 12,
      pair_projections: [],
      direction_norm: 1,
      generations: [{ alpha: call.body.alphas[0], text }],
    },
  }
}

beforeEach(() => {
  calls = []
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => ({
      presets: { small: { id: 'owner/small-model', vram_gb: 8, description: '' } },
      default_key: 'small',
    }),
  })))
  holdEveryRequest()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

async function mountSurface() {
  wrapper = shallowMount(RepresentationEngineering, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  return wrapper
}

describe('Representation Engineering - the stop at the trigger', () => {
  it('is offered, aborts the requests still out, and ends without an error line', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    expect(run.props('ready')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(3)
    for (const c of calls) {
      expect(c.path).toBe('/api/text/rep-engineering')
      expect(c.signal).toBeInstanceOf(AbortSignal)
    }

    // The first strength answers; the other two are out when the stop is pressed.
    calls[0]!.resolve(answerFor(calls[0]!, 'first answer'))
    await flushPromises()

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(calls[2]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    // No further request.
    expect(calls).toHaveLength(3)
    // A stop is not a failure: no banner, no failed cell.
    expect(view.find('.error-banner').exists()).toBe(false)
    expect(view.text()).not.toContain(i18n.global.t('compare.control.cellFailed'))
    // What came back stays.
    expect(view.text()).toContain('first answer')
    // A stopped row is no finished run and is not filed.
    expect(http.record).not.toHaveBeenCalled()
  })

  it('a run stopped before any answer leaves no row behind', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    expect(view.findAll('.lab-runrow:not(.is-preview)')).toHaveLength(1)
    run.vm.$emit('cancel')
    await flushPromises()
    expect(run.props('running')).toBe(false)
    expect(view.findAll('.lab-runrow:not(.is-preview)')).toHaveLength(0)
    expect(view.find('.error-banner').exists()).toBe(false)
  })

  it('a run that finishes is filed once, as before', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    calls.forEach((c, i) => c.resolve(answerFor(c, `answer ${i}`)))
    await flushPromises()
    expect(run.props('running')).toBe(false)
    expect(http.record).toHaveBeenCalledTimes(1)
  })

  it('leaving the surface stops the run that is out', async () => {
    const view = await mountSurface()
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(calls).toHaveLength(3)
    view.unmount()
    wrapper = null
    expect(calls.every(c => c.signal!.aborted)).toBe(true)
  })
})
