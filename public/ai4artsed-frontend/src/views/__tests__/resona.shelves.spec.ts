/**
 * Three-column workshop architecture on Together (Plan Rev. 9, 2026-12-04):
 *   - Left:   Eigenes Regal (kept active rotatable FlowCard entities + immediate top .keep-drop-slot on drag)
 *   - Center: Viewport-bound CSS-Grid .stage-shell / .stage-deck (46 px strip when empty, height: auto cards,
 *             0 offscreen world coords) + two-column frameless dialogue exchange & full-width open write line
 *   - Right:  Agent-Regal · Verlauf (referenced literature/scenarios filed immediately in the same turn with
 *             multi-line titles & inline click-expand, plus unkept prior-turn stage drafts grouped by type)
 *   - Teleport drag: floating preview card in document.body across column gaps, bounce-back on invalid release
 *   - Close (`x`) semantics: agent-originated stage cards return to their `#turn` slot in Agent-Regal.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.requestAnimationFrame ??= (cb: (t: number) => void) => setTimeout(() => cb(0), 0) as unknown as number
browser.cancelAnimationFrame ??= (id: number) => clearTimeout(id as never)
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })
browser.scrollTo ??= () => {}

const chatFrames: any[] = []
const sentBodies: any[] = []

vi.mock('@/lib/sseStream', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/lib/sseStream')>()
  return {
    ...actual,
    sseEvents: async function* (_url: string, body: any) {
      sentBodies.push(body)
      for (const ev of chatFrames) yield ev
    },
  }
})

vi.mock('@/composables/useCanvasRunStream', () => ({
  startCanvasRun: () => ({ done: new Promise(() => {}), runId: null, lastEventIndex: -1, cancel() {} }),
  fetchCanvasPartial: async () => null,
}))

import Resona from '../resona.vue'
import { stageServer } from './fixtures/stageServer'

const ESSAY_COLOMBO = {
  kind: 'document',
  key: 'doc:colombo_2023',
  name: 'From prompt engineering to prompt design',
  detail: 'Prompts werden im Gruppenraum als offene Forschungssonden eingesetzt.',
  facts: ['Colombo, Niederer & De Gaetano · 2023', 'https://example.org/colombo'],
}

const ESSAY_PENA = {
  kind: 'document',
  key: 'doc:pena_2016',
  name: 'A Glitch Pedagogy: Exquisite Error and the Accidental',
  detail: 'Stoerungen und Bildfehler als Erkenntnismaterial zwischen den Gruppentischen vergleichen.',
  facts: ['Peña & James · 2016', 'https://example.org/pena'],
}

const ESSAY_PEEZ = {
  kind: 'document',
  key: 'doc:peez_2024',
  name: 'Kunstdidaktik als offene Prozessreflexion',
  detail: 'Offene Findungsphasen verzichten auf vorab getaktete Schrittplaene.',
  facts: ['Peez & Schmidt-Wetzel · 2024', 'https://example.org/peez'],
}

const PLAN_REPLY = (
  'Die vier Gruppentische vor der Stellwand eignen sich als parallele Versuchslabore. '
  + 'Oben steht die vollstaendige Seminarskizze auf der Buehne, rechts im Agent-Regal liegen die beiden herangezogenen Aufsaetze.\n\n'
  + '[[PLAN: Fuenfphasen-Skizze fuer die vier Tische]]\n'
  + 'Zweck: Vorschlag zum Raumsetting\n'
  + '1. Einstieg: Wahrnehmungsbrueche sammeln\n'
  + '2. Erprobung: Je Tisch eine eigene Bildsonde entwerfen\n'
  + '3. Gegenueberstellung: Ausreisser an der Stellwand vergleichen\n'
  + '4. Verdichtung: Forschungsfrage fuer das Poster schaerfen\n'
  + '5. Abschluss: Offene Rueckfragen sichern\n'
  + '[[/PLAN]]'
)

function doneFrame(reply: string, worked_entities: any[] = []) {
  return {
    type: 'done',
    reply,
    thinking: null,
    context_used: false,
    run_id: null,
    generated_media: [],
    generated_graphs: [],
    generated_compositions: [],
    worked_entities,
    evidence_violations: [],
    broke_off: null,
  }
}

let w: VueWrapper<any> | null = null

async function openSurface() {
  localStorage.clear()
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async () =>
    new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })))
  w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
  await flushPromises()
  return w
}

function pointerDown(el: Element, clientX: number, clientY: number) {
  el.dispatchEvent(new MouseEvent('pointerdown', { bubbles: true, cancelable: true, button: 0, clientX, clientY }))
}
function pointerMove(clientX: number, clientY: number) {
  window.dispatchEvent(new MouseEvent('pointermove', { bubbles: true, button: 0, clientX, clientY }))
}
function pointerUp(clientX: number, clientY: number) {
  window.dispatchEvent(new MouseEvent('pointerup', { bubbles: true, button: 0, clientX, clientY }))
}

async function sendTurn(wrapper: VueWrapper<any>, text: string, frames: any[]) {
  chatFrames.length = 0
  chatFrames.push(...frames)
  const line = wrapper.find('textarea.write-line')
  await line.setValue(text)
  await line.trigger('keydown.enter')
  await flushPromises()
  await flushPromises()
}

describe('Together — viewport-bound stage, direct literature shelf filing, two-column exchange, and Teleport drag', () => {
  beforeEach(() => {
    sentBodies.length = 0
    chatFrames.length = 0
  })
  afterEach(() => {
    w?.unmount()
    w = null
    document.querySelectorAll('.teleport-drag-ghost').forEach(el => el.remove())
    vi.restoreAllMocks()
  })

  it('starts with frameless corner fixtures when empty, zero stage-splitter, 68ch reading sheet without role tags, and foldable shelves', async () => {
    const wrapper = await openSurface()
    expect(wrapper.find('section.cmp-column.user-shelf').exists()).toBe(true)
    expect(wrapper.find('section.cmp-column.center-column .empty-stage-corners .fixture-plus').exists()).toBe(true)
    expect(wrapper.find('section.cmp-column.center-column .empty-stage-corners .fixture-gear').exists()).toBe(true)
    expect(wrapper.find('section.cmp-column.center-column .together-table.stage-shell').exists()).toBe(false)
    expect(wrapper.find('.stage-splitter').exists()).toBe(false)
    expect(wrapper.find('.view-tools').exists()).toBe(false)
    expect(wrapper.find('.center-column .speech-zone.dialogue-region.solo-turn .resona-voice.flow').exists()).toBe(true)
    expect(wrapper.find('.turn-role-tag').exists()).toBe(false)
    expect(wrapper.find('section.cmp-column.agent-shelf').exists()).toBe(true)
    expect(wrapper.findAll('.hist-row')).toHaveLength(0)

    await wrapper.find('.user-shelf > .col-fold').trigger('click')
    expect(wrapper.find('.user-shelf').classes()).toContain('folded')
    expect(wrapper.find('.stage').classes()).toContain('left-folded')
    await wrapper.find('.user-shelf > .col-fold').trigger('click')
    expect(wrapper.find('.user-shelf').classes()).not.toContain('folded')

    await wrapper.find('.agent-shelf > .col-fold').trigger('click')
    expect(wrapper.find('.agent-shelf').classes()).toContain('folded')
    expect(wrapper.find('.stage').classes()).toContain('right-folded')
  })

  it('files referenced literature directly into Agent-Regal in Turn 1 while keeping all 5 plan steps on stage', async () => {
    const wrapper = await openSurface()

    await wrapper.find('.ip-mark').trigger('click')
    const textWay = wrapper.findAll('.ip-way').find(b => b.attributes('title') === i18n.global.t('intake.text'))!
    await textWay.trigger('click')
    await flushPromises()
    await wrapper.find('.center-column .memo-node textarea.memo-write').setValue('Atelier-Raum R 2.04: vier Gruppentische')

    await sendTurn(wrapper, 'Welche Zugänge passen zum Raum?', [
      doneFrame(PLAN_REPLY, [ESSAY_COLOMBO, ESSAY_PENA]),
    ])

    expect(wrapper.findAll('.stage-deck .entity-node')).toHaveLength(0)
    expect(wrapper.findAll('.stage-deck .plan-node .plan-card-title').map(n => n.text())).toEqual([
      'Fuenfphasen-Skizze fuer die vier Tische',
    ])
    expect(wrapper.findAll('.stage-deck .plan-node .plan-steps li')).toHaveLength(5)

    const agItems = wrapper.findAll('.agent-shelf .ag-item')
    expect(agItems).toHaveLength(2)
    expect(agItems.every(it => it.classes().includes('current-turn'))).toBe(true)
    expect(agItems.map(r => r.find('.ag-label').text())).toEqual([
      ESSAY_COLOMBO.name,
      ESSAY_PENA.name,
    ])

    // 1-click on Agent-Regal row opens full card focus in center without moving it off Agent-Regal
    pointerDown(agItems[0]!.element, 900, 200)
    pointerUp(900, 200)
    await flushPromises()
    expect(wrapper.find('.held-stage-backdrop .held-card.entity-node').exists()).toBe(true)
    expect(wrapper.find('.held-card.entity-node').text()).toContain('Forschungssonden')
    // Close focus via × on held-card -> item remains in Agent-Regal
    await wrapper.find('.held-card.entity-node .face:not(.back) .asm-del').trigger('click')
    await flushPromises()
    expect(wrapper.find('.held-card').exists()).toBe(false)
    expect(wrapper.findAll('.agent-shelf .ag-item')).toHaveLength(2)

    await agItems[0]!.find('.hist-keep').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.user-shelf .shelf-card')).toHaveLength(1)
    const keptCard = wrapper.find('.user-shelf .shelf-card')
    expect(keptCard.classes()).toContain('two')
    expect(keptCard.find('.ec-name').text()).toBe(ESSAY_COLOMBO.name)
    expect(wrapper.findAll('.agent-shelf .ag-item')).toHaveLength(1)

    await sendTurn(wrapper, 'Wie entsteht vor der Stellwand eine Forschungsfrage?', [
      doneFrame('Vor der Stellwand benennen die Gruppen die Kippmomente selbst.', [ESSAY_PEEZ]),
    ])

    expect(wrapper.findAll('.stage-deck .memo-node')).toHaveLength(1)
    expect(wrapper.findAll('.stage-deck .plan-node')).toHaveLength(0)
    const rows = wrapper.findAll('.agent-shelf .ag-item')
    expect(rows).toHaveLength(3)
    expect(rows.map(r => r.find('.ag-label').text())).toEqual([
      ESSAY_PEEZ.name,
      ESSAY_PENA.name,
      'Fuenfphasen-Skizze fuer die vier Tische',
    ])
    expect(rows.map(r => r.find('.hist-turn').text())).toEqual(['#2', '#1', '#1'])
  })

  it('registers items pulled from Agent-Regal onto stage on next turn, while ignoring direct moves to Eigenes Regal', async () => {
    const wrapper = await openSurface()

    await sendTurn(wrapper, 'Zug 1', [doneFrame('Zwei Bezuege.', [ESSAY_COLOMBO, ESSAY_PENA])])
    expect(wrapper.findAll('.agent-shelf .ag-item')).toHaveLength(2)

    const colomboRow = wrapper.findAll('.agent-shelf .ag-item').find(r => r.text().includes('Colombo'))!
    await colomboRow.find('.hist-keep').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.user-shelf .shelf-card')).toHaveLength(1)

    const penaRow = wrapper.find('.agent-shelf .ag-item')
    pointerDown(penaRow.element, 900, 200)
    pointerUp(900, 200)
    await flushPromises()
    expect(wrapper.find('.held-card.entity-node').exists()).toBe(true)
    await wrapper.find('.held-card.entity-node .face:not(.back) .bar-move').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.agent-shelf .ag-item')).toHaveLength(0)
    expect(wrapper.findAll('.stage-deck .entity-node .ec-name').map(n => n.text())).toEqual([ESSAY_PENA.name])

    await sendTurn(wrapper, 'Greif Peña nochmal auf', [doneFrame('Wir knuepfen an Glitch Pedagogy an.', [])])
    const turn2Body = sentBodies[sentBodies.length - 1]
    expect(turn2Body.context.recalled_items).toEqual([
      expect.objectContaining({ kind: 'document', title: ESSAY_PENA.name }),
    ])
    expect(wrapper.findAll('.stage-deck .entity-node .ec-name').map(n => n.text())).toEqual([ESSAY_PENA.name])
  })

  it('floats a Teleport drag ghost over columns, opens .keep-drop-slot immediately, and bounces back on outside release', async () => {
    const wrapper = await openSurface()
    await sendTurn(wrapper, 'Plan bitte', [doneFrame(PLAN_REPLY, [])])

    const userShelfEl = wrapper.find('.user-shelf').element as HTMLElement
    vi.spyOn(userShelfEl, 'getBoundingClientRect').mockReturnValue({
      left: 16, top: 58, right: 276, bottom: 860, width: 260, height: 802, x: 16, y: 58, toJSON: () => ({}),
    } as DOMRect)

    const planCard = wrapper.find('.stage-deck .plan-node')
    pointerDown(planCard.find('.asm-bar').element, 520, 180)
    pointerMove(480, 185)
    await flushPromises()

    expect(document.body.querySelector('.teleport-drag-ghost')).not.toBeNull()
    expect(wrapper.find('.user-shelf .keep-drop-slot').exists()).toBe(true)
    expect(wrapper.find('.user-shelf').classes()).not.toContain('drop-target')
    expect(planCard.classes()).toContain('origin-placeholder')

    pointerUp(500, 200)
    await flushPromises()
    expect(document.body.querySelector('.teleport-drag-ghost')).toBeNull()
    expect(wrapper.findAll('.stage-deck .plan-node')).toHaveLength(1)
    expect(wrapper.findAll('.user-shelf .shelf-card')).toHaveLength(0)

    pointerDown(planCard.find('.asm-bar').element, 520, 180)
    pointerMove(120, 140)
    await flushPromises()
    expect(wrapper.find('.user-shelf .keep-drop-slot').classes()).toContain('is-over')
    pointerUp(120, 140)
    await flushPromises()
    expect(wrapper.findAll('.stage-deck .plan-node')).toHaveLength(0)
    expect(wrapper.findAll('.user-shelf .shelf-card')).toHaveLength(1)
  })

  it('returns an agent card on close (x) back to its #turn slot in Agent-Regal instead of deleting it', async () => {
    const wrapper = await openSurface()
    await sendTurn(wrapper, 'Zug 1', [doneFrame(PLAN_REPLY, [ESSAY_COLOMBO])])

    const colomboRow = wrapper.find('.agent-shelf .ag-item')
    pointerDown(colomboRow.element, 900, 200)
    pointerUp(900, 200)
    await flushPromises()
    await wrapper.find('.held-card.entity-node .face:not(.back) .bar-move').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.stage-deck .board-node')).toHaveLength(2)

    for (const closeBtn of wrapper.findAll('.stage-deck .board-node .face:not(.back) .asm-del')) {
      await closeBtn.trigger('click')
    }
    await flushPromises()
    expect(wrapper.findAll('.stage-deck .board-node')).toHaveLength(0)
    expect(wrapper.findAll('.agent-shelf .ag-item')).toHaveLength(2)
    expect(wrapper.findAll('.agent-shelf .hist-turn').map(n => n.text())).toEqual(['#1', '#1'])

    await sendTurn(wrapper, 'Zug 2', [doneFrame('Zweiter Zug.', [])])
    const sentTurn2 = sentBodies[sentBodies.length - 1]
    expect(sentTurn2?.context?.recalled_items).toBeUndefined()
  })

  it('preserves user draft and stage cards when the stream connection breaks mid-flight', async () => {
    const wrapper = await openSurface()

    await sendTurn(wrapper, 'Zug 1', [doneFrame(PLAN_REPLY, [ESSAY_COLOMBO])])
    expect(wrapper.findAll('.stage-deck .plan-node')).toHaveLength(1)

    chatFrames.length = 0
    const draft = 'Wie uebersetzen wir das in eine zweistuendige Werkstattphase?'
    const line = wrapper.find('textarea.write-line')
    await line.setValue(draft)
    await line.trigger('keydown.enter')
    await flushPromises()
    await flushPromises()

    expect((wrapper.find('textarea.write-line').element as HTMLTextAreaElement).value).toBe(draft)
    expect(wrapper.find('.turn-error-note').exists()).toBe(true)
    expect(wrapper.findAll('.stage-deck .plan-node')).toHaveLength(1)
  })

  it('shows 6-phase plans in compact show size, opens full text in hand on click while keeping write line active, and puts back on Escape or outside click', async () => {
    const wrapper = await openSurface()
    const sixPhaseReply = [
      'Hier liegt die Ablaufstruktur neben dem Begleittext.',
      '',
      '[[PLAN: Ablaufstruktur: Explorative erste Haelfte zum Projektposter (14 x 90 Min.)]]',
      'Zweck: Lineare und an der Forschungsphase rueckgekoppelte Ablaufstruktur fuer ein Masterseminar Kunstpaedagogik.',
      '1. Sprachmodelle und Wahrnehmungskrise (Sitzungen 1–2) — Ausgangspunkt ist die Erfahrung statistischer Wahrscheinlichkeit gegen eigene Begriffsskizzen im Raum.',
      '2. Bildlogik und Rechenbahn (Sitzungen 3–4) — Darauf baut der Uebergang von sprachlichen Vektoren zu Bildkacheln und analogen Gegenproben auf.',
      '3. Biases und kulturelle Indifferenz (Sitzungen 5–6) — Die Gruppen untersuchen systematisch Auslassungen gegen eigene Archivbilder und Protokolle.',
      '4. Scharnier: Dekonstruktion und Themenfindung (Sitzung 7) — Als Uebergang in die zweite Semesterhaelfte ueberdehnen die Gruppen gezielt Modellgrenzen.',
      '5. Eigenstaendige Forschung, Gegenproben und Rueckkopplung (Sitzungen 8–11) — Umsetzung des gewaehlten Designs mit verbindlicher Zwischenkritik in Sitzung 10.',
      '6. Verdichtung, Projektposter und Kolloquium (Sitzungen 12–14) — Montage der Vergleichsreihen und Methodenbelege zur Posterstruktur.',
      '[[/PLAN]]',
      '',
      'Entscheidend ist nun, ob vor Sitzung eins eine kurze analoge Konfrontation geschaltet wird.',
    ].join('\n')

    await sendTurn(wrapper, 'Gib mir diese Idee als Flussdiagramm.', [doneFrame(sixPhaseReply, [])])

    expect(wrapper.find('.stage-splitter').exists()).toBe(false)
    const showNums = wrapper.findAll('.stage-deck .plan-node .plan-steps.show-only .step-num').map(n => n.text())
    expect(showNums).toEqual(['1.', '2.', '3.', '4.', '5.', '6.'])
    const showSteps = wrapper.findAll('.stage-deck .plan-node .plan-steps.show-only .step-head').map(n => n.text())
    expect(showSteps).toEqual([
      'Sprachmodelle und Wahrnehmungskrise (Sitzungen 1–2)',
      'Bildlogik und Rechenbahn (Sitzungen 3–4)',
      'Biases und kulturelle Indifferenz (Sitzungen 5–6)',
      'Scharnier: Dekonstruktion und Themenfindung (Sitzung 7)',
      'Eigenstaendige Forschung, Gegenproben und Rueckkopplung (Sitzungen 8–11)',
      'Verdichtung, Projektposter und Kolloquium (Sitzungen 12–14)',
    ])

    // Click plan card -> opens full-text held sheet while keeping foot write line active
    await wrapper.find('.stage-deck .plan-node').trigger('click')
    await flushPromises()
    expect(wrapper.find('.held-stage-backdrop .held-card.plan-node').exists()).toBe(true)
    expect(wrapper.find('.held-card .plan-object.held-full').text()).toContain('Ausgangspunkt ist die Erfahrung statistischer Wahrscheinlichkeit')
    expect(wrapper.findAll('.held-card .plan-copy-btn')).toHaveLength(2)
    expect(wrapper.find('.turn-writing textarea.write-line').isVisible()).toBe(true)

    // Direct typing uses focus({ preventScroll: true }) and keeps held card open
    const inputEl = wrapper.find('textarea.write-line').element as HTMLTextAreaElement
    const focusSpy = vi.spyOn(inputEl, 'focus')
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'W', bubbles: true, cancelable: true }))
    await flushPromises()
    expect(focusSpy).toHaveBeenCalledWith({ preventScroll: true })
    expect(wrapper.find('.held-card.plan-node').exists()).toBe(true)

    // Escape puts the held card back onto the stage
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    await flushPromises()
    expect(wrapper.find('.held-card').exists()).toBe(false)
    expect(wrapper.findAll('.stage-deck .plan-node')).toHaveLength(1)

    // Click again, then click backdrop outside held card -> puts back onto stage
    await wrapper.find('.stage-deck .plan-node').trigger('click')
    await flushPromises()
    expect(wrapper.find('.held-card.plan-node').exists()).toBe(true)
    expect(wrapper.findAll('.held-card .plan-phase-item .phase-head')).toHaveLength(6)
    await wrapper.find('.held-stage-backdrop').trigger('click')
    await flushPromises()
    expect(wrapper.find('.held-card').exists()).toBe(false)
    expect(wrapper.findAll('.stage-deck .plan-node')).toHaveLength(1)
  })

  it('renders unclipped library dossier (profile, sections, glossary, emphasis) in focus and focuses cards from Eigenes Regal non-destructively', async () => {
    localStorage.clear()
    setActivePinia(createPinia())
    const jalhedDossier = {
      doc_id: 'jalhed_2026',
      title: 'World 3 revisited: artistic research in the age of (de)generative AI',
      authors: 'Hedvig Jalhed, Mattias Rylander',
      year: '2026',
      quelle: 'Humanities and Social Sciences Communications, https://doi.org/10.1057/s41599-026-08964-5',
      url: '',
      profile: '- Distinguishes artistic *solutions* from artistic *problems* via Karl Popper.',
      sections: [
        {
          heading: 'Starting Points: Artistic Problems vs. Solutions (p. 2)',
          body: 'The authors stress the distinction between artistic *solutions* (artworks) and artistic *problems*, plus graded approaches (mastering, exploring, ignoring, exposing and problematising).',
        },
        {
          heading: 'The Four Sequential Criteria (pp. 5–6)',
          body: '1. **Objectivity**: Identifiable line of artistic thought.\n2. **Offspring**: Sustained sequence of problem shifts.',
        },
      ],
      glossary: [
        { term: 'World 3', definition: 'Autonomous domain of objective knowledge and *artistic problems*.' },
      ],
    }
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      if (String(url).includes('/api/resona/library/jalhed_2026')) {
        return new Response(JSON.stringify(jalhedDossier), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })
    }))
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()

    const truncatedLegacyCard = {
      kind: 'document',
      key: 'doc:jalhed_2026',
      name: jalhedDossier.title,
      detail: 'The authors stress the distinction between artistic *solutions* (artworks) and artistic *problems*, plus graded…',
      facts: ['Hedvig Jalhed, Mattias Rylander · 2026'],
    }
    await sendTurn(w, 'Bezug Jalhed', [doneFrame('Nach Jalhed und Rylander (2026) zaehlt das Problem.', [truncatedLegacyCard])])

    // Move to Eigenes Regal, then click in Eigenes Regal -> opens full focus without leaving Eigenes Regal
    await w.find('.agent-shelf .ag-item .hist-keep').trigger('click')
    await flushPromises()
    expect(w.findAll('.user-shelf .shelf-card')).toHaveLength(1)

    await w.find('.user-shelf .shelf-card').trigger('click')
    await flushPromises()
    await flushPromises()

    const held = w.find('.held-card.entity-node')
    expect(held.exists()).toBe(true)
    // Front shows complete profile, all sections (including end of previously clipped passage), glossary, and formatted <em>
    const frontText = held.find('.face:not(.back)').text()
    expect(frontText).toContain('exposing and problematising')
    expect(frontText).toContain('The Four Sequential Criteria')
    expect(frontText).toContain('World 3')
    expect(frontText).not.toContain('*solutions*')
    expect(held.findAll('.face:not(.back) em').some(n => n.text() === 'solutions')).toBe(true)
    // Back also upgrades the legacy truncated excerpt
    expect(held.find('.face.back').text()).toContain('exposing and problematising')

    // Closing focus via × keeps the card safely inside Eigenes Regal
    await held.find('.face:not(.back) .asm-del').trigger('click')
    await flushPromises()
    expect(w.find('.held-card').exists()).toBe(false)
    expect(w.findAll('.user-shelf .shelf-card')).toHaveLength(1)
  })

  it('persists Eigenes Regal, Agent-Regal, stage plans, and fold states immediately across a 0ms page reload', async () => {
    localStorage.clear()
    const activeJid = 'browser-reload-test_2026-12-07'
    const server = stageServer()
    const stubFetch = () => vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const u = String(url)
      const stage = server.answer(u, init)
      if (stage) return stage
      if (u.includes('/api/resona/journal/ensure')) {
        return new Response(JSON.stringify({ journal_id: activeJid, created: false, event_count: 2 }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      if (u.includes(`/api/resona/journal/${activeJid}`)) {
        return new Response(JSON.stringify({
          meta: { journal_id: activeJid, event_count: 2, read_only: false },
          events: [
            { seq: 1, type: 'dialog', payload: { role: 'user', content: 'Welche Zugänge passen?' } },
            { seq: 2, type: 'dialog', payload: { role: 'assistant', content: PLAN_REPLY } },
          ],
        }), { status: 200, headers: { 'Content-Type': 'application/json' } })
      }
      return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })
    }))

    setActivePinia(createPinia())
    stubFetch()
    localStorage.setItem('browser_id', 'browser-reload-test')
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()

    await sendTurn(w, 'Welche Zugänge passen?', [doneFrame(PLAN_REPLY, [ESSAY_COLOMBO, ESSAY_PENA])])
    // Move Colombo into Eigenes Regal and immediately reload (0ms, no timer wait)
    await w.findAll('.agent-shelf .ag-item')[0]!.find('.hist-keep').trigger('click')
    await flushPromises()
    await w.find('.agent-shelf > .col-fold').trigger('click')
    await flushPromises()

    // Unmount and remount without clearing localStorage (simulating browser Cmd+R)
    w.unmount()
    setActivePinia(createPinia())
    stubFetch()
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()
    await flushPromises()

    expect(w.findAll('.user-shelf .shelf-card .ec-name').map(n => n.text())).toEqual([ESSAY_COLOMBO.name])
    expect(w.findAll('.agent-shelf .ag-item .ag-label').map(n => n.text())).toEqual([ESSAY_PENA.name])
    expect(w.findAll('.stage-deck .plan-node .plan-card-title').map(n => n.text())).toEqual([
      'Fuenfphasen-Skizze fuer die vier Tische',
    ])
  })

  it('goes on with the same conversation and its stage across UTC midnight (2026-12-06 -> 2026-12-07)', async () => {
    localStorage.clear()
    vi.useFakeTimers()
    try {
      // Session begins at 2026-12-06T23:03:52Z (00:03:52 MEZ on 07.12.2026!)
      vi.setSystemTime(new Date('2026-12-06T23:03:52Z'))
      const browserId = '5d38c311-9ba1-4daa-b993-958384f6d28f'
      const nightJournalId = `${browserId}_2026-12-06`
      localStorage.setItem('browser_id', browserId)

      const server = stageServer()
      const stubNightJournal = () => vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
        const u = String(url)
        const stage = server.answer(u, init)
        if (stage) return stage
        if (u.includes('/api/resona/journal/ensure')) {
          return new Response(JSON.stringify({ journal_id: nightJournalId, created: false, event_count: 4 }), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          })
        }
        if (u.includes(`/api/resona/journal/${nightJournalId}`)) {
          return new Response(JSON.stringify({
            meta: { journal_id: nightJournalId, event_count: 4, read_only: false },
            events: [
              { seq: 1, type: 'dialog', payload: { role: 'user', content: 'Künstlerische Forschung' } },
              { seq: 2, type: 'dialog', payload: { role: 'assistant', content: 'Bezug auf Jalhed und Rylander.' } },
            ],
          }), { status: 200, headers: { 'Content-Type': 'application/json' } })
        }
        return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })
      }))

      setActivePinia(createPinia())
      stubNightJournal()
      w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
      await flushPromises()

      await sendTurn(w, 'Künstlerische Forschung', [doneFrame(PLAN_REPLY, [ESSAY_COLOMBO, ESSAY_PENA])])
      await w.findAll('.agent-shelf .ag-item')[0]!.find('.hist-keep').trigger('click')
      await flushPromises()
      w.unmount()

      // Advance clock to next afternoon: 2026-12-07T14:26:21Z (15:26:21 MEZ)
      vi.setSystemTime(new Date('2026-12-07T14:26:21Z'))
      setActivePinia(createPinia())
      stubNightJournal()
      w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
      await flushPromises()
      await flushPromises()

      expect(w.findAll('.user-shelf .shelf-card .ec-name').map(n => n.text())).toEqual([ESSAY_COLOMBO.name])
      expect(w.findAll('.agent-shelf .ag-item .ag-label').map(n => n.text())).toEqual([ESSAY_PENA.name])
      expect(w.findAll('.stage-deck .plan-node')).toHaveLength(1)

    } finally {
      vi.useRealTimers()
    }
  })

  it('finds the stage of the conversation on another device of the same place', async () => {
    localStorage.clear()
    const jid = 'place-7-conversation-g1'
    const server = stageServer()
    const stubFetch = () => vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const u = String(url)
      const stage = server.answer(u, init)
      if (stage) return stage
      if (u.includes('/api/resona/journal/ensure')) {
        return new Response(JSON.stringify({ journal_id: jid, created: false, event_count: 0 }), {
          status: 200, headers: { 'Content-Type': 'application/json' },
        })
      }
      return new Response(JSON.stringify({ meta: { journal_id: jid, event_count: 0 }, events: [] }), {
        status: 200, headers: { 'Content-Type': 'application/json' },
      })
    }))

    setActivePinia(createPinia())
    stubFetch()
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()
    await sendTurn(w, 'Welche Zugänge passen?', [doneFrame(PLAN_REPLY, [ESSAY_COLOMBO, ESSAY_PENA])])
    await w.findAll('.agent-shelf .ag-item')[0]!.find('.hist-keep').trigger('click')
    await flushPromises()
    w.unmount()
    await flushPromises()
    expect(localStorage.getItem('resona_board')).toBeNull()

    // The other device: nothing of the first one in its storage.
    localStorage.clear()
    setActivePinia(createPinia())
    stubFetch()
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()
    await flushPromises()

    expect(w.findAll('.user-shelf .shelf-card .ec-name').map(n => n.text())).toEqual([ESSAY_COLOMBO.name])
    expect(w.findAll('.agent-shelf .ag-item .ag-label').map(n => n.text())).toEqual([ESSAY_PENA.name])
    expect(w.findAll('.stage-deck .plan-node')).toHaveLength(1)
  })

  it('takes the stage this browser kept before 2026-12-08 for its conversation, once, and sends it to the server', async () => {
    localStorage.clear()
    const jid = 'kept-ipad-seat_2026-12-08'
    const server = stageServer()
    const ensureBodies: Array<{ hint?: string }> = []
    localStorage.setItem('resona_active_journal', jid)
    localStorage.setItem('resona_board', JSON.stringify({
      version: 4,
      deviceId: jid,
      browserId: 'kept-ipad-seat',
      journalId: jid,
      savedAt: Date.now(),
      board: {
        placements: { 'ent-1': { zone: 'user', origin: 'agent', turn: 1 } },
        keptOrder: ['ent-1'],
        turnCounter: 1,
        entities: [{ id: 'ent-1', key: 'doc:kept', kind: 'document', name: 'Heute gesammelt', detail: 'Heute', facts: [] }],
        plans: [], memos: [], media: [], compositions: [], graphs: [], intents: [],
      },
    }))
    const stubFetch = () => vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const u = String(url)
      const stage = server.answer(u, init)
      if (stage) return stage
      if (u.includes('/api/resona/journal/ensure')) {
        ensureBodies.push(JSON.parse(String(init?.body)))
        return new Response(JSON.stringify({ journal_id: jid, created: false, event_count: 0 }), {
          status: 200, headers: { 'Content-Type': 'application/json' },
        })
      }
      return new Response(JSON.stringify({ meta: { journal_id: jid, event_count: 0 }, events: [] }), {
        status: 200, headers: { 'Content-Type': 'application/json' },
      })
    }))

    setActivePinia(createPinia())
    stubFetch()
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()
    await flushPromises()

    expect(ensureBodies[0]!.hint).toBe(jid)
    expect(localStorage.getItem('resona_active_journal')).toBeNull()
    expect(w.findAll('.user-shelf .shelf-card .ec-name').map(n => n.text())).toEqual(['Heute gesammelt'])

    w.unmount()
    await flushPromises()
    expect((server.kept.get(jid)?.board as { entities?: Array<{ name?: string }> } | undefined)?.entities?.[0]?.name).toBe('Heute gesammelt')
    expect(localStorage.getItem('resona_board')).toBeNull()

    setActivePinia(createPinia())
    stubFetch()
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()
    await flushPromises()
    expect(w.findAll('.user-shelf .shelf-card .ec-name').map(n => n.text())).toEqual(['Heute gesammelt'])
    expect(ensureBodies[1]!.hint).toBeUndefined()
  })

  it('lays no stage this browser kept for another conversation than the one the server opens', async () => {
    localStorage.clear()
    const expiredJid = 'shared-ipad-seat_2026-12-06'
    const freshJid = 'shared-ipad-seat_2026-12-08-g2'
    const server = stageServer()
    const asked: string[] = []
    localStorage.setItem('resona_active_journal', expiredJid)
    localStorage.setItem('resona_board', JSON.stringify({
      version: 4,
      deviceId: expiredJid,
      browserId: 'shared-ipad-seat',
      journalId: expiredJid,
      savedAt: Date.now(),
      board: {
        placements: { 'ent-1': { zone: 'user', origin: 'agent', turn: 1 } },
        keptOrder: ['ent-1'],
        turnCounter: 1,
        entities: [{ id: 'ent-1', key: 'doc:kept', kind: 'document', name: 'Heute gesammelt', detail: 'Heute', facts: [] }],
        plans: [], memos: [], media: [], compositions: [], graphs: [], intents: [],
      },
    }))

    setActivePinia(createPinia())
    vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const u = String(url)
      asked.push(u)
      const stage = server.answer(u, init)
      if (stage) return stage
      if (u.includes('/api/resona/journal/ensure')) {
        return new Response(JSON.stringify({ journal_id: freshJid, created: true, event_count: 1 }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      return new Response(JSON.stringify({ meta: { journal_id: freshJid, event_count: 1 }, events: [] }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    }))

    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()
    await flushPromises()

    expect(w.findAll('.user-shelf .shelf-card')).toHaveLength(0)
    expect(w.findAll('.agent-shelf .ag-item')).toHaveLength(0)
    expect(localStorage.getItem('resona_active_journal')).toBeNull()
    expect(asked.some(u => u.includes(expiredJid))).toBe(false)
  })

  it('offers courtesy translation into platform language on foreign library cards, reuses library translation with 0 repeat calls, and hides the button on cards already in platform language', async () => {
    localStorage.clear()
    i18n.global.locale.value = 'de'
    let translatePostCount = 0

    const enDossier = {
      doc_id: 'jalhed_2026',
      title: 'World 3 revisited: artistic research in the age of (de)generative AI',
      authors: 'Hedvig Jalhed, Mattias Rylander',
      year: '2026',
      quelle: 'Humanities and Social Sciences Communications, https://doi.org/10.1057/s41599-026-08964-5',
      url: 'https://doi.org/10.1057/s41599-026-08964-5',
      summary_lang: 'en',
      available_translations: [] as string[],
      profile: '- Open-access article distinguishing artistic *solutions* from artistic *problems*.',
      sections: [
        {
          heading: '1. Artistic Problems vs. Solutions (p. 2)',
          body: 'The authors argue that artistic research exposes conceptual assumptions.',
        },
      ],
      glossary: [
        { term: 'World 3', definition: 'Domain of shared *conceptual* problems.' },
      ],
    }

    const deDossier = {
      doc_id: 'peez_2024',
      title: 'Kunstdidaktik als offene Prozessreflexion',
      authors: 'Georg Peez, Maria Schmidt-Wetzel',
      year: '2024',
      quelle: 'Zeitschrift für Kunstpädagogik',
      url: '',
      summary_lang: 'de',
      available_translations: [] as string[],
      profile: '- Deutschsprachiger Beitrag zur offenen Werkstattsituation.',
      sections: [
        { heading: '1. Offene Findung', body: 'Offene Findungsphasen verzichten auf starre Minutenrezepte.' },
      ],
      glossary: [],
    }

    const deTranslation = {
      lang: 'de',
      title: 'Welt 3 neu besucht: Künstlerische Forschung im Zeitalter (de)generativer KI',
      profile: '- Open-Access-Aufsatz zur Unterscheidung künstlerischer *Lösungen* und *Probleme*.',
      sections: [
        {
          heading: '1. Künstlerische Probleme gegenüber Lösungen (S. 2)',
          body: 'Die Autorinnen und Autoren zeigen, wie künstlerische Forschung begriffliche Vorannahmen freilegt.',
        },
      ],
      glossary: [
        { term: 'Welt 3', definition: 'Bereich geteilter *begrifflicher* Problemstellungen.' },
      ],
    }

    vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const u = String(url)
      if (u.includes('/api/resona/library/jalhed_2026/translate') && init?.method === 'POST') {
        translatePostCount++
        const sse = `event: complete\ndata: ${JSON.stringify({
          http_status: 200,
          body: { status: 'success', doc_id: 'jalhed_2026', target_language: 'de', from_library: false, translation: deTranslation },
        })}\n\n`
        return new Response(sse, { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
      }
      if (u.includes('/api/resona/library/jalhed_2026')) {
        return new Response(JSON.stringify(enDossier), { status: 200, headers: { 'Content-Type': 'application/json' } })
      }
      if (u.includes('/api/resona/library/peez_2024')) {
        return new Response(JSON.stringify(deDossier), { status: 200, headers: { 'Content-Type': 'application/json' } })
      }
      return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })
    }))

    setActivePinia(createPinia())
    w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
    await flushPromises()

    const jalhedCard = {
      kind: 'document',
      key: 'doc:jalhed_2026',
      name: enDossier.title,
      detail: 'The authors argue that artistic research exposes conceptual assumptions.',
      facts: ['Hedvig Jalhed, Mattias Rylander · 2026'],
    }
    await sendTurn(w, 'Literatur und Plan', [doneFrame(PLAN_REPLY, [jalhedCard, ESSAY_PEEZ])])

    // 1. German plan card on stage does NOT display a redundant courtesy-translation button when UI is 'de'
    await w.find('.stage-deck .plan-node').trigger('click')
    await flushPromises()
    expect(w.find('.held-card.plan-node .plan-copy-btn.courtesy').exists()).toBe(false)
    await w.find('.held-card.plan-node .asm-del').trigger('click')
    await flushPromises()

    // 2. German library work (summary_lang: 'de') does NOT display a courtesy-translation button when UI is 'de'
    const shelfItems = w.findAll('.agent-shelf .ag-item')
    await shelfItems[1]!.trigger('keydown.enter')
    await flushPromises()
    await flushPromises()
    expect(w.find('.held-card.entity-node').exists()).toBe(true)
    expect(w.find('.held-card.entity-node .ec-courtesy-btn').exists()).toBe(false)

    // 3. English library work (summary_lang: 'en') offers Gefälligkeitsübersetzung (Deutsch)
    await shelfItems[0]!.trigger('keydown.enter')
    await flushPromises()
    await flushPromises()
    const held = w.find('.held-card.entity-node')
    const btn = held.find('.face:not(.back) .ec-courtesy-btn')
    expect(btn.exists()).toBe(true)
    expect(btn.text()).toContain('Gefälligkeitsübersetzung (Deutsch)')

    await btn.trigger('click')
    await flushPromises()
    await flushPromises()

    expect(translatePostCount).toBe(1)
    const trFront = held.find('.face:not(.back)').text()
    // Original bibliographic title stays intact while translated title + translated profile/sections/glossary render
    expect(trFront).toContain('World 3 revisited')
    expect(trFront).toContain('Welt 3 neu besucht')
    expect(trFront).toContain('begriffliche Vorannahmen freilegt')
    expect(trFront).toContain('Gefälligkeitsübersetzung · Deutsch')
    expect(held.find('.face:not(.back) .ec-courtesy-btn').text()).toContain('Original anzeigen')
    // Back face passage also translates automatically from the matched dossier section without an extra LLM call
    expect(held.find('.face.back').text()).toContain('begriffliche Vorannahmen freilegt')
    expect(held.find('.face.back').text()).toContain('doi.org/10.1057')

    // Toggle back to Original and re-enable Courtesy Translation -> 0 additional POST calls!
    await held.find('.face:not(.back) .ec-courtesy-btn').trigger('click')
    await flushPromises()
    expect(held.find('.face:not(.back)').text()).toContain('The authors argue that artistic research exposes conceptual assumptions.')
    expect(held.find('.face:not(.back) .ec-courtesy-btn').text()).toContain('Gefälligkeitsübersetzung (Deutsch)')

    await held.find('.face:not(.back) .ec-courtesy-btn').trigger('click')
    await flushPromises()
    expect(translatePostCount).toBe(1)
    expect(held.find('.face:not(.back)').text()).toContain('begriffliche Vorannahmen freilegt')
  })
})

