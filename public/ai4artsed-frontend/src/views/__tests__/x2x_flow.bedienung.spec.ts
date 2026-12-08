/**
 * Four operating details of the flow page, as a user meets them (operating
 * concept of 2026-11-20).
 *
 * - The inference station of the run panel: while the run waits in the queue,
 *   the queue position is its main line and the model with its figures its
 *   note; once the run has left the queue the model is the main line again.
 * - A LoRA in the circle that the chosen model does not load: greyed (`unused`),
 *   with its "?", a hover that names the models it works with, no settings on
 *   a click, and still removable. A LoRA the run loads, and a LoRA outside the
 *   circle, have none of that.
 * - The hovers of the medium glyphs, of the LoRA sign and of the sign beside
 *   the plus.
 *
 * The page is mounted whole, with the register of LoRAs answered through the
 * mocked `axios.get` and every other request answered empty. The run's state
 * (queue position, stage, model) is set on the page's own refs, which the SSE
 * stream would otherwise write.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import axios from 'axios'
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

class NoStream {
  addEventListener() {}
  removeEventListener() {}
  close() {}
}

/**
 * The page's own axios instance (model availability) goes through XHR; this
 * one fails at once, so no request leaves the test, not even to localhost.
 */
class NoXHR {
  readyState = 0
  status = 0
  responseText = ''
  upload = { addEventListener() {} }
  onerror: ((e: unknown) => void) | null = null
  open() {}
  setRequestHeader() {}
  getAllResponseHeaders() {
    return ''
  }
  addEventListener() {}
  abort() {}
  send() {
    setTimeout(() => this.onerror?.(new Event('error')), 0)
  }
}

function answer(input: unknown): Response {
  // No account: the board is the tab's, laid from the keys each test sets
  // (composables/useFlowBoardStore.ts).
  if (String(input).includes('/api/flow/board')) {
    return { ok: false, status: 401, json: () => Promise.resolve({ error: 'no_owner' }) } as unknown as Response
  }
  const body = String(input).includes('/pipeline_configs_with_properties') ? { configs: [] } : {}
  return {
    ok: true,
    status: 200,
    headers: { get: () => 'application/json' },
    json: () => Promise.resolve(body),
    text: () => Promise.resolve(JSON.stringify(body)),
  } as unknown as Response
}

/** The register: two adapters, one under SD 3.5 Large, one under Flux 2. */
function row(file: string, name: string, base_configs: string[]) {
  return {
    id: file,
    file,
    name,
    trigger: name,
    base_configs,
    owner_id: null,
    course_id: null,
    visibility: 'platform',
    present: true,
  }
}
const REGISTER = [
  row('solarization.safetensors', 'solarization', ['sd35_large']),
  row('cyanotype.safetensors', 'cyanotype', ['flux2']),
]

/**
 * The circle, pinned where the page would otherwise derive it from the
 * layout; a disc lies in it when its centre (x + 72, y + 72) does.
 */
const ZONE = { x: 640, y: 270, r: 240 }
function tile(id: string, file: string, name: string, baseConfigs: string[], x: number, y: number) {
  return { id, file, name, trigger: name, baseConfigs, strength: 80, x, y }
}
const TILES = [
  // In the circle, entered first: its model is the one the automatic picks.
  tile('l1', 'solarization.safetensors', 'solarization', ['sd35_large'], 568, 198),
  // In the circle, under another model.
  tile('l2', 'cyanotype.safetensors', 'cyanotype', ['flux2'], 600, 230),
  // Outside the circle, under another model.
  tile('l3', 'cyanotype.safetensors', 'cyanotype', ['flux2'], 1700, 900),
]

function pointer(type: string, x: number, y: number, buttons = 1) {
  return new PointerEvent(type, {
    bubbles: true,
    cancelable: true,
    clientX: x,
    clientY: y,
    pointerId: 1,
    pointerType: 'mouse',
    isPrimary: true,
    button: 0,
    buttons,
  })
}
/** A click as a mouse makes it: press, release, click, without a move. */
function press(el: Element) {
  el.dispatchEvent(pointer('pointerdown', 100, 100))
  window.dispatchEvent(pointer('pointerup', 100, 100, 0))
  el.dispatchEvent(
    new MouseEvent('click', { bubbles: true, cancelable: true, clientX: 100, clientY: 100, detail: 1 })
  )
}

const NOT_USABLE_FLUX = 'Not usable with the chosen model. Usable with: Flux 2'

let w: VueWrapper<any>
let localeBefore: string

beforeEach(async () => {
  setActivePinia(createPinia())
  localeBefore = i18n.global.locale.value
  ;(i18n.global.locale as any).value = 'en'
  sessionStorage.clear()
  sessionStorage.setItem('t2i_zone', JSON.stringify(ZONE))
  sessionStorage.setItem('t2i_loras', JSON.stringify(TILES))
  vi.stubGlobal('fetch', vi.fn(async (input: unknown) => answer(input)))
  vi.stubGlobal('EventSource', NoStream)
  vi.stubGlobal('XMLHttpRequest', NoXHR)
  vi.spyOn(axios, 'get').mockImplementation(async (url: string) =>
    String(url).includes('/api/loras') ? ({ data: { loras: REGISTER } } as any) : ({ data: {} } as any)
  )
  w = mount(X2X, { global: { plugins: [i18n] }, attachTo: document.body })
  await flushPromises()
})

afterEach(() => {
  w?.unmount()
  sessionStorage.clear()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  ;(i18n.global.locale as any).value = localeBefore
})

const tiles = () => w.findAll('.pb.lora-tile')

// The card of the platform (`InfoCard`, on the body) after the pointer has
// rested 350 ms on a sign.
async function cardAt(el: { trigger: (e: string) => Promise<void> }): Promise<string[]> {
  await el.trigger('pointerenter')
  await new Promise((r) => setTimeout(r, 400))
  await flushPromises()
  const lines = [...document.body.querySelectorAll('.info-card .sign-head, .info-card .sign-text')].map(
    (n) => n.textContent ?? ''
  )
  await el.trigger('pointerleave')
  await new Promise((r) => setTimeout(r, 250))
  return lines
}

describe('the inference station while the run waits in the queue', () => {
  const make = () => {
    const st = w.findAll('.gr-st').find((s) => s.find('.gr-k').text() === 'inference')
    expect(st, 'the inference station is drawn').toBeTruthy()
    return st!
  }

  it('carries the position in its main line and the model in its note, and the model again once the queue is behind it', async () => {
    w.vm.modelMeta = { display_name: 'SD 3.5 Large', seed: 7, cfg: 4.5, steps: 25 }
    w.vm.currentStage = 'stage4'
    w.vm.generationProgress = 0
    w.vm.queuePosition = 2
    await flushPromises()

    expect(make().find('.gr-v').text()).toBe('queue position: 2')
    const note = make().find('.gr-n')
    expect(note.exists()).toBe(true)
    expect(note.text()).toContain('SD 3.5 Large')
    expect(note.text()).toContain('7')
    expect(note.text()).not.toContain('queue position')

    w.vm.queuePosition = 0
    await flushPromises()
    const main = make().find('.gr-v').text()
    expect(main).toContain('SD 3.5 Large')
    expect(main).not.toContain('queue position')
    expect(make().find('.gr-n').text()).toBe('0%')
  })

  it('names the queue position in its main line before stage 4 has started too', async () => {
    w.vm.currentStage = 'stage3'
    w.vm.queuePosition = 3
    await flushPromises()
    expect(make().find('.gr-v').text()).toBe('queue position: 3')
    // The model that will run, by the config of the next run.
    expect(make().find('.gr-n').text()).toBe('Stable Diffusion')
  })
})

describe('a LoRA the chosen model does not load', () => {
  it('runs the next picture under the model of the first LoRA in the circle', () => {
    expect(tiles().length).toBe(3)
    expect(w.vm.runConfigId).toBe('sd35_large')
  })

  it('is greyed, keeps its "?", and the card names the models it works with', async () => {
    const l2 = tiles()[1]!
    expect(l2.classes()).toContain('unused')
    const q = l2.find('.asm-surplus.pb-surplus')
    expect(q.exists()).toBe(true)
    expect(q.text()).toBe('?')
    expect(await cardAt(l2)).toEqual([NOT_USABLE_FLUX])
  })

  it('does not open its settings on a click', async () => {
    press(tiles()[1]!.element)
    await flushPromises()
    expect(document.body.querySelectorAll('.lora-edit').length).toBe(0)
  })

  it('is removed by its remove button', async () => {
    await tiles()[1]!.find('.pb-del').trigger('click')
    await flushPromises()
    expect(tiles().length).toBe(2)
    expect(w.vm.loraTiles.map((l: { id: string }) => l.id)).toEqual(['l1', 'l3'])
  })

  it('becomes unusable when another model is picked by hand, and says which one carries it', async () => {
    w.vm.manualMedium = 'image'
    w.vm.manualModel = 'flux2'
    await flushPromises()
    expect(w.vm.runConfigId).toBe('flux2')
    const l1 = tiles()[0]!
    expect(l1.classes()).toContain('unused')
    expect(await cardAt(l1)).toEqual(['Not usable with the chosen model. Usable with: Stable Diffusion'])
    // and the one under Flux 2 is the one that goes with the run now
    expect(tiles()[1]!.classes()).not.toContain('unused')
  })
})

describe('a LoRA the run loads', () => {
  it('is not greyed, has no "?" and no title, and opens its settings on a click', async () => {
    const l1 = tiles()[0]!
    expect(l1.classes()).not.toContain('unused')
    expect(l1.find('.asm-surplus').exists()).toBe(false)
    expect(await cardAt(l1)).toEqual([])
    press(l1.element)
    await flushPromises()
    expect(document.body.querySelectorAll('.lora-edit').length).toBe(1)
  })
})

describe('a LoRA outside the circle', () => {
  it('is never greyed and has no "?", whatever model it is under', async () => {
    const l3 = tiles()[2]!
    expect(l3.classes()).not.toContain('unused')
    expect(l3.find('.asm-surplus').exists()).toBe(false)
    expect(await cardAt(l3)).toEqual([])
  })
})

describe('the hovers', () => {
  it('give every medium glyph but text its name and the hold, and text its bare name', async () => {
    const out: string[][] = []
    for (const g of w.findAll('.cr-media .g')) out.push(await cardAt(g))
    expect(out).toEqual([
      ['image', 'Hold: choose model'],
      ['video', 'Hold: choose model'],
      ['sound', 'Hold: choose model'],
      ['3d', 'Hold: choose model'],
      ['Code', 'Hold: choose model'],
      ['text'],
    ])
  }, 15000)

  it('explain the LoRA sign and the sign beside the plus', async () => {
    expect(await cardAt(w.find('.lorag'))).toEqual(['LoRA', 'an additional small model that changes the output'])
    expect(await cardAt(w.find('.persp'))).toEqual(['instructions by which the prompt is changed'])
  })
})
