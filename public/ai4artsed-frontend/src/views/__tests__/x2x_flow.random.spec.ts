/**
 * A random perspective on the Flow table: every run draws its stance.
 *
 * The server draws (devserver/tests/test_context_pool.py) and says in the
 * `stage_start` event which stance it was. What the page owes is held here: it
 * sends no text for such a disc, shows after the run what ran, writes that into
 * the run's record and onto the card, asks again at the next press, and makes a
 * fixed perspective of it as soon as somebody writes on it. Until 2026-12-22 the
 * pick drew once, the text lay in the disc, and every run went under it while
 * the disc still said "Random Art Form".
 *
 * Nothing here reaches a server: `fetch` and `EventSource` are stand-ins.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import X2X from '../x2x_flow.vue'

class NoWatcher {
  observe() {}
  unobserve() {}
  disconnect() {}
}
const browser = globalThis as any
browser.ResizeObserver ??= NoWatcher
browser.IntersectionObserver ??= NoWatcher
browser.requestAnimationFrame ??= (cb: (t: number) => void) =>
  setTimeout(() => cb(0), 0) as unknown as number
browser.cancelAnimationFrame ??= (id: number) => clearTimeout(id as never)
browser.matchMedia ??= () => ({
  matches: false,
  media: '',
  addEventListener() {},
  removeEventListener() {},
  addListener() {},
  removeListener() {},
})
browser.scrollTo ??= () => {}

const NOH = { name: { en: 'Noh theatre', de: 'N\u014d-Theater' }, context: 'You take the stance of Noh theatre.' }
const TANGO = { name: { en: 'Tango', de: 'Tango' }, context: 'You take the stance of a tango singer.' }

/** What the server draws, run by run. */
let draws: unknown[] = []
/** What the interceptions and the adaptions write, one after another. */
let writes: string[] = []
let adapts: string[] = []
const generated = () => opened.filter((u) => u.pathname.endsWith('/pipeline/generation'))
const asked = () => opened.filter((u) => u.pathname.endsWith('/pipeline/interception'))
const opened: URL[] = []
class StandInEventSource {
  private listeners: Record<string, ((ev: any) => void)[]> = {}
  onerror: (() => void) | null = null
  constructor(url: string) {
    opened.push(new URL(url, 'http://localhost'))
    setTimeout(() => {
      if (url.includes('/pipeline/generation')) {
        this.emit('error', { message: 'no card in this test' })
        return
      }
      const drawn = draws.shift()
      this.emit('stage_start', { stage: 2, model: 'm', ...(drawn ? { drawn } : {}) })
      this.emit('chunk', { text_chunk: writes.shift() ?? 'written under a stance' })
      this.emit('complete', {})
    }, 0)
  }
  addEventListener(name: string, fn: (ev: any) => void) {
    ;(this.listeners[name] ||= []).push(fn)
  }
  removeEventListener() {}
  emit(name: string, data: unknown) {
    for (const fn of this.listeners[name] || []) fn({ data: JSON.stringify(data) })
  }
  close() {}
}

function answer(input: unknown): Response {
  if (String(input).includes('/api/flow/board')) {
    return { ok: false, status: 401, json: () => Promise.resolve({ error: 'no_owner' }) } as unknown as Response
  }
  const url = String(input)
  let body: unknown = {}
  if (url.includes('/pipeline_configs_with_properties')) body = { configs: [] }
  if (url.includes('/pipeline/optimize')) body = { success: true, optimized_prompt: adapts.shift() ?? 'adapted' }
  return {
    ok: true,
    status: 200,
    headers: { get: () => 'application/json' },
    json: () => Promise.resolve(body),
    text: () => Promise.resolve(JSON.stringify(body)),
  } as unknown as Response
}

const PICK = {
  configId: 'random_artform',
  context: 'a stance the chooser drew for other surfaces',
  configName: 'Capoeira',
  pool: 'Random Art Form',
}

let w: VueWrapper<any>
let vm: any
const disc = () => w.find('.pb:not(.lora-tile)')
const nameOnDisc = () => disc().text().replace(/\u00ad/g, '')
const drawsAnew = () => disc().find('.pbub-glyph svg').exists()

/** The picked disc, laid into the zone. */
async function intoTheZone() {
  vm.onPresetSelected({ ...PICK })
  await flushPromises()
  const b = vm.bubbles[0]
  b.x = vm.zone.x - 72
  b.y = vm.zone.y - 72
  await flushPromises()
  expect(vm.zoneChain.length).toBe(1)
  return b
}
async function interception(born: unknown = null) {
  const token = vm.beginRun()
  await vm.runInterception('a house', token, false, born)
  await flushPromises()
}

beforeEach(async () => {
  i18n.global.locale.value = 'en'
  setActivePinia(createPinia())
  sessionStorage.clear()
  draws = []
  writes = []
  adapts = []
  opened.length = 0
  vi.stubGlobal('fetch', vi.fn(async (input: unknown) => answer(input)))
  vi.stubGlobal('EventSource', StandInEventSource)
  w = mount(X2X, { global: { plugins: [i18n] }, attachTo: document.body })
  vm = w.vm
  await flushPromises()
})
afterEach(() => {
  w?.unmount()
  vi.unstubAllGlobals()
})

describe('a random perspective on the table', () => {
  it('is laid down undrawn, with the die, and opens no editor', async () => {
    vm.onPresetSelected({ ...PICK })
    await flushPromises()
    expect(nameOnDisc()).toContain('Random Art Form')
    expect(drawsAnew()).toBe(true)
    expect(vm.bubbles[0].context).toBe('')
    expect(vm.perspEdit).toBeNull()
  })

  it('sends no text, and is called what the run drew, each run anew', async () => {
    await intoTheZone()
    draws = [NOH, TANGO]
    await interception()
    expect(opened[0]!.searchParams.get('schema')).toBe('random_artform')
    expect(opened[0]!.searchParams.get('context_prompt')).toBe('')
    expect(opened[0]!.searchParams.get('user_language')).toBe('en')
    expect(nameOnDisc()).toContain('Noh theatre')
    expect(drawsAnew()).toBe(true)
    await interception()
    expect(opened[1]!.searchParams.get('context_prompt')).toBe('')
    expect(nameOnDisc()).toContain('Tango')
  })

  it('writes the stance that ran into what the run was started with', async () => {
    await intoTheZone()
    const born = vm.originNow()
    expect(born).toMatchObject({ preset: 'Random Art Form', presetId: 'random_artform', context: '' })
    draws = [NOH]
    await interception(born)
    expect(born).toMatchObject({ preset: 'Noh theatre', presetId: 'random_artform', context: NOH.context })
  })

  it('does not hand the last stance to the next run', async () => {
    await intoTheZone()
    draws = [NOH]
    await interception()
    expect(vm.originNow()).toMatchObject({ preset: 'Random Art Form', context: '' })
  })

  it('shows the drawn text in its editor, and is fixed once somebody writes on it', async () => {
    const b = await intoTheZone()
    draws = [NOH]
    await interception()
    vm.openPerspEdit(b)
    await flushPromises()
    const field = w.find<HTMLTextAreaElement>('.pe-text')
    expect(field.element.value).toBe(NOH.context)
    // reading changes nothing
    expect(drawsAnew()).toBe(true)

    await field.setValue(NOH.context + ' Slowly.')
    expect(drawsAnew()).toBe(false)
    expect(nameOnDisc()).toContain('Noh theatre')
    expect(vm.bubbles[0]).toMatchObject({
      configId: 'user_defined',
      previewId: 'user_defined',
      context: NOH.context + ' Slowly.',
    })
    expect(field.element.value).toBe(NOH.context + ' Slowly.')

    await interception()
    expect(opened[1]!.searchParams.get('schema')).toBe('user_defined')
    expect(opened[1]!.searchParams.get('context_prompt')).toBe(NOH.context + ' Slowly.')
    expect(nameOnDisc()).toContain('Noh theatre')
  })

  it('says in the empty editor that every run draws', async () => {
    const b = await intoTheZone()
    vm.openPerspEdit(b)
    await flushPromises()
    const field = w.find<HTMLTextAreaElement>('.pe-text')
    expect(field.element.value).toBe('')
    expect(field.attributes('placeholder')).toBe('Every run draws a new stance.')
  })

  it('leaves a fixed one alone when a random or a blank one is picked again', async () => {
    const b = await intoTheZone()
    draws = [NOH]
    await interception()
    vm.openPerspEdit(b)
    await flushPromises()
    await w.find('.pe-text').setValue('mine')

    vm.onPresetSelected({ ...PICK })
    vm.onPresetSelected({ configId: 'user_defined', context: '', configName: 'Your Call!' })
    await flushPromises()
    expect(vm.bubbles.map((x: any) => [x.configName, x.context, !!x.draws])).toEqual([
      ['Noh theatre', 'mine', false],
      ['Random Art Form', '', true],
      ['Your Call!', '', false],
    ])
    // the same random one again is the one that lies there
    vm.onPresetSelected({ ...PICK })
    expect(vm.bubbles.length).toBe(3)
  })
})

/** A press of the start sign, through to the model. */
async function press() {
  const before = generated().length
  await vm.runGenerate()
  await flushPromises()
  expect(generated().length).toBe(before + 1)
  return Object.fromEntries(generated()[before]!.searchParams)
}
/** A text card in the middle of the ring. */
function write(text: string) {
  const card = vm.addText(vm.zone.x - 125, vm.zone.y - 60)
  card.text = text
  return card
}
const intoRing = (b: any) => Object.assign(b, { x: vm.zone.x - 72, y: vm.zone.y + 60 })
const outOfRing = (b: any) => Object.assign(b, { x: vm.zone.x + 2000, y: vm.zone.y })

describe('a whole run under a random perspective', () => {
  it('sends the stance that ran with the picture', async () => {
    write('a house')
    vm.onPresetSelected({ ...PICK })
    intoRing(vm.bubbles[0])
    await flushPromises()
    draws = [NOH]
    const sent = await press()
    expect(sent).toMatchObject({ context_prompt: NOH.context, interception_config: 'random_artform' })
  })

  it('leaves the memory of another ring alone', async () => {
    write('a house')
    vm.onPresetSelected({ configId: 'bauhaus', context: 'Form follows function.', configName: 'Bauhaus' })
    vm.onPresetSelected({ ...PICK })
    const [bauhaus, random] = vm.bubbles
    outOfRing(random)
    intoRing(bauhaus)
    await flushPromises()
    writes = ['bauhaus text', 'noh text']
    adapts = ['bauhaus prompt', 'noh prompt']
    draws = [null, NOH]
    expect((await press()).prompt).toBe('bauhaus prompt')
    // The text boxes of the run fall outside; the ring holds what it held.
    outOfRing(bauhaus)
    intoRing(random)
    await flushPromises()
    expect((await press()).prompt).toBe('noh prompt')
    outOfRing(random)
    intoRing(bauhaus)
    await flushPromises()
    expect((await press()).prompt).toBe('bauhaus prompt')
    expect(asked().length).toBe(2)
  })

  it('draws at every press', async () => {
    write('a house')
    vm.onPresetSelected({ ...PICK })
    intoRing(vm.bubbles[0])
    await flushPromises()
    draws = [NOH, TANGO]
    await press()
    expect((await press()).context_prompt).toBe(TANGO.context)
    expect(asked().length).toBe(2)
  })

  it('names what a box was written under, when a run is taken up from it', async () => {
    const card = write('a house')
    vm.onPresetSelected({ ...PICK })
    intoRing(vm.bubbles[0])
    await flushPromises()
    draws = [NOH, TANGO]
    await press()
    const box = vm.items.find((i: any) => i.station === 'interception')
    await press()
    expect(nameOnDisc()).toContain('Tango')
    // The words are taken out, the box of the FIRST run goes in.
    outOfRing(card)
    Object.assign(box, { x: vm.zone.x - 125, y: vm.zone.y - 100 })
    await flushPromises()
    const sent = await press()
    expect(asked().length).toBe(2)
    expect(sent).toMatchObject({ context_prompt: NOH.context, interception_config: 'random_artform' })
  })

  it('records a text written over the disc before its turn came', async () => {
    write('a house')
    vm.onPresetSelected({ ...PICK })
    const b = vm.bubbles[0]
    intoRing(b)
    await flushPromises()
    draws = [NOH]
    await press()
    const born = vm.originNow()
    vm.openPerspEdit(b)
    await flushPromises()
    await w.find('.pe-text').setValue('mine')
    await interception(born)
    expect(born).toMatchObject({ preset: 'Noh theatre', presetId: 'user_defined', context: 'mine' })
  })
})

describe('the disc between fixed and random', () => {
  it('loses the name of the stance with its text', async () => {
    const b = await intoTheZone()
    draws = [NOH]
    await interception()
    vm.openPerspEdit(b)
    await flushPromises()
    await w.find('.pe-text').setValue('')
    expect(nameOnDisc()).toContain('Perspective')
    expect(vm.originNow().preset).toBe('Perspective')
    await w.find('.pe-text').setValue('mine')
    expect(nameOnDisc()).toContain('Noh theatre')
  })

  it('is the same disc when the kept stance is picked from the chooser', async () => {
    const b = await intoTheZone()
    draws = [NOH]
    await interception()
    vm.openPerspEdit(b)
    vm.kept.keep = async () => ({ id: 7, style_key: 'custom:7', name: 'Noh theatre' })
    await vm.keepCurrent()
    await flushPromises()
    vm.onPresetSelected({ configId: 'custom:7', context: NOH.context, configName: 'Noh theatre', promptId: 7 })
    expect(vm.bubbles.length).toBe(1)
    expect(drawsAnew()).toBe(false)
  })

  it('turns a disc from before into one that draws, its text kept in view', async () => {
    await vm.applyBoardRecord({
      v: 1, items: [], loras: [], zone: null, strips: [], runOrdinal: 0, lastChain: null, seed: null,
      bubbles: [{ id: 'p1', configId: 'random_artform', previewId: 'random_artform',
                  configName: 'Random Art Form', context: 'an old draw', x: 0, y: 0 }],
    })
    await flushPromises()
    expect(drawsAnew()).toBe(true)
    expect(nameOnDisc()).toContain('Random Art Form')
    vm.openPerspEdit(vm.bubbles[0])
    await flushPromises()
    expect((w.find('.pe-text').element as HTMLTextAreaElement).value).toBe('an old draw')
    vm.onPresetSelected({ ...PICK })
    expect(vm.bubbles.length).toBe(1)
  })
})

describe('a given perspective', () => {
  it('says nothing of the language of the surface, as before', async () => {
    vm.onPresetSelected({ configId: 'bauhaus', context: 'Form follows function.', configName: 'Bauhaus' })
    intoRing(vm.bubbles[0])
    await flushPromises()
    await interception()
    expect(asked()[0]!.searchParams.has('user_language')).toBe(false)
  })

  it('goes with its text and wears no die', async () => {
    vm.onPresetSelected({ configId: 'bauhaus', context: 'Form follows function.', configName: 'Bauhaus' })
    await flushPromises()
    expect(drawsAnew()).toBe(false)
    expect(vm.bubbles[0].context).toBe('Form follows function.')
    expect(vm.bubbles[0].draws).toBeUndefined()
  })
})
