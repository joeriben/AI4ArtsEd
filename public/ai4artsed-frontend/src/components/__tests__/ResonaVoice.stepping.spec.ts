// Stepping through the paragraphs of a turn (Together, UCD-581, 2026-11-29).
//
// One paragraph stands at a time, as on Contesting. While a voice speaks, it
// leads: the paragraph of the sounding sentence stands and the stepper is
// hidden. Without a voice, or once it has ended, no reading clock runs: one
// paragraph stands whole until the human steps with ‹ 1 / N › or the next turn
// replaces it. Lifting the reply hands over the whole reply, whichever
// paragraph stands.
//
// Without a voice the words are cut by splitVoiceSentences (Intl.Segmenter),
// which in this test environment returns a whole text as one sentence. Here it
// cuts at the sentence marks, as it does in the browser.
import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'

vi.mock('@/lib/voiceText', async (importOriginal) => {
  const real = await importOriginal<typeof import('@/lib/voiceText')>()
  return {
    ...real,
    splitVoiceSentences: (text: string) =>
      text.split(/(?<=[.!?])\s+/).map(t => t.trim()).filter(Boolean),
  }
})

import ResonaVoice, { type VoiceUtterance, type VoiceCoupling } from '../ResonaVoice.vue'

const user = (id: number, text: string): VoiceUtterance => ({ id, role: 'user', text })
const said = (id: number, text: string): VoiceUtterance => ({ id, role: 'assistant', text, liftable: true })

const cut = (text: string): string[] =>
  text.split(/(?<=[.!?])\s+/).map(t => t.trim()).filter(Boolean)

function coupling(over: Partial<VoiceCoupling> = {}): VoiceCoupling {
  return {
    piece: null,
    askedKey: null,
    pendingKey: null,
    speakingKey: null,
    blockedKey: null,
    segment: cut,
    ...over,
  }
}
function sounding(text: string, index: number, id = 0): VoiceCoupling {
  const parts = cut(text)
  return coupling({
    speakingKey: id,
    piece: { key: id, index, text: parts[index] ?? '', total: parts.length, durationMs: 900 },
  })
}

/** Mounted, and one tick on: the stepper is drawn from state the first render sets. */
async function render(trail: VoiceUtterance[], props: Record<string, unknown> = {}) {
  const w = mount(ResonaVoice, { props: { trail, stepParagraphs: true, ...props } })
  await w.vm.$nextTick()
  return w
}
type Mounted = Awaited<ReturnType<typeof render>>
const LIVE = '.turn-body:not(.turn-leaving) .sent-stack .voice-sent'
/** The pieces of the live turn, in their order. */
function standing(w: Mounted): string[] {
  return w.findAll(LIVE).map(n => n.text())
}
function stepper(w: Mounted) {
  return w.find('.para-stepper')
}
function count(w: Mounted): string {
  return w.find('.para-step-count').text().replace(/\s+/g, ' ')
}
function prev(w: Mounted) {
  return w.findAll('.para-step-btn')[0]!
}
function next(w: Mounted) {
  return w.findAll('.para-step-btn')[1]!
}

const TWO_PARAS = 'Eins hier. Zwei hier.\n\nDrei hier. Vier hier.'
// No blank line: the surface still cuts after three sentences.
const SIX = 'Eins hier. Zwei hier. Drei hier. Vier hier. Fuenf hier. Sechs hier.'

describe('ResonaVoice — stepping, with a voice', () => {
  it('replaces the paragraph as the voice moves on, with no stepper while it speaks', async () => {
    const w = await render([said(0, TWO_PARAS)], { coupling: sounding(TWO_PARAS, 0) })
    expect(standing(w)).toEqual(['Eins hier.'])
    expect(stepper(w).exists()).toBe(false)
    await w.setProps({ coupling: sounding(TWO_PARAS, 1) })
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
    await w.setProps({ coupling: sounding(TWO_PARAS, 2) })
    expect(standing(w)).toEqual(['Drei hier.'])
    expect(stepper(w).exists()).toBe(false)
    await w.setProps({ coupling: sounding(TWO_PARAS, 3) })
    expect(standing(w)).toEqual(['Drei hier.', 'Vier hier.'])
    w.unmount()
  })

  it('shows the stepper at the last spoken paragraph once the voice ends, and deletes nothing after', async () => {
    vi.useFakeTimers()
    try {
      const w = await render([said(0, TWO_PARAS)], { coupling: sounding(TWO_PARAS, 3) })
      await w.setProps({ coupling: coupling() })
      expect(standing(w)).toEqual(['Drei hier.', 'Vier hier.'])
      expect(stepper(w).exists()).toBe(true)
      expect(count(w)).toBe('2 / 2')
      await vi.advanceTimersByTimeAsync(20000)
      expect(standing(w)).toEqual(['Drei hier.', 'Vier hier.'])
      w.unmount()
    } finally {
      vi.useRealTimers()
    }
  })

  it('hands the lead back to the voice on a replay', async () => {
    const w = await render([said(0, TWO_PARAS)], { coupling: coupling() })
    await next(w).trigger('click')
    expect(standing(w)).toEqual(['Drei hier.', 'Vier hier.'])
    await w.setProps({ coupling: coupling({ askedKey: 0 }) })
    expect(stepper(w).exists()).toBe(false)
    await w.setProps({ coupling: sounding(TWO_PARAS, 0) })
    expect(standing(w)).toEqual(['Eins hier.'])
    await w.setProps({ coupling: sounding(TWO_PARAS, 1) })
    await w.setProps({ coupling: coupling() })
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
    expect(count(w)).toBe('1 / 2')
    w.unmount()
  })
})

describe('ResonaVoice — stepping, without a voice', () => {
  it('stands the first paragraph at once and keeps it, with no reading clock', async () => {
    vi.useFakeTimers()
    try {
      const w = await render([said(0, TWO_PARAS)], { coupling: coupling() })
      expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
      expect(count(w)).toBe('1 / 2')
      await vi.advanceTimersByTimeAsync(20000)
      expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
      w.unmount()
    } finally {
      vi.useRealTimers()
    }
  })

  it('works the same with no coupling at all', async () => {
    const w = await render([said(0, TWO_PARAS)])
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
    expect(count(w)).toBe('1 / 2')
    w.unmount()
  })

  it('steps forward and back, and disables the button at either end', async () => {
    const w = await render([said(0, SIX)], { coupling: coupling() })
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.', 'Drei hier.'])
    expect(prev(w).attributes('disabled')).toBeDefined()
    expect(next(w).attributes('disabled')).toBeUndefined()
    await next(w).trigger('click')
    expect(standing(w)).toEqual(['Vier hier.', 'Fuenf hier.', 'Sechs hier.'])
    expect(count(w)).toBe('2 / 2')
    expect(next(w).attributes('disabled')).toBeDefined()
    expect(prev(w).attributes('disabled')).toBeUndefined()
    await next(w).trigger('click')
    expect(count(w)).toBe('2 / 2')
    await prev(w).trigger('click')
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.', 'Drei hier.'])
    expect(count(w)).toBe('1 / 2')
    w.unmount()
  })

  it('carries the labels on the buttons', async () => {
    const w = await render([said(0, TWO_PARAS)], {
      coupling: coupling(), prevParagraphLabel: 'Zurück', nextParagraphLabel: 'Weiter' })
    expect(prev(w).attributes('aria-label')).toBe('Zurück')
    expect(next(w).attributes('title')).toBe('Weiter')
    w.unmount()
  })

  it('shows no stepper for a reply of one paragraph', async () => {
    const w = await render([said(0, 'Eins hier. Zwei hier.')], { coupling: coupling() })
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
    expect(stepper(w).exists()).toBe(false)
    w.unmount()
  })

  it('shows no stepper while the reply is still arriving', async () => {
    vi.useFakeTimers()
    try {
      const w = await render([said(0, '')], { streamingId: 0, coupling: coupling() })
      await w.setProps({ trail: [said(0, 'Eins hier. Zwei hier.\n\nDrei hier. Vier')] })
      expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
      expect(stepper(w).exists()).toBe(false)
      await w.setProps({ trail: [said(0, TWO_PARAS)], streamingId: null })
      expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
      expect(count(w)).toBe('1 / 2')
      w.unmount()
    } finally {
      vi.useRealTimers()
    }
  })

  it('stands the paragraph calmly when the browser holds the voice back', async () => {
    const w = await render([said(0, TWO_PARAS)], { coupling: coupling({ askedKey: 0, blockedKey: 0 }) })
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
    expect(count(w)).toBe('1 / 2')
    w.unmount()
  })

  it('stands the paragraph calmly when the voice cut it differently', async () => {
    const w = await render([said(0, TWO_PARAS)], {
      coupling: coupling({
        askedKey: 0,
        speakingKey: 0,
        piece: { key: 0, index: 0, text: 'Eins hier.', total: 9, durationMs: 900 },
      }),
    })
    expect(standing(w)).toEqual(['Eins hier.', 'Zwei hier.'])
    expect(count(w)).toBe('1 / 2')
    w.unmount()
  })
})

describe('ResonaVoice — lifting a stepped reply', () => {
  it('hands over the whole reply, whichever paragraph stands', async () => {
    const w = await render([said(0, TWO_PARAS)], { coupling: coupling() })
    await next(w).trigger('click')
    await w.find('.lift-btn').trigger('click')
    const lifted = w.emitted('lift')
    expect(lifted).toHaveLength(1)
    expect((lifted![0]![0] as VoiceUtterance).text).toBe(TWO_PARAS)
    w.unmount()
  })
})

describe('ResonaVoice — the stepped turn goes with the next one', () => {
  it('is replaced by the next turn, which opens at its first paragraph', async () => {
    const w = await render([user(0, 'Frage.'), said(1, TWO_PARAS)], { coupling: coupling() })
    await next(w).trigger('click')
    expect(standing(w)).toEqual(['Drei hier.', 'Vier hier.'])
    await w.setProps({
      trail: [user(0, 'Frage.'), said(1, TWO_PARAS), user(2, 'Und?'), said(3, 'Neu hier.\n\nNoch was.')] })
    expect(standing(w)).toEqual(['Neu hier.'])
    expect(count(w)).toBe('1 / 2')
    expect(w.findAll('.turn-leaving .voice-sent').map(n => n.text())).toEqual(['Drei hier.', 'Vier hier.'])
    w.unmount()
  })
})

describe('ResonaVoice — the stepped turn taken back', () => {
  it('clears the turn when its text is taken back, with a voice', async () => {
    const w = await render([said(0, TWO_PARAS)], { streamingId: 0, coupling: sounding(TWO_PARAS, 2) })
    expect(standing(w)).toEqual(['Drei hier.'])
    await w.setProps({ trail: [said(0, '')], coupling: coupling({ askedKey: 0 }) })
    expect(standing(w)).toEqual([])
    expect(stepper(w).exists()).toBe(false)
    w.unmount()
  })

  it('clears the turn when its text is taken back, without a voice, and opens the new text at its start', async () => {
    vi.useFakeTimers()
    try {
      const w = await render([said(0, '')], { streamingId: 0, coupling: coupling() })
      await w.setProps({ trail: [said(0, 'Ich sehe kurz nach. Einen Moment. Gleich.')] })
      expect(standing(w)).toEqual(['Ich sehe kurz nach.', 'Einen Moment.'])
      await w.setProps({ trail: [said(0, '')] })
      expect(standing(w)).toEqual([])
      await w.setProps({ trail: [said(0, 'Erstens.\n\nZweitens. Drittens.')], streamingId: null })
      expect(standing(w)).toEqual(['Erstens.'])
      expect(count(w)).toBe('1 / 2')
      w.unmount()
    } finally {
      vi.useRealTimers()
    }
  })

  it('stands a struck draft alone until the corrected text begins', async () => {
    vi.useFakeTimers()
    try {
      const struck = (text: string): VoiceUtterance => ({
        ...said(0, text), withdrawn: ['Der alte Entwurf.'] })
      const w = await render([said(0, '')], { streamingId: 0, coupling: coupling() })
      await w.setProps({ trail: [struck('')] })
      expect(standing(w)).toEqual(['Der alte Entwurf.'])
      expect(w.find(LIVE).classes()).toContain('withdrawn')
      await w.setProps({ trail: [struck('Ich sehe kurz nach. Einen Moment. Gleich.')] })
      expect(standing(w)).toEqual(['Ich sehe kurz nach.', 'Einen Moment.'])
      await w.setProps({ trail: [struck('')] })
      expect(standing(w)).toEqual(['Der alte Entwurf.'])
      await w.setProps({ trail: [struck('Das Bild zeigt einen Hafen.\n\nEin Boot. Ein Kran.')], streamingId: null })
      expect(standing(w)).toEqual(['Das Bild zeigt einen Hafen.'])
      expect(count(w)).toBe('1 / 2')
      expect(w.findAll(LIVE).some(n => n.classes().includes('withdrawn'))).toBe(false)
      w.unmount()
    } finally {
      vi.useRealTimers()
    }
  })
})
