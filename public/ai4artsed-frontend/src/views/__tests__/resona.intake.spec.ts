/**
 * Every way the plus on Together offers is a way the page takes.
 *
 * On 2026-09-27 (9ba704af) the PDF intake left this surface, and with it the
 * handler of the plus: `@pick` was set to open the file dialog whatever was
 * picked. The plus still drew its default arc — upload, camera, text — so
 * "Text" and "Camera" opened the image dialog. The dead code count of
 * 2026-10-10 then found `addNote` and `openCamera` unreferenced and removed
 * them, and the camera modal followed (39d42f17).
 *
 * The plus now offers the two ways this page has, and each of them does what
 * it names. Asserted through the plus itself: opened, and a way chosen on its
 * arc.
 *
 * Nothing here reaches the server: the chat stream is a stand-in that records
 * what is sent and speaks a closing frame.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

// What jsdom lacks and the board asks for while it mounts.
class NoWatcher { observe() {} unobserve() {} disconnect() {} }
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.requestAnimationFrame ??= (cb: (t: number) => void) => setTimeout(() => cb(0), 0) as unknown as number
browser.cancelAnimationFrame ??= (id: number) => clearTimeout(id as never)
browser.matchMedia ??= () => ({ matches: false, media: '', addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} })
browser.scrollTo ??= () => {}

const sent: any[] = []

vi.mock('@/lib/sseStream', () => ({
  sseEvents: async function* (_url: string, body: any) {
    sent.push(body)
    yield {
      type: 'done', reply: 'Gelesen.', thinking: null, context_used: false, run_id: null,
      generated_media: [], generated_graphs: [], generated_compositions: [],
      evidence_violations: [], broke_off: null,
    }
  },
}))

vi.mock('@/composables/useCanvasRunStream', () => ({
  startCanvasRun: () => ({ done: new Promise(() => {}), runId: null, lastEventIndex: -1, cancel() {} }),
  fetchCanvasPartial: async () => null,
}))

import Resona from '../resona.vue'
import IntakePlus from '@/components/IntakePlus.vue'

let w: VueWrapper<any> | null = null

async function open() {
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async () =>
    new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })))
  w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
  await flushPromises()
  return w
}

/** Open the plus and choose the way labelled `label` on its arc. */
async function choose(wrapper: VueWrapper<any>, label: string) {
  await wrapper.find('.ip-mark').trigger('click')
  const way = wrapper.findAll('.ip-way').find(b => b.attributes('title') === label)
  expect(way, `no way "${label}" on the arc`).toBeTruthy()
  await way!.trigger('click')
  await flushPromises()
}

describe('Together — the plus offers what the page takes', () => {
  beforeEach(() => { sent.length = 0 })
  afterEach(() => {
    w?.unmount()
    w = null
    vi.restoreAllMocks()
  })

  it('offers upload and text, and no camera', async () => {
    const wrapper = await open()
    expect(wrapper.findComponent(IntakePlus).props('offers')).toEqual(['upload', 'text'])
    await wrapper.find('.ip-mark').trigger('click')
    const labels = wrapper.findAll('.ip-way').map(b => b.attributes('title'))
    expect(labels).toEqual([i18n.global.t('intake.upload'), i18n.global.t('intake.text')])
  })

  it('opens the picture dialog on "Upload"', async () => {
    const click = vi.spyOn(HTMLInputElement.prototype, 'click').mockImplementation(() => {})
    const wrapper = await open()
    await choose(wrapper, i18n.global.t('intake.upload'))
    expect(click).toHaveBeenCalledTimes(1)
    const input = click.mock.contexts[0] as HTMLInputElement
    expect(input.type).toBe('file')
    expect(input.accept).toBe('image/*')
    expect(wrapper.findAll('.memo-node')).toHaveLength(0)
  })

  it('lays an empty note of the room\'s own on the surface on "Text", with the caret in it', async () => {
    const click = vi.spyOn(HTMLInputElement.prototype, 'click').mockImplementation(() => {})
    const wrapper = await open()
    await choose(wrapper, i18n.global.t('intake.text'))
    expect(click).not.toHaveBeenCalled()
    const note = wrapper.find('.memo-node textarea.memo-write')
    expect(note.exists()).toBe(true)
    expect((note.element as HTMLTextAreaElement).value).toBe('')
    expect(document.activeElement).toBe(note.element)
    // A note of the room carries no attribution line; one Resona wrote does.
    expect(wrapper.find('.memo-node .memo-attr').exists()).toBe(false)
  })

  // Until 2026-11-24 a memo lay in a screen-space layer of its own: it did not
  // travel with the board, its height stopped at 560 px, and it had no back.
  it('lays the note as a content-adaptive stage card in .stage-deck with a provenance back', async () => {
    const wrapper = await open()
    await choose(wrapper, i18n.global.t('intake.text'))
    const card = wrapper.find('.stage-deck .memo-node')
    expect(card.exists()).toBe(true)
    expect(card.classes()).toContain('two')
    expect(card.find('.asm-resize').exists()).toBe(false)
    expect(card.find('.face.back').text()).toContain(i18n.global.t('resonaMemoCard.originMine'))
  })

  it('sends what was written on the note with the next turn', async () => {
    const wrapper = await open()
    await choose(wrapper, i18n.global.t('intake.text'))
    await wrapper.find('.memo-node textarea.memo-write').setValue('Unser Plan:  zwei   Bilder')
    const line = wrapper.find('textarea.write-line')
    await line.setValue('Was meinst du?')
    await line.trigger('keydown.enter')
    await flushPromises()
    await flushPromises()
    expect(sent.length).toBeGreaterThan(0)
    expect(sent[sent.length - 1].context.brought_items).toEqual([
      { kind: 'text', excerpt: 'Unser Plan: zwei Bilder' },
    ])
  })
})
