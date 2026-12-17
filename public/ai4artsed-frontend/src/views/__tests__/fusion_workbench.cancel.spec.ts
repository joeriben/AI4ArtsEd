/**
 * The Encoder Fusion Workbench's sweep can be stopped at its trigger
 * (UCD-771, 2026-12-14).
 *
 * A sweep asks one cell after another, each over its own stream to
 * /api/fusion_workbench/generate. Held here:
 * - the trigger is cancellable while the sweep is out;
 * - the press aborts the cell that is out (its stream closes, which the route
 *   reads as the reader leaving and ends at ComfyUI);
 * - no further cell is asked, the sweep ends without an error line, the cell
 *   finished before the stop stays, and the stopped cell is not recorded;
 * - leaving the surface stops the sweep.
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
import ShellRun from '@/components/ShellRun.vue'
import MediaGridCell from '@/components/MediaGridCell.vue'
import FusionWorkbench from '../latent_lab/fusion_workbench.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void; reject: (e: unknown) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

function holdEveryCell() {
  http.stream.mockImplementation((path: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ path, body, signal: opts.signal, resolve, reject })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

function recordSaves() {
  return http.post.mock.calls.filter(c => String(c[0]).includes('/record/save'))
}

const cellMade = { status: 200, data: { success: true, image_base64: 'AAAA' } }

beforeEach(() => {
  calls = []
  sessionStorage.clear()
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  http.get.mockResolvedValue({ data: {} })
  http.post.mockImplementation((url: string) => {
    if (String(url).includes('/record/start')) return Promise.resolve({ data: { session_id: 'sitting-1' } })
    if (String(url).includes('/record/save')) return Promise.resolve({ data: { run_id: 'lab_cell' } })
    return Promise.resolve({ data: {} })
  })
  holdEveryCell()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.clearAllMocks()
})

async function mountSurface() {
  wrapper = shallowMount(FusionWorkbench, { global: { plugins: [i18n], provide: { shellFrame: false } } })
  await flushPromises()
  return wrapper
}

const shownCells = (view: VueWrapper) =>
  view.findAllComponents(MediaGridCell).filter(c => !!c.props('url'))

describe('Fusion Workbench — the stop at the trigger', () => {
  it('stops the cell that is out, asks no further one, and keeps the cell made before', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    const planned = run.props('total') as number
    expect(planned).toBeGreaterThan(2)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0]!.path).toBe('/api/fusion_workbench/generate')
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)

    // The first cell comes back; the second is out when the stop is pressed.
    calls[0]!.resolve(cellMade)
    await flushPromises()
    expect(calls).toHaveLength(2)
    expect(recordSaves()).toHaveLength(1)

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(calls).toHaveLength(2)
    // The stopped cell is not recorded; the finished one stays on the raster.
    expect(recordSaves()).toHaveLength(1)
    expect(shownCells(view)).toHaveLength(1)
    // A stop is not a failure.
    expect(view.find('.lab-prep-err').exists()).toBe(false)
  })

  it('a failure that is not a stop still writes its line', async () => {
    const view = await mountSurface()
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    calls[0]!.reject(new Error('Network error: the run stream ended without a result'))
    await flushPromises()
    expect(view.find('.lab-prep-err').exists()).toBe(true)
    expect(calls).toHaveLength(1)
  })

  it('leaving the surface stops the sweep', async () => {
    const view = await mountSurface()
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })

  it('a new sweep after a stop starts cleanly', async () => {
    const view = await mountSurface()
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
