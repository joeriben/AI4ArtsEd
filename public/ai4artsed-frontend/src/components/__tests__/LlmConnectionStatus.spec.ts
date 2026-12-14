import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import i18n from '@/i18n'
import LlmConnectionStatus from '../LlmConnectionStatus.vue'
import { openModelSteckbrief } from '@/composables/useModelSteckbrief'
import {
  beginRunStream,
  touchRunBeat,
  noteRunPhase,
  noteRunPlace,
  markRunInterrupted,
  dismissRunInterruption,
  endRunStream,
  type RunOwner,
  type TurnStep,
} from '@/composables/useRunPlace'

vi.mock('@/composables/useModelSteckbrief', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/composables/useModelSteckbrief')>()),
  openModelSteckbrief: vi.fn(),
}))

let currentOwner: RunOwner | null = null

const card = () => document.body.querySelector('.info-card') as HTMLElement | null

function rest(el: Element) {
  el.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' }))
}

function stubRect(el: Element, r: { left: number; right: number; top: number; bottom: number }) {
  el.getBoundingClientRect = () => ({
    ...r,
    x: r.left,
    y: r.top,
    width: r.right - r.left,
    height: r.bottom - r.top,
    toJSON: () => ({}),
  }) as DOMRect
}

const searching = (n: number): TurnStep => ({
  n,
  calls: [{ kind: 'library', act: 'search', object: 'Lehrforschung' }],
  returned: 0, refused: 0, now: 'tools', part: 0, seconds: null,
})

describe('LlmConnectionStatus — platform-wide footer indicator & .bar-place consolidation', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    i18n.global.locale.value = 'de'
    if (currentOwner) {
      endRunStream(currentOwner)
      currentOwner = null
    }
    dismissRunInterruption()
  })

  afterEach(() => {
    if (currentOwner) {
      endRunStream(currentOwner)
      currentOwner = null
    }
    dismissRunInterruption()
    vi.useRealTimers()
  })

  it('stays completely quiet when idle', () => {
    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] } })
    expect(w.find('.llm-conn-status').exists()).toBe(false)
    w.unmount()
  })

  it('shows active language model status, step counter, .wait-ring, and MM:SS clock during tool rounds', async () => {
    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, 'connecting')
    touchRunBeat(owner)
    noteRunPlace({ model: 'openrouter/google/gemini-4-neon', local: false }, owner)
    noteRunPhase({ phase: 'reading', step: 2, count: 2 }, owner)

    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] } })
    await vi.advanceTimersByTimeAsync(14_000)
    await w.vm.$nextTick()

    expect(w.find('.llm-conn-status.active').exists()).toBe(true)
    expect(w.find('.wait-ring').exists()).toBe(true)
    expect(w.text()).toContain('Sprachmodell aktiv · Schritt 2')
    expect(w.text()).toContain('0:14')

    endRunStream(owner)
    currentOwner = null
    await w.vm.$nextTick()
    expect(w.find('.llm-conn-status').exists()).toBe(false)
    w.unmount()
  })

  it('opens the model and the steps in a card at the chip end edge, also under a pointer that rested before the first step', async () => {
    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, 'connecting')
    noteRunPlace({ model: 'openrouter/google/gemini-4-neon', local: false }, owner)

    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] }, attachTo: document.body })
    await w.vm.$nextTick()
    const chip = w.find('.llm-conn-status')
    stubRect(chip.element, { left: 900, right: 1180, top: 760, bottom: 784 })
    expect(chip.attributes('title')).toBeTruthy()

    // The pointer comes to rest while the connection is made: no card yet.
    rest(chip.element)
    await vi.advanceTimersByTimeAsync(400)
    await w.vm.$nextTick()
    expect(card()).toBeNull()

    // The first step arrives under it.
    noteRunPhase({ phase: 'searching', step: 1, count: 0, steps: [searching(1)] }, owner)
    await w.vm.$nextTick()
    const c = card()!
    expect(c).not.toBeNull()
    expect(chip.attributes('title')).toBeUndefined()
    expect(c.classList.contains('end')).toBe(true)
    expect(c.classList.contains('rtl')).toBe(false)
    expect(c.style.left).toBe('1180px')
    expect(c.style.top).toBe('752px')
    expect(c.querySelector('.llm-conn-card-head')?.textContent).toContain('gemini-4-neon')
    expect(c.textContent).toContain('Wissensbibliothek')
    expect(c.textContent).toContain('Lehrforschung')
    expect(c.querySelector('.wait-ring')).not.toBeNull()

    // The answer is written: the card keeps the steps.
    noteRunPhase({ phase: 'writing', step: 2, count: 0, steps: [
      { ...searching(1), now: null, seconds: 3 },
      { n: 2, calls: [], returned: 0, refused: 0, now: 'model', part: 0, seconds: null },
    ] }, owner)
    await w.vm.$nextTick()
    expect(card()!.textContent).toContain('Lehrforschung')

    // The turn ends: chip and card go, without a pointer leaving anything …
    endRunStream(owner)
    currentOwner = null
    await w.vm.$nextTick()
    expect(w.find('.llm-conn-status').exists()).toBe(false)
    expect(card()).toBeNull()

    // … and the next turn does not bring the card back with nobody on the chip.
    const next: RunOwner = {}
    currentOwner = next
    beginRunStream(next, 'connecting')
    noteRunPhase({ phase: 'searching', step: 1, count: 0, steps: [searching(1)] }, next)
    await vi.advanceTimersByTimeAsync(400)
    await w.vm.$nextTick()
    expect(w.find('.llm-conn-status.active').exists()).toBe(true)
    expect(card()).toBeNull()
    w.unmount()
  })

  it('waits before it goes, stays while the pointer is on the card, and goes with a click on the chip', async () => {
    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, 'connecting')
    noteRunPlace({ model: 'openrouter/google/gemini-4-neon', local: false }, owner)
    noteRunPhase({ phase: 'searching', step: 1, count: 0, steps: [searching(1)] }, owner)
    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] }, attachTo: document.body })
    await w.vm.$nextTick()
    const chip = w.find('.llm-conn-status.active')
    rest(chip.element)
    await vi.advanceTimersByTimeAsync(400)
    await w.vm.$nextTick()
    expect(card()).not.toBeNull()

    // Off the chip on to the card within the grace: the card stays.
    chip.element.dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' }))
    await vi.advanceTimersByTimeAsync(100)
    card()!.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' }))
    await vi.advanceTimersByTimeAsync(300)
    await w.vm.$nextTick()
    expect(card()).not.toBeNull()
    // Off the card: it goes.
    card()!.dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' }))
    await w.vm.$nextTick()
    expect(card()).toBeNull()

    // Off the chip into the open: it goes once the grace is over.
    rest(chip.element)
    await vi.advanceTimersByTimeAsync(400)
    await w.vm.$nextTick()
    chip.element.dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' }))
    await vi.advanceTimersByTimeAsync(100)
    await w.vm.$nextTick()
    expect(card()).not.toBeNull()
    await vi.advanceTimersByTimeAsync(100)
    await w.vm.$nextTick()
    expect(card()).toBeNull()

    // A click on the chip opens the model's profile and takes the card down.
    rest(chip.element)
    await vi.advanceTimersByTimeAsync(400)
    await w.vm.$nextTick()
    expect(card()).not.toBeNull()
    await chip.trigger('click')
    expect(openModelSteckbrief).toHaveBeenCalled()
    expect(card()).toBeNull()
    w.unmount()
  })

  it('opens on keyboard focus, closes on Escape, and in a right-to-left page stands at the chip left edge', async () => {
    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, 'connecting')
    noteRunPhase({ phase: 'searching', step: 1, count: 0, steps: [searching(1)] }, owner)
    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] }, attachTo: document.body })
    await w.vm.$nextTick()
    const chip = w.find('.llm-conn-status.active')
    ;(chip.element as HTMLElement).style.direction = 'rtl'
    stubRect(chip.element, { left: 16, right: 296, top: 760, bottom: 784 })

    await chip.trigger('focus')
    await vi.advanceTimersByTimeAsync(400)
    await w.vm.$nextTick()
    const c = card()!
    expect(c).not.toBeNull()
    expect(c.classList.contains('rtl')).toBe(true)
    expect(c.style.left).toBe('16px')

    await chip.trigger('keydown', { key: 'Escape' })
    await w.vm.$nextTick()
    expect(card()).toBeNull()
    w.unmount()
  })

  it('keeps its title and opens no card while a run has no steps', async () => {
    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, 'connecting')
    noteRunPhase({ phase: 'thinking', step: 0, count: 0 }, owner)

    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] }, attachTo: document.body })
    await w.vm.$nextTick()
    const chip = w.find('.llm-conn-status.active')
    expect(chip.attributes('title')).toBeTruthy()
    chip.element.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' }))
    await vi.advanceTimersByTimeAsync(400)
    await w.vm.$nextTick()
    expect(document.body.querySelector('.info-card')).toBeNull()
    w.unmount()
  })

  it('shows red interrupted pill on connection drop and clears on dismiss', async () => {
    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, 'connecting')
    markRunInterrupted(owner)

    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] } })
    await w.vm.$nextTick()

    expect(w.find('.llm-conn-status.interrupted').exists()).toBe(true)
    expect(w.find('.wait-ring').exists()).toBe(false)
    expect(w.text()).toContain('Sprachmodell-Verbindung unterbrochen')

    await w.find('.llm-conn-status.interrupted').trigger('click')
    expect(w.find('.llm-conn-status').exists()).toBe(false)
    w.unmount()
  })

  it('renders consolidated local model place for GPU/media runs without claiming a language model', async () => {
    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, null)
    noteRunPlace({ model: 'flux1-dev.safetensors', local: true }, owner)

    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] } })
    await w.vm.$nextTick()

    expect(w.find('.llm-conn-status.local-place').exists()).toBe(true)
    expect(w.text()).toContain('flux1-dev')
    expect(w.text()).not.toContain('Sprachmodell')
    w.unmount()
  })

  it('shows image-check status and prompt phase text without claiming a language model (UCD-695)', async () => {
    const { defineComponent, h } = await import('vue')
    const { usePromptPhaseText } = await import('@/composables/usePromptPhaseText')
    const PhaseProbe = defineComponent({
      setup() {
        const { promptPhaseText } = usePromptPhaseText()
        return () => h('div', { class: 'phase-probe' }, promptPhaseText.value)
      },
    })

    const owner: RunOwner = {}
    currentOwner = owner
    beginRunStream(owner, 'checking_image')

    const w = mount(LlmConnectionStatus, { global: { plugins: [i18n] } })
    const probe = mount(PhaseProbe, { global: { plugins: [i18n] } })
    await vi.advanceTimersByTimeAsync(3_000)
    await w.vm.$nextTick()
    await probe.vm.$nextTick()

    expect(w.find('.llm-conn-status.active').exists()).toBe(true)
    expect(w.find('.llm-conn-status.clickable').exists()).toBe(false)
    expect(w.find('.wait-ring').exists()).toBe(true)
    expect(w.text()).toContain('Bildprüfung')
    expect(w.text()).toContain('0:03')
    expect(w.text()).not.toContain('Sprachmodell')
    expect(probe.text()).toBe('Prüft hochgeladenes Bild …')

    endRunStream(owner)
    currentOwner = null
    await w.vm.$nextTick()
    await probe.vm.$nextTick()
    expect(w.find('.llm-conn-status').exists()).toBe(false)
    expect(probe.text()).toBe('')
    probe.unmount()
    w.unmount()
  })
})
