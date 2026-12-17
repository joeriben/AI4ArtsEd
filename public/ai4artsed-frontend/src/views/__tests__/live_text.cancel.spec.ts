/**
 * The live text and Dahl's machine can be stopped at their trigger (UCD-771,
 * 2026-12-14).
 *
 * A run is one stream of POST /api/text/live; the route ends the run at
 * ComfyUI when the stream closes. Held here, for both surfaces:
 *
 * - the trigger in the bar is cancellable and its press closes the stream;
 * - the run ends (`running` false, `stopping` false) without an error line,
 *   and the words released before the stop stay;
 * - no parallel `.lab-stop` button stands in the column while a run goes (UCD-780);
 * - leaving the surface closes the stream.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const live = vi.hoisted(() => {
  interface Stream { url: string; body: any; signal?: AbortSignal; push: (ev: unknown) => void }
  const calls: Stream[] = []
  async function* stream(url: string, body: any, opts: { signal?: AbortSignal } = {}) {
    const queue: unknown[] = []
    let wake: (() => void) | null = null
    const call: Stream = { url, body, signal: opts.signal, push: (ev) => { queue.push(ev); wake?.() } }
    calls.push(call)
    opts.signal?.addEventListener('abort', () => wake?.(), { once: true })
    while (true) {
      if (opts.signal?.aborted) throw Object.assign(new Error('aborted'), { name: 'AbortError' })
      if (queue.length) { yield queue.shift(); continue }
      await new Promise<void>((resolve) => { wake = resolve })
    }
  }
  return { calls, stream }
})

vi.mock('@/lib/sseStream', async (original) => ({
  ...(await original<typeof import('@/lib/sseStream')>()),
  sseEvents: (url: string, body: unknown, opts: { signal?: AbortSignal } = {}) => live.stream(url, body, opts),
}))

import ShellRun from '@/components/ShellRun.vue'
import LiveText from '../live_text.vue'
import LiveTextDahl from '../live_text_dahl.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })

const DAHL = {
  stops: [{ id: 'passion', word: 'passion' }, { id: 'gloom', word: 'gloom' }],
  rows: { primary: ['historical'], theme: ['army_life'], style: ['humorous'] },
  characters: [],
  max_characters: 4,
  max_chapters: 15,
  chapter_word: 'Chapter',
}

function json(data: unknown) {
  return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(data) })
}

let wrapper: VueWrapper | null = null

beforeEach(() => {
  live.calls.length = 0
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn((url: string) => {
    const u = String(url)
    if (u.includes('/api/text/presets')) return json({ presets: { small: { id: 'owner/small', label: 'Small' } } })
    if (u.includes('/api/text/live/axes')) return json({ axes: [{ id: 'tension', word: 'Spannung' }] })
    if (u.includes('/api/text/live/dahl')) return json(DAHL)
    return json({})
  }))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
})

const SURFACES = [
  {
    name: 'Live text',
    component: LiveText,
    prepare: (vm: any) => { vm.selectedPreset = 'small'; vm.prompt = 'Es war einmal' },
  },
  {
    name: 'Dahl\'s machine',
    component: LiveTextDahl,
    prepare: (vm: any) => {
      vm.selectedPreset = 'small'
      vm.pressed.primary = 'historical'
      vm.pressed.theme = 'army_life'
      vm.pressed.style = 'humorous'
    },
  },
]

async function mountSurface(component: any, prepare: (vm: any) => void) {
  wrapper = shallowMount(component, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  prepare(wrapper.vm as any)
  await flushPromises()
  return wrapper
}

async function startAndWrite(view: VueWrapper) {
  const run = view.findComponent(ShellRun)
  expect(run.props('ready')).toBe(true)
  run.vm.$emit('run')
  await flushPromises()
  expect(live.calls).toHaveLength(1)
  live.calls[0]!.push({ type: 'run', run_id: 'r1', seed: 3 })
  live.calls[0]!.push({ type: 'words', tokens: [{ text: 'Es ', index: 0 }] })
  await flushPromises()
  expect(run.props('running')).toBe(true)
  return run
}

describe.each(SURFACES)('$name — the stop at the trigger', ({ component, prepare }) => {
  it('closes the stream, ends the run without an error line and keeps the words', async () => {
    const view = await mountSurface(component, prepare)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    await startAndWrite(view)
    expect(live.calls[0]!.url).toContain('/api/text/live')

    run.vm.$emit('cancel')
    await flushPromises()

    expect(live.calls[0]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    const vm = view.vm as any
    expect(vm.prepErr).toBe('')
    expect(vm.segments).toHaveLength(1)
    expect(live.calls).toHaveLength(1)
  })

  it('no parallel .lab-stop button stands in the column while running', async () => {
    const view = await mountSurface(component, prepare)
    await startAndWrite(view)
    expect(view.find('.lab-stop').exists()).toBe(false)
  })

  it('leaving the surface closes the stream', async () => {
    const view = await mountSurface(component, prepare)
    await startAndWrite(view)
    view.unmount()
    wrapper = null
    expect(live.calls[0]!.signal!.aborted).toBe(true)
  })
})
