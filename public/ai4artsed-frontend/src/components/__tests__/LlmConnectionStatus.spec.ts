import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import i18n from '@/i18n'
import LlmConnectionStatus from '../LlmConnectionStatus.vue'
import {
  beginRunStream,
  touchRunBeat,
  noteRunPhase,
  noteRunPlace,
  markRunInterrupted,
  dismissRunInterruption,
  endRunStream,
  type RunOwner,
} from '@/composables/useRunPlace'

let currentOwner: RunOwner | null = null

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
})
