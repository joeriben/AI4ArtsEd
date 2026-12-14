/**
 * Together — teaching-research (inquiry) profile, discrete SurfaceGear mode switch,
 * [[INQUIRY: ...]] Forschungsentwurf cards across all three zones, and localized
 * `discarded` note-card labels (UCD-688, 2026-12-07).
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import { useLabAuthStore } from '@/stores/labAuth'
import type { TogetherProfile } from '@/services/labApi'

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

vi.mock('@/lib/sseStream', () => ({
  sseEvents: async function* (_url: string, body: any) {
    sentBodies.push(body)
    for (const ev of chatFrames) yield ev
  },
}))

vi.mock('@/composables/useCanvasRunStream', () => ({
  startCanvasRun: () => ({ done: new Promise(() => {}), runId: null, lastEventIndex: -1, cancel() {} }),
  fetchCanvasPartial: async () => null,
}))

import Resona from '../resona.vue'
import { stageServer } from './fixtures/stageServer'

const INQUIRY_REPLY = (
  'Die Beobachtung an den drei Kurs-Favoriten trägt die zentrale Forschungsfrage sauber. '
  + 'Der Forschungsentwurf liegt als eigene Karte auf der Bühne.\n\n'
  + '[[INQUIRY: Kompositionsmuster im Modellvergleich]]\n'
  + 'Ausgangsbeobachtung: Drei geteilte Kurs-Favoriten erzeugen trotz widersprüchlicher Prompts zentrale Symmetrieachsen.\n'
  + 'Zentrale Forschungsfrage: Welche Bild-Text-Kopplungen stabilisieren symmetrische Kompositionen gegen abweichende Vorgaben?\n'
  + 'Untersuchungsanlage: Kontrollierte Variation einzelner Begriffselemente bei konstantem Seed und Gegenprobe mit eigener Zeichnung.\n'
  + 'Zielformat: Kommentierte Bildtafel mit Methodenreflexion.\n'
  + '[[/INQUIRY]]'
)

const DISCARDED_ENTITY = {
  kind: 'note',
  key: 'note:discarded:abc123456789',
  name: 'discarded',
  note_kind: 'discarded',
  detail: 'Verworfen: Reiner Stilvergleich — Grund: Blendet die semantische Bild-Text-Kopplung aus.',
  facts: [],
}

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
let stage = stageServer()

async function openSurface(courseProfile?: TogetherProfile, keepStorage = false) {
  if (!keepStorage) localStorage.clear()
  const pinia = createPinia()
  setActivePinia(pinia)
  const labAuth = useLabAuthStore(pinia)
  if (courseProfile) {
    labAuth.activeCourseId = 42
    labAuth.course = { id: 42, name: 'Forschungsseminar', together_profile: courseProfile }
  } else {
    labAuth.activeCourseId = null
    labAuth.course = null
  }
  if (!keepStorage) stage = stageServer()
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    const kept = stage.answer(String(url), init)
    if (kept) return kept
    if (String(url).includes('/api/resona/journal/ensure')) {
      return new Response(JSON.stringify({ journal_id: 'jid-ucd688-1', event_count: 0 }), {
        status: 200, headers: { 'Content-Type': 'application/json' },
      })
    }
    if (String(url).includes('/api/resona/journal/jid-ucd688-1')) {
      return new Response(JSON.stringify({ meta: { journal_id: 'jid-ucd688-1', event_count: 0 }, events: [] }), {
        status: 200, headers: { 'Content-Type': 'application/json' },
      })
    }
    return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })
  }))
  i18n.global.locale.value = 'de'
  w = mount(Resona, { global: { plugins: [pinia, i18n] }, attachTo: document.body })
  await flushPromises()
  return w
}

async function openGear(wrapper: VueWrapper<any>) {
  const gearBtn = wrapper.find('.fixture-gear button')
  expect(gearBtn.exists()).toBe(true)
  await gearBtn.trigger('click')
  await flushPromises()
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

describe('Together — UCD-688 inquiry mode switch, Forschungsentwurf cards, and localized discarded notes', () => {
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

  it('hides the mode toggle in workshop courses and sends no resona_situation', async () => {
    const wrapper = await openSurface('workshop')
    await openGear(wrapper)
    expect(wrapper.find('[data-test="together-mode-workshop"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="together-mode-inquiry"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="together-mode-fixed"]').exists()).toBe(false)

    await sendTurn(wrapper, 'Wie testen wir das Material?', [doneFrame('Kurzer Impuls.')])
    expect(sentBodies).toHaveLength(1)
    expect(sentBodies[0].context.course_id).toBe(42)
    expect(sentBodies[0].context.resona_situation).toBeUndefined()
  })

  it('shows a quiet fixed notice (no toggle) in fixed inquiry courses and sends resona_situation=inquiry', async () => {
    const wrapper = await openSurface('inquiry')
    await openGear(wrapper)
    expect(wrapper.find('[data-test="together-mode-fixed"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="together-mode-fixed"]').text()).toContain('Lehr-Forschung')
    expect(wrapper.find('[data-test="together-mode-workshop"]').exists()).toBe(false)

    await sendTurn(wrapper, 'Wir untersuchen drei Favoriten.', [doneFrame('Methodische Prüfung.')])
    expect(sentBodies).toHaveLength(1)
    expect(sentBodies[0].context.resona_situation).toBe('inquiry')
  })

  it('renders the discrete SurfaceGear mode switch ONLY for inquiry_switchable, switches modes, and persists across reload', async () => {
    const wrapper = await openSurface('inquiry_switchable')
    await openGear(wrapper)

    const wsBtn = wrapper.find('[data-test="together-mode-workshop"]')
    const inqBtn = wrapper.find('[data-test="together-mode-inquiry"]')
    expect(wsBtn.exists()).toBe(true)
    expect(inqBtn.exists()).toBe(true)
    expect(inqBtn.attributes('aria-pressed')).toBe('true')

    // Default sends inquiry
    await sendTurn(wrapper, 'Erste Forschungsfrage', [doneFrame('Antwort im Forschungsmodus.')])
    expect(sentBodies[0].context.resona_situation).toBe('inquiry')

    // Switch to workshop inside SurfaceGear
    await openGear(wrapper)
    await wrapper.find('[data-test="together-mode-workshop"]').trigger('click')
    await flushPromises()
    await sendTurn(wrapper, 'Kurzer Werkstatt-Impuls bitte', [doneFrame('Knapper Impuls.')])
    expect(sentBodies[1].context.resona_situation).toBe('workshop')

    // Reload keeps the persisted workshop selection for course 42
    wrapper.unmount()
    w = null
    const reloaded = await openSurface('inquiry_switchable', true)
    await openGear(reloaded)
    expect(reloaded.find('[data-test="together-mode-workshop"]').attributes('aria-pressed')).toBe('true')
    await sendTurn(reloaded, 'Nach Reload', [doneFrame('Weiter im Werkstattmodus.')])
    expect(sentBodies[2].context.resona_situation).toBe('workshop')
  })

  it('extracts [[INQUIRY:...]] onto .stage-deck, strips markers from reading sheet, opens unclipped focus, returns via x to Agent-Regal, and persists across reload', async () => {
    const wrapper = await openSurface('inquiry')

    await sendTurn(wrapper, 'Bitte bündle unseren Forschungsentwurf.', [
      { type: 'token', text: 'Die Beobachtung trägt. [[INQUIRY: Unfertig' },
      doneFrame(INQUIRY_REPLY, [DISCARDED_ENTITY]),
    ])

    // Reading sheet shows plain prose only — zero [[INQUIRY:...]] syntax leaked
    const voiceText = wrapper.find('.resona-voice').text()
    expect(voiceText).toContain('Die Beobachtung an den drei Kurs-Favoriten')
    expect(voiceText).not.toContain('[[INQUIRY')
    expect(voiceText).not.toContain('[[/INQUIRY]]')

    // Stage shows compact Forschungsentwurf card with all 4 labeled fields
    const stageCard = wrapper.find('.stage-deck .inquiry-node')
    expect(stageCard.exists()).toBe(true)
    expect(stageCard.text()).toContain('Forschungsentwurf')
    expect(stageCard.text()).toContain('Kompositionsmuster im Modellvergleich')
    expect(stageCard.text()).toContain('Ausgangsbeobachtung')
    expect(stageCard.text()).toContain('Zentrale Forschungsfrage')
    expect(stageCard.text()).toContain('Untersuchungsanlage')
    expect(stageCard.text()).toContain('Zielformat')

    // Discarded note card lands directly in Agent-Regal with localized "Verworfene Option" (never raw "discarded")
    const discardedAgentRow = wrapper.findAll('.agent-shelf .hist-row').find(r => r.text().includes('Reiner Stilvergleich'))
    expect(discardedAgentRow).toBeDefined()
    expect(discardedAgentRow!.text()).toContain('Verworfene Option')
    expect(discardedAgentRow!.text()).not.toMatch(/\bdiscarded\b/i)

    // Opening the discarded note in focus renders localized "Verworfene Option" in ResonaEntityCard
    await discardedAgentRow!.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const heldDiscarded = wrapper.find('.held-card.entity-node')
    expect(heldDiscarded.exists()).toBe(true)
    expect(heldDiscarded.text()).toContain('Verworfene Option')
    expect(heldDiscarded.text()).not.toMatch(/\bdiscarded\b/i)
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()

    // Clicking Forschungsentwurf opens unclipped .held-card.inquiry-node focus with Copy & Entwurf -> Notiz
    await stageCard.trigger('click')
    await flushPromises()
    const held = wrapper.find('.held-card.inquiry-node')
    expect(held.exists()).toBe(true)
    expect(held.text()).toContain('Entwurf kopieren')
    expect(held.text()).toContain('Entwurf → Notiz')
    expect(held.text()).toContain('Kommentierte Bildtafel mit Methodenreflexion.')

    // Clicking Entwurf -> Notiz lifts the research design into a memo card in Eigenes Regal
    const noteBtn = held.findAll('button.plan-copy-btn').find(b => b.text().includes('Entwurf → Notiz'))
    expect(noteBtn).toBeDefined()
    await noteBtn!.trigger('click')
    await flushPromises()
    expect(wrapper.find('.user-shelf .memo-shelf-card').exists()).toBe(true)

    // Escape closes focus non-destructively
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(wrapper.find('.held-card').exists()).toBe(false)
    expect(wrapper.find('.stage-deck .inquiry-node').exists()).toBe(true)

    // Closing (x) on stage returns the Forschungsentwurf to Agent-Regal instead of deleting it
    const closeBtn = wrapper.find('.stage-deck .inquiry-node .face:not(.back) .asm-del')
    expect(closeBtn.exists()).toBe(true)
    await closeBtn.trigger('click')
    await flushPromises()
    expect(wrapper.find('.stage-deck .inquiry-node').exists()).toBe(false)
    const agentRows = wrapper.findAll('.agent-shelf .hist-row')
    expect(agentRows.some(r => r.text().includes('Kompositionsmuster im Modellvergleich'))).toBe(true)
    expect(agentRows.some(r => r.text().includes('Forschungsentwurf'))).toBe(true)

    // Move Forschungsentwurf from Agent-Regal into Eigenes Regal via ← and reload board
    const keepFromAgent = agentRows.find(r => r.text().includes('Kompositionsmuster'))!.find('button.hist-keep')
    await keepFromAgent.trigger('click')
    await flushPromises()
    expect(wrapper.find('.user-shelf .inquiry-shelf-card').exists()).toBe(true)

    // Unmount and remount with same localStorage -> Forschungsentwurf persists in Eigenes Regal
    wrapper.unmount()
    w = null
    const reloaded = await openSurface('inquiry', true)
    expect(reloaded.find('.user-shelf .inquiry-shelf-card').exists()).toBe(true)
    expect(reloaded.find('.user-shelf .inquiry-shelf-card').text()).toContain('Kompositionsmuster im Modellvergleich')
  })

  it('follows another course in the header to the conversation open there, with its stage', async () => {
    localStorage.clear()
    const pinia = createPinia()
    setActivePinia(pinia)
    const labAuth = useLabAuthStore(pinia)
    labAuth.activeCourseId = 42
    labAuth.course = { id: 42, name: 'Forschungsseminar', together_profile: 'workshop' }
    const shelf = (name: string) => ({
      placements: { 'ent-1': { zone: 'user', origin: 'agent', turn: 1 } },
      keptOrder: ['ent-1'],
      turnCounter: 1,
      entities: [{ id: 'ent-1', key: `doc:${name}`, kind: 'document', name, detail: name, facts: [] }],
      plans: [], memos: [], inquiries: [], media: [], compositions: [], graphs: [], intents: [],
    })
    stage = stageServer()
    stage.kept.set('jid-course-42', { board: shelf('Im ersten Kurs'), revision: 2 })
    stage.kept.set('jid-course-43', { board: shelf('Im zweiten Kurs'), revision: 5 })
    const ensured: string[] = []
    const json = (data: unknown) =>
      new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } })
    vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const kept = stage.answer(String(url), init)
      if (kept) return kept
      if (String(url).includes('/api/resona/journal/ensure')) {
        const jid = `jid-course-${labAuth.activeCourseId}`
        ensured.push(jid)
        return json({ journal_id: jid, event_count: 0 })
      }
      return json({ meta: { event_count: 0 }, events: [] })
    }))
    i18n.global.locale.value = 'de'
    w = mount(Resona, { global: { plugins: [pinia, i18n] }, attachTo: document.body })
    await flushPromises()
    const names = () => w!.findAll('.user-shelf .shelf-card .ec-name').map(n => n.text())
    expect(names()).toEqual(['Im ersten Kurs'])

    labAuth.activeCourseId = 43
    labAuth.course = { id: 43, name: 'Werkstatt', together_profile: 'workshop' }
    await flushPromises()
    await flushPromises()

    expect(ensured).toEqual(['jid-course-42', 'jid-course-43'])
    expect(names()).toEqual(['Im zweiten Kurs'])
    expect(stage.puts).toHaveLength(0)
  })

  it('keeps the conversation and what was done on it when the page learns its session after opening', async () => {
    localStorage.clear()
    const pinia = createPinia()
    setActivePinia(pinia)
    const labAuth = useLabAuthStore(pinia)
    labAuth.user = null
    labAuth.activeCourseId = null
    labAuth.course = null
    stage = stageServer()
    stage.kept.set('jid-place-1', {
      board: {
        placements: { 'ent-1': { zone: 'user', origin: 'agent', turn: 1 } },
        keptOrder: ['ent-1'],
        turnCounter: 1,
        entities: [{ id: 'ent-1', key: 'doc:kept', kind: 'document', name: 'Gesammelt', detail: 'Gesammelt', facts: [] }],
        plans: [], memos: [], inquiries: [], media: [], compositions: [], graphs: [], intents: [],
      },
      revision: 3,
    })
    const ensured: string[] = []
    const json = (data: unknown) =>
      new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } })
    vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const kept = stage.answer(String(url), init)
      if (kept) return kept
      if (String(url).includes('/api/resona/journal/ensure')) {
        ensured.push('jid-place-1')
        return json({ journal_id: 'jid-place-1', event_count: 2 })
      }
      if (String(url).includes('/api/resona/journal/jid-place-1')) {
        return json({
          meta: { journal_id: 'jid-place-1', event_count: 2 },
          events: [
            { type: 'dialog', payload: { role: 'user', content: 'Wie fangen wir an?' } },
            { type: 'dialog', payload: { role: 'assistant', content: 'Mit dem, was im Raum liegt.' } },
          ],
        })
      }
      return json({})
    }))
    i18n.global.locale.value = 'de'
    w = mount(Resona, { global: { plugins: [pinia, i18n] }, attachTo: document.body })
    await flushPromises()
    const names = () => w!.findAll('.user-shelf .shelf-card .ec-name').map(n => n.text())
    expect(names()).toEqual(['Gesammelt'])
    await w.find('.user-shelf > .col-fold').trigger('click')
    await flushPromises()
    expect(w.find('.user-shelf').classes()).toContain('folded')

    labAuth.user = {
      id: 7, role: 'participant', display_name: 'Platz 1', identifier: 'p1', locale: 'de', is_active: true,
    }
    labAuth.activeCourseId = 42
    await flushPromises()
    await flushPromises()

    expect(ensured).toEqual(['jid-place-1', 'jid-place-1'])
    expect(names()).toEqual(['Gesammelt'])
    expect(w.find('.user-shelf').classes()).toContain('folded')
    expect(w.text()).toContain('Mit dem, was im Raum liegt.')
  })

  it('localizes discarded note cards into English when locale switches to en', async () => {
    const wrapper = await openSurface('inquiry')
    i18n.global.locale.value = 'en'
    await sendTurn(wrapper, 'We drop the raw style swap.', [
      doneFrame('Noted as discarded.', [DISCARDED_ENTITY]),
    ])
    const row = wrapper.findAll('.agent-shelf .hist-row').find(r => r.text().includes('Reiner Stilvergleich'))
    expect(row).toBeDefined()
    expect(row!.text()).toContain('Discarded option')
    expect(row!.text()).not.toContain('Verworfene Option')

    await row!.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const held = wrapper.find('.held-card.entity-node')
    expect(held.exists()).toBe(true)
    expect(held.text()).toContain('Discarded option')

    // Place onto center stage -> compact ResonaEntityCard also shows localized label
    await held.find('button.bar-move').trigger('click')
    await flushPromises()
    const stageCard = wrapper.find('.stage-deck .entity-node')
    expect(stageCard.exists()).toBe(true)
    expect(stageCard.text()).toContain('Discarded option')
  })
})
