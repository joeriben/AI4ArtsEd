/**
 * Tokenisation across languages can be stopped at its trigger (UCD-771,
 * 2026-12-14).
 *
 * A sentence of one's own is translated into every other language of the
 * platform, one model call after the other, and each translation is cut into
 * tokens. Held here:
 *
 * - the trigger in the bar is cancellable while the comparison runs;
 * - the press aborts the translation that is out, no further language is
 *   asked, and the comparison ends without a message;
 * - leaving the surface stops the comparison.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n, { SUPPORTED_LANGUAGES } from '@/i18n'

const http = vi.hoisted(() => ({ stream: vi.fn() }))
vi.mock('@/services/directRun', async (original) => ({
  ...(await original<typeof import('@/services/directRun')>()),
  postStreamedRun: http.stream,
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import MediaInputBox from '@/components/MediaInputBox.vue'
import TokenizationComparison from '../latent_lab/tokenization_comparison.vue'

interface Call { path: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let calls: Call[] = []
let tokenizeCalls = 0
let wrapper: VueWrapper | null = null

/** The tokenizer list and every cut answer at once: they hold no model. */
function serveTokenizer() {
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    if (init?.signal?.aborted) throw new DOMException('aborted', 'AbortError')
    if (String(url).endsWith('/api/text/tokenizers')) {
      return { ok: true, status: 200, json: async () => ({
        tokenizers: [{ id: 'Qwen/Qwen3-4B', label: 'Qwen3', role: 'platform_text', available: true, window: 40960 }],
      }) }
    }
    // The cuts of the comparison carry its signal; the cut that follows the
    // typing (on a timer) carries none and is not counted.
    if (init?.signal) tokenizeCalls++
    return { ok: true, status: 200, json: async () => ({
      model_id: 'Qwen/Qwen3-4B', label: 'Qwen3', role: 'platform_text',
      tokens: [{ s: 'a', raw: 'a', id: 1 }], count: 1, vocab: 10, matrix: null, window: 40960,
    }) }
  }))
}

/** Every translation waits until the test answers it, and an abort rejects it as fetch would. */
function holdEveryTranslation() {
  http.stream.mockImplementation((path: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ path, body, signal: opts.signal, resolve })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

beforeEach(() => {
  calls = []
  tokenizeCalls = 0
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  serveTokenizer()
  holdEveryTranslation()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

/** Mounted with a sentence of its own, so every other language is translated. */
async function mountSurface() {
  wrapper = shallowMount(TokenizationComparison, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  wrapper.findComponent(MediaInputBox).vm.$emit('update:value', 'a sentence nobody has translated yet')
  await flushPromises()
  return wrapper
}

/** Starts the comparison and answers translations until one is out. */
async function startUntilATranslationIsOut(view: VueWrapper) {
  const run = view.findComponent(ShellRun)
  run.vm.$emit('run')
  await flushPromises()
  expect(run.props('running')).toBe(true)
  expect(calls).toHaveLength(1)
  return run
}

describe('Tokenisation across languages - the stop at the trigger', () => {
  it('is offered, aborts the translation that is out and asks no further language', async () => {
    const view = await mountSurface()
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    expect(run.props('ready')).toBe(true)

    await startUntilATranslationIsOut(view)
    expect(calls[0]!.path).toBe('/api/schema/pipeline/translate')
    expect(calls[0]!.signal).toBeInstanceOf(AbortSignal)

    // One language is answered; the next translation is out when the stop is pressed.
    calls[0]!.resolve({ status: 200, data: { status: 'success', translated_text: 'translated' } })
    await flushPromises()
    expect(calls).toHaveLength(2)
    const cutsBeforeStop = tokenizeCalls

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    // No further language: no translation and no cut after the stop.
    expect(calls).toHaveLength(2)
    expect(tokenizeCalls).toBe(cutsBeforeStop)
    // Only the languages finished before the stop stand as rows.
    const rows = view.findAll('.tkc-row')
    expect(rows.length).toBeGreaterThan(0)
    expect(rows.length).toBeLessThan(SUPPORTED_LANGUAGES.length)
  })

  it('a new comparison after a stop starts cleanly', async () => {
    const view = await mountSurface()
    const run = await startUntilATranslationIsOut(view)
    run.vm.$emit('cancel')
    await flushPromises()
    expect(run.props('running')).toBe(false)
    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(2)
    expect(calls[1]!.signal!.aborted).toBe(false)
  })

  it('leaving the surface stops the comparison', async () => {
    const view = await mountSurface()
    await startUntilATranslationIsOut(view)
    view.unmount()
    wrapper = null
    expect(calls[0]!.signal!.aborted).toBe(true)
  })
})
