/**
 * Mean Images can be stopped at its trigger (UCD-771, 2026-12-14).
 *
 * A press is minutes of work in three phases: the English text (the variants
 * route asked for a set of one), the pictures of the sets with the variants
 * written beside them, and the laying-over of every set whose pictures are in.
 * Held here:
 *
 * - the trigger is cancellable while the press runs;
 * - a stop while the text is out aborts that call, no picture is asked for,
 *   and nothing is said;
 * - a stop while the pictures are made aborts the picture and the variants
 *   that are out, no further picture is asked for, nothing is said, no cell
 *   says that nothing came back, and the raster is not written down;
 * - a stop while a set is laid over aborts the overlay, and the cell says
 *   nothing (its pictures are in, its mean is for a later press);
 * - leaving the surface aborts what is out.
 *
 * Nothing here reaches the network: the streamed and direct runs, axios and
 * fetch are stand-ins, and every child component is stubbed.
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
import MediaInputBox from '@/components/MediaInputBox.vue'
import MarkedSlider from '@/components/MarkedSlider.vue'
import MeanImages from '../latent_lab/mean_images.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let streams: Call[] = []
let pictures: Call[] = []
let wrapper: VueWrapper | null = null

/** A call that waits until the test answers it; an abort rejects it as the transport does. */
function held(list: Call[], path: string, body: any, opts: { signal?: AbortSignal } = {}) {
  return new Promise((resolve, reject) => {
    if (opts.signal?.aborted) return reject(new RunAbortedError())
    list.push({ path, body, signal: opts.signal, resolve })
    opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
  })
}

function picture(n: number) {
  return { data: { media_output: { url: `/api/media/p${n}.png`, seed: 7, run_id: `run-${n}` } } }
}

const posted = (path: string) => net.post.mock.calls.filter(c => String(c[0]).includes(path))

beforeEach(() => {
  streams = []
  pictures = []
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 404, json: async () => ({}) })))
  net.get.mockResolvedValue({ data: {} })
  net.post.mockImplementation((url: string) => {
    if (url.includes('/record/start')) return Promise.resolve({ data: { session_id: 'sitting-1' } })
    if (url.includes('/latent-preview')) return Promise.resolve({ data: { preview: null, why: 'no_latent' } })
    return Promise.resolve({ data: {} })
  })
  net.stream.mockImplementation((path: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    held(streams, path, body, opts))
  net.direct.mockImplementation((body: any, opts: { signal?: AbortSignal } = {}) =>
    held(pictures, '/api/schema/pipeline/direct', body, opts))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

async function mountSurface(perCell?: number) {
  wrapper = shallowMount(MeanImages, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  wrapper.findComponent(MediaInputBox).vm.$emit('update:value', 'a house at the edge of a field')
  if (perCell) wrapper.findComponent(MarkedSlider).vm.$emit('update:modelValue', perCell)
  await flushPromises()
  return wrapper
}

/** Starts a press and answers the English text, so the pictures begin. */
async function pressPastTheText(view: VueWrapper) {
  view.findComponent(ShellRun).vm.$emit('run')
  await flushPromises()
  expect(streams[0]!.body.n).toBe(1)
  streams[0]!.resolve({ status: 200, data: { translation_en: 'a house at the edge of a field', variants: [] } })
  await flushPromises()
}

describe('Mean Images — the stop at the trigger', () => {
  it('stops the press while the English text is out, without a line', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(streams).toHaveLength(1)
    expect(streams[0]!.path).toBe('/api/latent-lab/mean-images/variants')
    expect(streams[0]!.signal).toBeInstanceOf(AbortSignal)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(streams[0]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(pictures).toHaveLength(0)
    expect(view.find('.lab-prep-err').exists()).toBe(false)
  })

  it('stops the pictures and the variants that are out, says nothing and writes nothing down', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    await pressPastTheText(view)

    // The variants are written beside the first pictures.
    expect(streams).toHaveLength(2)
    expect(streams[1]!.body.translation_en).toBe('a house at the edge of a field')
    expect(pictures).toHaveLength(1)
    pictures[0]!.resolve(picture(0))
    await flushPromises()
    expect(pictures).toHaveLength(2)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(pictures[1]!.signal!.aborted).toBe(true)
    expect(streams[1]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(pictures).toHaveLength(2)
    expect(view.find('.lab-prep-err').exists()).toBe(false)
    expect(view.findAllComponents(MediaGridCell).filter(c => c.props('note'))).toHaveLength(0)
    // A stopped press is not written into the storage.
    expect(posted('/record/save')).toHaveLength(0)
  })

  it('stops a set while it is laid over, and the cell says nothing', async () => {
    const view = await mountSurface(2)
    const run = view.findComponent(ShellRun)
    await pressPastTheText(view)

    // Two seeds for the column that holds the text: both pictures come back,
    // and the set is laid over.
    pictures[0]!.resolve(picture(0))
    await flushPromises()
    pictures[1]!.resolve(picture(1))
    await flushPromises()
    const overlay = streams.find(s => s.path === '/api/latent-lab/mean-images/overlay')
    expect(overlay).toBeTruthy()
    expect(overlay!.signal).toBeInstanceOf(AbortSignal)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(overlay!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(view.find('.lab-prep-err').exists()).toBe(false)
    expect(view.findAllComponents(MediaGridCell).filter(c => c.props('note'))).toHaveLength(0)
    expect(posted('/record/save')).toHaveLength(0)
  })

  it('leaving the surface aborts what is out', async () => {
    const view = await mountSurface()
    await pressPastTheText(view)
    expect(pictures).toHaveLength(1)
    view.unmount()
    wrapper = null
    expect(pictures[0]!.signal!.aborted).toBe(true)
    expect(streams[1]!.signal!.aborted).toBe(true)
  })
})
