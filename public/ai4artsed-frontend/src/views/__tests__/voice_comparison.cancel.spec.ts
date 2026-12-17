/**
 * Voices: each column's trigger stops its own run (UCD-771, 2026-12-14).
 *
 * A column's run is one POST to /api/speech. Held here:
 *
 * - every column's trigger is cancellable;
 * - the press aborts that column's request and no other column's, the column
 *   ends its run with no line (no "could not be reached", no refusal), and
 *   nothing is added to what the column has said;
 * - leaving the page aborts every request that is out.
 *
 * The synthesis on the server is not ended by the stop: /api/speech reads no
 * sign of its reader leaving (routes/speech_routes.py). That is a backend gap
 * and is not tested here.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import FlowRunButton from '@/components/FlowRunButton.vue'
import VoiceComparison from '../compare/voice_comparison.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher

interface Call { url: string; body: any; signal?: AbortSignal }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

const STATUS = {
  available: true,
  max_chars: 4000,
  voiced_languages: ['en', 'de'],
  unvoiced_languages: [],
  systems: { espeak: { enabled: true }, supertonic: { enabled: true } },
}

function abortError() {
  return Object.assign(new Error('The operation was aborted.'), { name: 'AbortError' })
}

beforeEach(() => {
  calls = []
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn((url: string, init: RequestInit = {}) => {
    if (String(url).endsWith('/api/speech/status')) {
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(STATUS) })
    }
    // /api/speech: held until aborted, as fetch does.
    return new Promise((_resolve, reject) => {
      const signal = init.signal ?? undefined
      if (signal?.aborted) return reject(abortError())
      calls.push({ url: String(url), body: JSON.parse(String(init.body ?? '{}')), signal })
      signal?.addEventListener('abort', () => reject(abortError()), { once: true })
    })
  }))
  Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:speech'), revokeObjectURL: vi.fn() })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
})

async function mountPage() {
  wrapper = shallowMount(VoiceComparison, { global: { plugins: [i18n] } })
  await flushPromises()
  ;(wrapper.vm as any).utterance = 'Guten Morgen'
  await flushPromises()
  return wrapper
}

/** The column triggers, in the order the columns stand (espeak, supertonic). */
function triggers(view: VueWrapper) {
  return view.findAllComponents(FlowRunButton)
}

describe('Voices — each column stops its own run', () => {
  it('the press aborts that column\'s request only and ends it without a line', async () => {
    const view = await mountPage()
    const vm = view.vm as any
    const [espeak, supertonic] = triggers(view)
    expect(espeak!.props('cancellable')).toBe(true)
    expect(supertonic!.props('cancellable')).toBe(true)

    espeak!.vm.$emit('click')
    supertonic!.vm.$emit('click')
    await flushPromises()
    expect(calls).toHaveLength(2)
    expect(calls.map(c => c.body.system ?? 'supertonic')).toEqual(['espeak', 'supertonic'])
    expect(triggers(view)[0]!.props('running')).toBe(true)

    triggers(view)[0]!.vm.$emit('cancel')
    await flushPromises()

    expect(calls[0]!.signal!.aborted).toBe(true)
    expect(calls[1]!.signal!.aborted).toBe(false)
    expect(triggers(view)[0]!.props('running')).toBe(false)
    expect(triggers(view)[0]!.props('stopping')).toBe(false)
    expect(triggers(view)[1]!.props('running')).toBe(true)
    // No line in the stopped column, and nothing added to what it has said.
    expect(vm.results.espeak.refusal).toBe('')
    expect(vm.samples).toHaveLength(0)
    expect(view.text()).not.toContain(i18n.global.t('compare.voice.unreachable'))
    expect(calls).toHaveLength(2)
  })

  it('leaving the page aborts every request that is out', async () => {
    const view = await mountPage()
    const [espeak, supertonic] = triggers(view)
    espeak!.vm.$emit('click')
    supertonic!.vm.$emit('click')
    await flushPromises()
    view.unmount()
    wrapper = null
    expect(calls.every(c => c.signal!.aborted)).toBe(true)
  })
})
