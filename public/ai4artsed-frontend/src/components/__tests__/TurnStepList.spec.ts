import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, h, nextTick } from 'vue'
import i18n from '@/i18n'
import TurnStepList from '../TurnStepList.vue'
import ResonaVoice from '../ResonaVoice.vue'
import { usePromptPhaseText } from '@/composables/usePromptPhaseText'
import {
  beginRunStream,
  noteRunPhase,
  endRunStream,
  type RunOwner,
  type TurnStep,
} from '@/composables/useRunPlace'

// The reply spot as Together, Contesting and Help build it: the rows of
// usePromptPhaseText() in TurnStepList.
const Harness = defineComponent({
  setup() {
    const { promptSteps } = usePromptPhaseText()
    return () => h(TurnStepList, { rows: promptSteps.value })
  },
})

const done = (n: number, seconds: number, calls: TurnStep['calls']): TurnStep => ({
  n, calls, returned: 0, refused: 0, now: null, part: 0, seconds,
})

let owner: RunOwner | null = null

function rowsText(w: ReturnType<typeof mount>): string[] {
  const cells = w.findAll('.turn-steps > span')
  const rows: string[] = []
  for (let i = 0; i < cells.length; i += 3) {
    rows.push(cells.slice(i, i + 3).map((c) => c.text()).join(' | '))
  }
  return rows
}

describe('TurnStepList — the steps of a chat turn at the reply spot', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    i18n.global.locale.value = 'en'
    owner = {}
    beginRunStream(owner, 'connecting')
  })

  afterEach(() => {
    if (owner) endRunStream(owner)
    owner = null
    vi.useRealTimers()
  })

  it('lists each step with its kinds, objects and seconds, and the answer under a spent budget', async () => {
    noteRunPhase({
      phase: 'thinking',
      step: 6,
      count: 5,
      steps: [
        done(1, 35, [
          { kind: 'library', act: 'search', object: 'ästhetische Forschung' },
          { kind: 'webSearch', act: 'search', object: 'Rheinberger Experimentalsystem' },
        ]),
        done(2, 48, [
          { kind: 'page', act: 'read', object: 'kubi-online.de/artikel/wissen-kuenste' },
          { kind: 'page', act: 'read', object: 'kubi-online.de/artikel/den-raendern' },
        ]),
        done(5, 27, [
          { kind: 'library', act: 'search', object: 'Rheinberger', outcome: 'miss' },
        ]),
        { n: 6, calls: [], returned: 0, refused: 2, now: 'answer', part: 1, seconds: null },
      ],
    }, owner!)
    const w = mount(Harness, { global: { plugins: [i18n] } })
    await vi.advanceTimersByTimeAsync(3_000)
    await nextTick()

    expect(rowsText(w)).toEqual([
      '1 | Knowledge Library: “ästhetische Forschung” · Web search: “Rheinberger Experimentalsystem” | 0:35',
      '2 | Web pages: kubi-online.de/artikel/wissen-kuenste, kubi-online.de/artikel/den-raendern | 0:48',
      '5 | Knowledge Library: “Rheinberger” no hits | 0:27',
      '6 | Maximum search steps reached: 2 further calls not made | ',
      ' | Answer | 0:03',
    ])
    // The ring stands on the running row only.
    expect(w.findAll('.ts-ring')).toHaveLength(1)
    w.unmount()
  })

  it('counts kinds without naming anything where the server sent no objects (kids, youth)', async () => {
    noteRunPhase({
      phase: 'thinking',
      step: 3,
      count: 2,
      steps: [
        done(1, 35, [
          { kind: 'library', act: 'search' },
          { kind: 'library', act: 'search' },
          { kind: 'webSearch', act: 'search' },
        ]),
        done(2, 48, [{ kind: 'page', act: 'read' }, { kind: 'page', act: 'read' }]),
        { n: 3, calls: [], returned: 0, refused: 0, now: 'model', part: 0, seconds: null },
      ],
    }, owner!)
    const w = mount(Harness, { global: { plugins: [i18n] } })
    await vi.advanceTimersByTimeAsync(12_000)
    await nextTick()

    expect(rowsText(w)).toEqual([
      '1 | Knowledge Library: 2 searches · Web search: 1 search | 0:35',
      '2 | Web pages: 2 read | 0:48',
      '3 | Language model computing | 0:12',
    ])
    w.unmount()
  })

  it('shows a returned draft in its step and the next call under it', async () => {
    noteRunPhase({
      phase: 'thinking',
      step: 2,
      count: 0,
      steps: [
        done(1, 10, [{ kind: 'document', act: 'read', object: 'Experimentalsysteme' }]),
        { n: 2, calls: [], returned: 1, refused: 0, now: 'model', part: 1, seconds: null },
      ],
    }, owner!)
    const w = mount(Harness, { global: { plugins: [i18n] } })
    await nextTick()
    expect(rowsText(w)).toEqual([
      '1 | Document: Experimentalsysteme | 0:10',
      '2 | Source check: draft returned | ',
      ' | Language model computing | 0:00',
    ])
    w.unmount()
  })

  it('has no rows while the answer is written', async () => {
    noteRunPhase({
      phase: 'writing',
      step: 1,
      count: 0,
      steps: [{ n: 1, calls: [], returned: 0, refused: 0, now: 'model', part: 0, seconds: null }],
    }, owner!)
    const w = mount(Harness, { global: { plugins: [i18n] } })
    await nextTick()
    expect(w.findAll('.turn-steps > span')).toHaveLength(0)
    w.unmount()
  })

  it('takes the place of the phase line in ResonaVoice', async () => {
    const w = mount(ResonaVoice, {
      props: {
        speak: 'listening',
        trail: [],
        statusNote: 'Preparing reply…',
        statusSteps: [{
          key: 's1', n: 1, running: true, seconds: 4,
          segments: [{ text: 'Language model computing', tone: 'plain' }],
        }],
      },
      global: { plugins: [i18n] },
    })
    await nextTick()
    expect(w.find('.turn-steps-note').exists()).toBe(true)
    expect(w.find('.turn-steps-note').attributes('role')).toBe('status')
    expect(w.find('.turn-phase-note').exists()).toBe(false)
    await w.setProps({ statusSteps: [] })
    expect(w.find('.turn-steps-note').exists()).toBe(false)
    expect(w.find('.turn-phase-note').text()).toContain('Preparing reply…')
    w.unmount()
  })
})

// A reply spot bound to its own stream (`usePromptPhaseText({ owner })`).
function harnessFor(by: () => RunOwner | null, keepWhileWriting = false) {
  return defineComponent({
    setup() {
      const { promptSteps } = usePromptPhaseText({ owner: by, keepWhileWriting })
      return () => h(TurnStepList, { rows: promptSteps.value })
    },
  })
}

const running = (n: number, now: TurnStep['now'], calls: TurnStep['calls'] = []): TurnStep => ({
  n, calls, returned: 0, refused: 0, now, part: 0, seconds: null,
})

describe('TurnStepList — whose steps, and when they stand', () => {
  const opened: RunOwner[] = []
  function open(): RunOwner {
    const o: RunOwner = {}
    opened.push(o)
    beginRunStream(o, 'connecting')
    return o
  }

  beforeEach(() => {
    vi.useFakeTimers()
    i18n.global.locale.value = 'en'
  })

  afterEach(() => {
    for (const o of opened.splice(0)) endRunStream(o)
    i18n.global.locale.value = 'en'
    vi.useRealTimers()
  })

  it('shows the steps of its own stream, not those of a stream opened before it', async () => {
    const generation = open()
    const help = open()
    noteRunPhase({ phase: 'thinking', step: 1, steps: [
      running(1, 'tools', [{ kind: 'library', act: 'search', object: 'Together query' }]),
    ] }, generation)
    noteRunPhase({ phase: 'searching', step: 1, steps: [
      running(1, 'tools', [{ kind: 'handbook', act: 'read' }]),
    ] }, help)
    const own = mount(harnessFor(() => help), { global: { plugins: [i18n] } })
    const footerView = mount(Harness, { global: { plugins: [i18n] } })
    await nextTick()
    expect(rowsText(own)).toEqual(['1 | Handbook: 1 read | 0:00'])
    expect(rowsText(footerView)[0]).toContain('Together query')
  })

  it('names the running call while its tool runs', async () => {
    const o = open()
    noteRunPhase({ phase: 'reading', step: 2, steps: [
      done(1, 4, [{ kind: 'webSearch', act: 'search', object: 'Rheinberger' }]),
      running(2, 'tools', [{ kind: 'page', act: 'read', object: 'kubi-online.de/a' }]),
    ] }, o)
    const w = mount(harnessFor(() => o), { global: { plugins: [i18n] } })
    await nextTick()
    expect(rowsText(w)[1]).toBe('2 | Web page: kubi-online.de/a | 0:00')
    expect(w.findAll('.ts-ring')).toHaveLength(1)
  })

  it('gives way to the answer, but stands while the tools of a round with a preamble run', async () => {
    const o = open()
    noteRunPhase({ phase: 'writing', step: 1, steps: [
      running(1, 'tools', [{ kind: 'library', act: 'search', object: 'x' }]),
    ] }, o)
    const w = mount(harnessFor(() => o), { global: { plugins: [i18n] } })
    await nextTick()
    expect(rowsText(w)).toHaveLength(1)
    noteRunPhase({ phase: 'writing', step: 2, steps: [
      done(1, 3, [{ kind: 'library', act: 'search', object: 'x' }]),
      running(2, 'model'),
    ] }, o)
    await nextTick()
    expect(rowsText(w)).toEqual([])
    const kept = mount(harnessFor(() => o, true), { global: { plugins: [i18n] } })
    await nextTick()
    expect(rowsText(kept)).toEqual([
      '1 | Knowledge Library: “x” | 0:03',
      '2 | Language model computing | 0:00',
    ])
  })

  it('counts a call without an object that failed as failed, in the muted tone', async () => {
    const o = open()
    noteRunPhase({ phase: 'thinking', step: 2, steps: [
      done(1, 2, [
        { kind: 'generation', act: 'request' },
        { kind: 'generation', act: 'request', outcome: 'failed' },
      ]),
      running(2, 'model'),
    ] }, o)
    const w = mount(harnessFor(() => o), { global: { plugins: [i18n] } })
    await nextTick()
    expect(rowsText(w)[0]).toBe('1 | Generations: 1 requested, 1 failed | 0:02')
    expect(w.find('.ts-muted').text()).toBe('1 failed')
  })

  it('takes a kind the current locale lacks from English', async () => {
    i18n.global.mergeLocaleMessage('en', { llmStatus: { steps: { kinds: { specOnly: 'Spec kind' } } } })
    i18n.global.locale.value = 'de'
    const o = open()
    noteRunPhase({ phase: 'thinking', step: 2, steps: [
      done(1, 1, [{ kind: 'specOnly', act: 'search' }]),
      running(2, 'model'),
    ] }, o)
    const w = mount(harnessFor(() => o), { global: { plugins: [i18n] } })
    await nextTick()
    expect(rowsText(w)[0]).toBe('1 | Spec kind: 1 Suche | 0:01')
  })
})
