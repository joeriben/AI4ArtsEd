/**
 * The chat comparisons can be stopped at their trigger (UCD-771, 2026-12-14).
 *
 * System Prompts and Model Comparison (Transformers Lab) put one message to
 * three columns at once through composables/useChatColumns.ts; the round is
 * the store's and outlives the surface. The deprecated, unrouted language-model
 * comparison (views/compare/llm_model_comparison.vue) takes its own round and
 * its own button. Held here:
 *
 * - the trigger is cancellable while the round is out;
 * - the press aborts every column's turn that is still out (the chat stream
 *   closes), a column that answered before keeps its answer, a cut-off column
 *   says that it was stopped, no error line is written and nothing is told to
 *   Help about the round;
 * - no further turn is started;
 * - the store-held round is not stopped when its surface goes; the
 *   deprecated surface's own round is.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

const http = vi.hoisted(() => ({ chat: vi.fn() }))
vi.mock('@/lib/chatTurn', async (original) => ({
  ...(await original<typeof import('@/lib/chatTurn')>()),
  chatTurn: http.chat,
}))

import { RunAbortedError } from '@/services/directRun'
import ShellRun from '@/components/ShellRun.vue'
import MediaInputBox from '@/components/MediaInputBox.vue'
import GenerationButton from '@/components/GenerationButton.vue'
import { useSystemPromptCompareStore } from '@/stores/systemPromptCompare'
import { useSystemPromptAcrossModelsStore } from '@/stores/systemPromptAcrossModels'
import { useLlmModelCompareStore } from '@/stores/llmModelCompare'
import SystemPromptComparison from '../compare/system_prompt_comparison.vue'
import SystemPromptAcrossModels from '../latent_lab/system_prompt_across_models.vue'
import LlmModelComparison from '../compare/llm_model_comparison.vue'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
;(globalThis as any).ResizeObserver ??= NoWatcher

interface Call { url: string; body: any; signal?: AbortSignal; resolve: (v: any) => void }
let calls: Call[] = []
let wrapper: VueWrapper | null = null

/** Every turn waits until the test answers it, and an abort rejects it as the stream would. */
function holdEveryTurn() {
  http.chat.mockImplementation((url: string, body: any, opts: { signal?: AbortSignal } = {}) =>
    new Promise((resolve, reject) => {
      if (opts.signal?.aborted) return reject(new RunAbortedError())
      calls.push({ url, body, signal: opts.signal, resolve })
      opts.signal?.addEventListener('abort', () => reject(new RunAbortedError()), { once: true })
    }))
}

beforeEach(() => {
  calls = []
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, status: 200, json: async () => ({}) })))
  holdEveryTurn()
})

afterEach(() => {
  // A store-held round that a test left out is answered, so nothing waits on.
  calls.forEach(c => c.resolve({ reply: '' }))
  wrapper?.unmount()
  wrapper = null
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

const STOPPED = () => i18n.global.t('common.stopped')

const ROUND_SURFACES = [
  {
    name: 'System Prompts',
    component: SystemPromptComparison,
    store: () => useSystemPromptCompareStore(),
    prepare: () => {},
  },
  {
    name: 'Model Comparison (Transformers Lab)',
    component: SystemPromptAcrossModels,
    store: () => useSystemPromptAcrossModelsStore(),
    // A column with no model sits the round out; all three get one here.
    prepare: () => useSystemPromptAcrossModelsStore().preselect(['local/a', 'local/b', 'local/c']),
  },
]

async function mountWithMessage(component: any) {
  wrapper = shallowMount(component, {
    global: { plugins: [i18n], stubs: { ShellRun: true }, provide: { shellFrame: false } },
  })
  await flushPromises()
  wrapper.findComponent(MediaInputBox).vm.$emit('update:value', 'Hello there')
  await flushPromises()
  return wrapper
}

describe.each(ROUND_SURFACES)('$name - the stop at the trigger', ({ component, store, prepare }) => {
  it('is offered while the round is out, and the press ends it without an error line', async () => {
    prepare()
    const view = await mountWithMessage(component)
    const run = view.findComponent(ShellRun)
    expect(run.props('cancellable')).toBe(true)
    expect(run.props('ready')).toBe(true)

    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(3)
    for (const c of calls) {
      expect(c.url).toContain('/api/chat/stream')
      expect(c.signal).toBeInstanceOf(AbortSignal)
    }

    // Column 1 answers; columns 2 and 3 are out when the stop is pressed.
    calls[0]!.resolve({ reply: 'first reply' })
    await flushPromises()

    run.vm.$emit('cancel')
    await flushPromises()

    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(calls[2]!.signal!.aborted).toBe(true)
    expect(run.props('running')).toBe(false)
    expect(run.props('stopping')).toBe(false)
    expect(calls).toHaveLength(3)

    const s = store() as any
    const last = (i: number) => s.columns[i].messages.at(-1)
    expect(last(0)).toMatchObject({ role: 'assistant', content: 'first reply' })
    for (const i of [1, 2]) {
      expect(last(i)).toMatchObject({ role: 'assistant', content: STOPPED(), failed: true })
    }
    const said = s.columns.flatMap((c: any) => c.messages.map((m: any) => m.content))
    expect(said).not.toContain(i18n.global.t('compare.shared.error'))
    expect(said).not.toContain(i18n.global.t('compare.shared.noResponse'))
    // A stopped round has nothing to tell Help about.
    expect(s.lastRound ?? null).toBeNull()
  })

  it('a new round after a stop starts cleanly', async () => {
    prepare()
    const view = await mountWithMessage(component)
    const run = view.findComponent(ShellRun)
    run.vm.$emit('run')
    await flushPromises()
    run.vm.$emit('cancel')
    await flushPromises()
    expect(run.props('running')).toBe(false)
    view.findComponent(MediaInputBox).vm.$emit('update:value', 'Again')
    await flushPromises()
    run.vm.$emit('run')
    await flushPromises()
    expect(run.props('running')).toBe(true)
    expect(calls).toHaveLength(6)
    expect(calls.slice(3).every(c => !c.signal!.aborted)).toBe(true)
  })

  it('the round is the store\'s and is not stopped when the surface goes', async () => {
    prepare()
    const view = await mountWithMessage(component)
    view.findComponent(ShellRun).vm.$emit('run')
    await flushPromises()
    expect(calls).toHaveLength(3)
    view.unmount()
    wrapper = null
    expect(calls.some(c => c.signal!.aborted)).toBe(false)
  })
})

describe('Language-model comparison (deprecated, unrouted) - the stop at its button', () => {
  async function mountLegacy() {
    wrapper = shallowMount(LlmModelComparison, { global: { plugins: [i18n] } })
    await flushPromises()
    wrapper.findComponent(MediaInputBox).vm.$emit('update:value', 'Hello there')
    await flushPromises()
    return wrapper
  }

  it('the button is cancellable, and cancel ends the round without an error line', async () => {
    const view = await mountLegacy()
    const button = view.findComponent(GenerationButton)
    expect(button.props('cancellable')).toBe(true)

    button.vm.$emit('click')
    await flushPromises()
    expect(button.props('executing')).toBe(true)
    expect(calls).toHaveLength(3)

    calls[0]!.resolve({ reply: 'first reply' })
    await flushPromises()
    button.vm.$emit('cancel')
    await flushPromises()

    expect(calls[1]!.signal!.aborted).toBe(true)
    expect(calls[2]!.signal!.aborted).toBe(true)
    expect(button.props('executing')).toBe(false)
    expect(button.props('stopping')).toBe(false)
    expect(calls).toHaveLength(3)
    const s = useLlmModelCompareStore()
    expect(s.columns[0]!.messages.at(-1)).toMatchObject({ role: 'assistant', content: 'first reply' })
    expect(s.columns[1]!.messages.at(-1)).toMatchObject({ role: 'assistant', content: STOPPED() })
    const said = s.columns.flatMap(c => c.messages.map(m => m.content))
    expect(said).not.toContain(i18n.global.t('compare.shared.error'))
  })

  it('leaving the surface stops its round', async () => {
    const view = await mountLegacy()
    view.findComponent(GenerationButton).vm.$emit('click')
    await flushPromises()
    expect(calls).toHaveLength(3)
    view.unmount()
    wrapper = null
    expect(calls.every(c => c.signal!.aborted)).toBe(true)
  })
})
