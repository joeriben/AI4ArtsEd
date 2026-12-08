/**
 * The medium of the Flow page is settled before the press from what lies in
 * the ring (since 2026-11-22): a LoRA or a photography perspective makes the run
 * a picture, a p5.js perspective code, and a film scene in the prompt is then
 * what the picture shows. With nothing of that in the ring, the written words
 * decide.
 *
 * Only what lies in the ring goes into a run at all (UCD-489, 2026-11-23): an
 * empty ring reads nothing, whatever lies on the table around it.
 *
 * The page is mounted whole. The board, the ring, its LoRA discs and its
 * perspectives are laid out in session storage before the mount, as a visit
 * leaves them; the register of LoRAs answers through the mocked `axios.get`,
 * the configs route through the mocked `fetch`, every other request empty.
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

/** The page's own axios instance goes through XHR; this one fails at once. */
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

/** Two perspectives, in the fields the configs route sends. */
function config(id: string, properties: string[], defaultOutput: string) {
  return {
    id,
    name: { en: id },
    description: { en: '' },
    short_description: { en: '' },
    properties,
    pipeline: 'text_transformation',
    media_preferences: { default_output: defaultOutput, supported_types: [defaultOutput] },
  }
}
const CONFIGS = [
  config('analog_photography_1970s', ['technical_imaging'], 'image'),
  config('p5js_simplifier', ['aesthetics'], 'code'),
  config('poetry_basho', ['poetry'], 'image'),
]

function answer(input: unknown): Response {
  // No account: the board is the tab's, laid from the keys each test sets
  // (composables/useFlowBoardStore.ts).
  if (String(input).includes('/api/flow/board')) {
    return { ok: false, status: 401, json: () => Promise.resolve({ error: 'no_owner' }) } as unknown as Response
  }
  const body = String(input).includes('/pipeline_configs_with_properties') ? { configs: CONFIGS } : {}
  return {
    ok: true,
    status: 200,
    headers: { get: () => 'application/json' },
    json: () => Promise.resolve(body),
    text: () => Promise.resolve(JSON.stringify(body)),
  } as unknown as Response
}

const REGISTER = [
  {
    id: 'solarization.safetensors',
    file: 'solarization.safetensors',
    name: 'solarization',
    trigger: 'solarization',
    base_configs: ['sd35_large'],
    owner_id: null,
    course_id: null,
    visibility: 'platform',
    present: true,
  },
]

/** The ring, and a disc in it: its centre (x + 72, y + 72) lies in the ring. */
const ZONE = { x: 640, y: 270, r: 240 }
const FILM = 'A scene from a film: two riders cross a river at dawn.'
const TEXT = { id: 'a1', kind: 'text', text: FILM, x: 560, y: 230, w: 160, h: 80 }
const LORA = {
  id: 'l1',
  file: 'solarization.safetensors',
  name: 'solarization',
  trigger: 'solarization',
  baseConfigs: ['sd35_large'],
  strength: 80,
  x: 568,
  y: 198,
}
/** A video and a sound the platform made, each with its run, centred in the ring. */
const VIDEO = { id: 'v1', kind: 'video', src: '/api/media/video/run_v1', runId: 'run_v1', x: 500, y: 185, w: 280, h: 170 }
const SOUND = { id: 's1', kind: 'audio', src: '/api/media/audio/run_s1', runId: 'run_s1', x: 510, y: 168, w: 260, h: 204 }
/** The same prompt, a picture and a document card, each centred at (1080, 270) or below: outside the ring. */
const TEXT_OUTSIDE = { ...TEXT, id: 'a2', x: 1000 }
const IMAGE_OUTSIDE = {
  id: 'i1',
  kind: 'image',
  src: '/api/media/image/run_i1',
  path: '/uploads/run_i1.png',
  runId: 'run_i1',
  x: 985,
  y: 195,
  w: 190,
  h: 150,
}
const STRIP_OUTSIDE = { x: 980, y: 400, w: 200, h: 100 }
const STRIP_INSIDE = { x: 540, y: 220, w: 200, h: 100 }
function sceneDocument(docId: string, profile: string) {
  return { docId, title: docId, profile, sections: [], glossary: [], withheld: 0, meta: {} }
}
function perspective(configId: string) {
  return { id: 'p1', configId, configName: configId, context: 'context', previewId: configId, x: 568, y: 198 }
}

let w: VueWrapper<any>
let localeBefore: string

async function lay(board: { loras?: unknown[]; perspectives?: unknown[]; items?: unknown[] }) {
  sessionStorage.setItem('t2i_zone', JSON.stringify(ZONE))
  sessionStorage.setItem('t2i_assemblage', JSON.stringify(board.items ?? [TEXT]))
  if (board.loras) sessionStorage.setItem('t2i_loras', JSON.stringify(board.loras))
  if (board.perspectives) sessionStorage.setItem('t2i_perspectives2', JSON.stringify(board.perspectives))
  w = mount(X2X, { global: { plugins: [i18n] }, attachTo: document.body })
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  localeBefore = i18n.global.locale.value
  ;(i18n.global.locale as any).value = 'en'
  sessionStorage.clear()
  vi.stubGlobal('fetch', vi.fn(async (input: unknown) => answer(input)))
  vi.stubGlobal('EventSource', NoStream)
  vi.stubGlobal('XMLHttpRequest', NoXHR)
  vi.spyOn(axios, 'get').mockImplementation(async (url: string) =>
    String(url).includes('/api/loras') ? ({ data: { loras: REGISTER } } as any) : ({ data: {} } as any)
  )
})

afterEach(() => {
  w?.unmount()
  sessionStorage.clear()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  ;(i18n.global.locale as any).value = localeBefore
})

describe('a film scene in the ring', () => {
  it('heads for a video when nothing else in the ring carries a medium', async () => {
    await lay({})
    expect(w.vm.activeMedium).toBe('video')
  })

  it('stays a picture under the LoRA model when a LoRA lies in the ring', async () => {
    await lay({ loras: [LORA] })
    expect(w.vm.activeMedium).toBe('image')
    expect(w.vm.runConfigId).toBe('sd35_large')
  })

  it('stays a picture when a photography perspective lies in the ring', async () => {
    await lay({ perspectives: [perspective('analog_photography_1970s')] })
    expect(w.vm.activeMedium).toBe('image')
  })

  it('becomes code when a p5.js perspective lies in the ring', async () => {
    await lay({ perspectives: [perspective('p5js_simplifier')] })
    expect(w.vm.activeMedium).toBe('code')
    expect(w.vm.runConfigId).toBe('p5js_code')
  })

  it('heads for a video beside a perspective that carries no medium', async () => {
    await lay({ perspectives: [perspective('poetry_basho')] })
    expect(w.vm.activeMedium).toBe('video')
  })
})

describe('a video and a sound in the ring', () => {
  it('heads for a video and names no model: the press lays the sound under the video', async () => {
    await lay({ items: [VIDEO, SOUND] })
    expect(w.vm.activeMedium).toBe('video')
    expect(w.vm.composition).toEqual({
      op: 'video_plus_audio',
      ready: { video: 'run_v1', audio: 'run_s1' },
      generate: null,
    })
    expect(w.vm.createLabel).toBe('')
    expect(w.vm.routeUnavailable).toBe(false)
  })

  it('stays a video beside a written prompt, a LoRA and a photography perspective', async () => {
    await lay({
      items: [TEXT, VIDEO, SOUND],
      loras: [LORA],
      perspectives: [perspective('analog_photography_1970s')],
    })
    expect(w.vm.activeMedium).toBe('video')
    expect(w.vm.composition?.generate).toBeNull()
    expect(w.vm.carriedLoras).toEqual([])
    expect(w.vm.createLabel).toBe('')
  })

  it('leaves the medium to the LoRA when the sound lies there without a video', async () => {
    await lay({ items: [TEXT, SOUND], loras: [LORA] })
    expect(w.vm.activeMedium).toBe('image')
    expect(w.vm.createLabel).toBe('Stable Diffusion')
  })
})

describe('an empty ring', () => {
  it('reads nothing of what lies outside it, and the press stays off', async () => {
    await lay({ items: [TEXT_OUTSIDE, IMAGE_OUTSIDE] })
    w.vm.standSceneStrip(sceneDocument('d1', 'A report on river crossings.'), STRIP_OUTSIDE)
    await flushPromises()

    expect(w.vm.zoneArmed).toBe(false)
    expect(w.vm.effCombinedText).toBe('')
    expect(w.vm.effDocStrips).toEqual([])
    expect(w.vm.readCount).toBe(0)
    // No lens either: it reads what lies in the ring.
    expect(w.vm.readableInZone).toBe(false)
    expect(w.vm.canRun).toBe(false)
  })

  it('reads a prompt once it is carried into the ring, and nothing that stays outside', async () => {
    await lay({ items: [TEXT_OUTSIDE, IMAGE_OUTSIDE] })
    w.vm.standSceneStrip(sceneDocument('d1', 'A report on river crossings.'), STRIP_OUTSIDE)
    expect(w.vm.canRun).toBe(false)

    const prompt = w.vm.items.find((i: { id: string }) => i.id === 'a2')
    prompt.x = TEXT.x
    prompt.y = TEXT.y
    await flushPromises()

    expect(w.vm.zoneArmed).toBe(true)
    expect(w.vm.effWrittenText).toBe(FILM)
    expect(w.vm.effCombinedText).toBe(FILM)
    expect(w.vm.readCount).toBe(0)
    expect(w.vm.canRun).toBe(true)
  })

  it('reads a document card in the ring and passes over the one beside it', async () => {
    await lay({ items: [TEXT_OUTSIDE] })
    w.vm.standSceneStrip(sceneDocument('d1', 'A report on river crossings.'), STRIP_OUTSIDE)
    w.vm.standSceneStrip(sceneDocument('d2', 'Notes on a dawn light.'), STRIP_INSIDE)
    await flushPromises()

    expect(w.vm.effDocStrips.map((s: { doc: { docId: string } }) => s.doc.docId)).toEqual(['d2'])
    expect(w.vm.effCombinedText).toBe('Notes on a dawn light.')
    expect(w.vm.canRun).toBe(true)
  })
})
