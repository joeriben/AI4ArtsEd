/**
 * Voices: each column's trigger stops its own run (UCD-771, 2026-12-14).
 *
 * A column's run is one POST to /api/speech, asked for as a stream (UCD-965):
 * the stream that closes is what ends the synthesis on the server
 * (devserver/tests/test_speech_ends_with_its_reader.py). Held here:
 *
 * - every column's trigger is cancellable, and its request asks for the stream;
 * - the utterance arrives in the last frame: the sound as an object URL, the
 *   voice, the register and the language that spoke; a refusal arrives there
 *   too and is said in the column;
 * - the press aborts that column's request and no other column's, the column
 *   ends its run with no line (no "could not be reached", no refusal), and
 *   nothing is added to what the column has said;
 * - leaving the page aborts every request that is out.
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
/** What /api/speech answers in its last frame; null holds it until aborted. */
let answer: { http_status: number; body: unknown } | null = null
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

/** One streamed answer: a heartbeat, then the platform's last frame. */
function streamOf(frame: { http_status: number; body: unknown }) {
  const text = `: heartbeat\n\nevent: complete\ndata: ${JSON.stringify(frame)}\n\n`
  return new Response(text, { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
}

beforeEach(() => {
  calls = []
  answer = null
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn((url: string, init: RequestInit = {}) => {
    if (String(url).endsWith('/api/speech/status')) {
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(STATUS) })
    }
    // /api/speech: held until aborted, as fetch does.
    return new Promise((resolve, reject) => {
      const signal = init.signal ?? undefined
      if (signal?.aborted) return reject(abortError())
      calls.push({ url: String(url), body: JSON.parse(String(init.body ?? '{}')), signal })
      if (answer) return resolve(streamOf(answer))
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

  it('asks for the stream and takes the utterance from its last frame', async () => {
    answer = {
      http_status: 200,
      body: {
        success: true, audio_base64: btoa('RIFF'), mime: 'audio/wav', filename: 'speech.wav',
        seed: 7, voice: 'de', f0_hz: 118.4, language: 'DE',
      },
    }
    const view = await mountPage()
    const vm = view.vm as any
    triggers(view)[0]!.vm.$emit('click')
    await vi.waitFor(() => expect(vm.samples).toHaveLength(1))

    expect(calls[0]!.url).toMatch(/\/api\/speech$/)
    expect(calls[0]!.body).toMatchObject({ system: 'espeak', text: 'Guten Morgen', enable_streaming: true })
    expect(vm.results.espeak).toMatchObject({
      url: 'blob:speech', label: 'de', f0: 118.4, spoken: 'de', refusal: '', done: true,
    })
    const blob = (URL.createObjectURL as any).mock.calls[0][0] as Blob
    expect([blob.type, blob.size]).toEqual(['audio/wav', 4])
    expect(triggers(view)[0]!.props('running')).toBe(false)
  })

  it('a refusal in the last frame is said in the column, with its cause', async () => {
    answer = { http_status: 503, body: { success: false, error: 'Piper wrote no audio' } }
    const view = await mountPage()
    const vm = view.vm as any
    triggers(view)[0]!.vm.$emit('click')
    await vi.waitFor(() => expect(vm.results.espeak.done).toBe(true))
    expect(vm.results.espeak.refusal).toBe('Piper wrote no audio')
    expect(vm.samples).toHaveLength(0)

    answer = { http_status: 503, body: { success: false } }
    triggers(view)[0]!.vm.$emit('click')
    await vi.waitFor(() => expect(vm.results.espeak.refusal).toBe(
      i18n.global.t('compare.voice.failed', { status: 503 })))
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
