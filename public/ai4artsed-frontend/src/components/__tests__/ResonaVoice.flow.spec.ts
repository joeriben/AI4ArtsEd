import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import ResonaVoice, { type VoiceUtterance } from '../ResonaVoice.vue'
import { splitForSpeech } from '@/composables/useSpeech'

const user = (id: number, text: string): VoiceUtterance => ({ id, role: 'user', text })
const said = (id: number, text: string): VoiceUtterance => ({ id, role: 'assistant', text, liftable: true })

describe('ResonaVoice (flow mode for Together & German verb particle split)', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('builds live multi-sentence turns strictly sequentially (at t=+350ms only sentence 0 is in DOM, 0 ghost gaps)', async () => {
    const fullText = [
      'Das hochgeladene Setting zeigt einen offenen Werkstattraum.',
      'Für den Einstieg bieten sich zwei Zugänge aus der Bibliothek an.',
      'Beide Materialien liegen oben nebeneinander auf dem Tisch.',
    ].join(' ')

    const w = mount(ResonaVoice, {
      props: {
        flow: true,
        speak: 'speaking',
        streamingId: 7,
        trail: [user(1, 'Wie steigen wir ein?'), said(7, fullText.slice(0, 62))],
      },
    })
    await nextTick()

    // Stream finishes with all 3 sentences at once:
    await w.setProps({
      streamingId: undefined,
      speak: 'idle',
      trail: [user(1, 'Wie steigen wir ein?'), said(7, fullText)],
    })
    await nextTick()

    // Mid-flight check at t = +350 ms: ONLY sentence 1 may exist in the DOM!
    await vi.advanceTimersByTimeAsync(350)
    const midSents = w.findAll('.voice-sent')
    expect(midSents.length).toBe(1)
    expect(midSents[0]?.attributes('aria-label')).toContain('Werkstattraum.')
    expect(w.find('.para-stepper').exists()).toBe(false)

    // Advance past sentence 1 entrance -> sentence 2 enters next (still not sentence 3!)
    await vi.advanceTimersByTimeAsync(1500)
    const afterFirstSents = w.findAll('.voice-sent')
    expect(afterFirstSents.length).toBe(2)
    expect(afterFirstSents[1]?.attributes('aria-label')).toContain('Bibliothek an.')

    // Advance past sentence 2 & 3 -> all 3 sentences stand cleanly inside one <p class="flow-para">
    await vi.advanceTimersByTimeAsync(3600)
    const finalSents = w.findAll('.voice-sent')
    expect(finalSents.length).toBe(3)
    expect(w.findAll('p.flow-para').length).toBe(1)
    w.unmount()
  })

  it('renders restored non-live turns immediately without stepper or reading-clock deletion', async () => {
    const text = [
      'Erster Satz des Seminars.',
      'Zweiter Satz leitet eine offene Frage ab.',
      'Dritter Satz verweist auf die beiden gezeigten Aufsätze.',
      'Vierter Satz schließt den kurzen Impuls ruhig ab.',
    ].join(' ')

    const wrapper = mount(ResonaVoice, {
      props: {
        flow: true,
        speak: 'idle',
        trail: [user(1, 'Wie beginnen wir im Raum?'), said(2, text)],
        liftLabel: 'Antwort → Notiz',
      },
    })

    await nextTick()
    expect(wrapper.find('.resona-voice.flow').exists()).toBe(true)
    expect(wrapper.find('.para-stepper').exists()).toBe(false)
    expect(wrapper.findAll('.voice-sent').length).toBe(4)
    wrapper.unmount()
  })

  it('shows the canonical .wait-ring while waiting (both with and without statusNote) and hides it once idle or prose arrives', async () => {
    const w = mount(ResonaVoice, {
      props: {
        flow: true,
        speak: 'listening',
        statusNote: '',
        trail: [user(1, 'Wie rahmen wir den Einstieg?')],
      },
    })
    await nextTick()
    // Even before the first phase note arrives, .wait-ring stands at the reply spot (0 pulsing)
    expect(w.find('.turn-phase-note .wait-ring').exists()).toBe(true)
    expect(w.find('.turn-phase-label').exists()).toBe(false)

    await w.setProps({ statusNote: 'Durchsucht Bibliothek und liest 2 Aufsätze …' })
    await nextTick()
    expect(w.find('.turn-phase-note .wait-ring').exists()).toBe(true)
    expect(w.find('.turn-phase-label').text()).toBe('Durchsucht Bibliothek und liest 2 Aufsätze …')

    // Once visible assistant prose arrives, the wait ring gives way to the sentences
    await w.setProps({
      trail: [user(1, 'Wie rahmen wir den Einstieg?'), said(2, 'Erster sichtbarer Satz.')],
    })
    await nextTick()
    expect(w.find('.turn-phase-note').exists()).toBe(false)

    await w.setProps({
      speak: 'idle',
      statusNote: '',
      errorNote: 'Keine Antwort eingegangen. Der Entwurf blieb erhalten (Enter sendet erneut):',
      trail: [],
    })
    await nextTick()
    expect(w.find('.turn-phase-note').exists()).toBe(false)
    expect(w.find('.wait-ring').exists()).toBe(false)
    expect(w.find('.turn-error-note').text()).toContain('Der Entwurf blieb erhalten')
    w.unmount()
  })

  it('replaces deprecated wait-pulses with canonical Wartering in SpeakButton, FigureMask, and ChatColumn', async () => {
    const SpeakButton = (await import('../SpeakButton.vue')).default
    const FigureMask = (await import('../FigureMask.vue')).default
    const ChatColumn = (await import('../ChatColumn.vue')).default

    const sb = mount(SpeakButton, { props: { waiting: true, label: 'Synthese läuft' } })
    expect(sb.attributes('aria-busy')).toBe('true')
    expect(sb.find('svg .speak-wait-arc').exists()).toBe(true)
    sb.unmount()

    const fm = mount(FigureMask, { props: { state: 'waiting', label: 'Hilfe rechnet' } })
    expect(fm.classes()).toContain('is-waiting')
    expect(fm.find('.figure-wait-ring').exists()).toBe(false)
    fm.unmount()

    const cc = mount(ChatColumn, { props: { messages: [], loading: true, tint: 0 } })
    expect(cc.find('.chat-bubble.loading .wait-ring').exists()).toBe(true)
    expect(cc.find('.typing-dots').exists()).toBe(false)
    cc.unmount()
  })

  it('splits German two-letter separable verb particles cleanly at sentence boundaries', () => {
    const sample =
      'Das leitet eine erste Untersuchungsfrage ab. Danach fängt die Werkstattphase an. Wir schlagen kein festes Rezept vor, sondern kehren die Perspektive um.'
    const pieces = splitForSpeech(sample)
    expect(pieces).toEqual([
      'Das leitet eine erste Untersuchungsfrage ab.',
      'Danach fängt die Werkstattphase an.',
      'Wir schlagen kein festes Rezept vor, sondern kehren die Perspektive um.',
    ])
  })

  it('continues to keep common abbreviations attached to their sentence', () => {
    const sample = 'Vgl. Colombo et al. (2023), z. B. S. 14 zur offenen Werkstatt. Hier beginnt Satz zwei.'
    const pieces = splitForSpeech(sample)
    expect(pieces.length).toBe(2)
    expect(pieces[0]).toContain('Colombo et al.')
    expect(pieces[1]).toBe('Hier beginnt Satz zwei.')
  })
})


describe('UCD-648 Rev. 4 copy-paste space preservation', () => {
  it('settleVoiceSentence converts inline-block word spans into clean plain text with preserved spaces', async () => {
    const { buildVoiceSentence, settleVoiceSentence } = await import('@/lib/voiceText')
    const el = buildVoiceSentence(
      'Welchen Rahmen setzt das Format, und welche Spur entsteht dabei?',
      { tag: 'span', charMode: true, spanMs: 400, extraClass: 'flow-sent' },
    )
    expect(el.querySelectorAll('.pvl-w').length).toBeGreaterThan(3)
    settleVoiceSentence(el)
    expect(el.querySelectorAll('.pvl-w').length).toBe(0)
    expect(el.classList.contains('whole')).toBe(true)
    expect(el.classList.contains('on')).toBe(true)
    expect(el.textContent).toBe('Welchen Rahmen setzt das Format, und welche Spur entsteht dabei?')
  })
})
