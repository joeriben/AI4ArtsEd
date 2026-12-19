/**
 * A 3D object made on Contesting is made from a picture, the order Together and
 * the Flow keep (resona.object3d.spec.ts says why). The chatbot asks for it
 * with a marker in its reply: first the picture, on a card of its own, then the
 * object from that picture.
 *
 * Nothing here reaches the server: the chat stream and the generation stream
 * are stand-ins, and fetch answers the upload and the check.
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

const PROMPT = 'a teapot with two spouts'
let reply = ''

// Only the chat is a stand-in: the check of the picture reads its answer with
// the real parser of the same module.
vi.mock('@/lib/sseStream', async (importActual) => ({
  ...(await importActual<typeof import('@/lib/sseStream')>()),
  sseEvents: async function* () {
    yield { type: 'done', reply, broke_off: null }
  },
}))

// The viewer draws with WebGL, which jsdom has not: the tag stands, undrawn.
vi.mock('@google/model-viewer', () => ({}))

const runs: any[] = []
let answer: (params: any) => Promise<any> = async () => ({ status: 'error' })

vi.mock('@/composables/useGenerationStream', async (importActual) => {
  const actual = await importActual<typeof import('@/composables/useGenerationStream')>()
  return {
    ...actual,
    useGenerationStream: () => ({
      ...actual.useGenerationStream(),
      executeWithStreaming: (params: any) => {
        runs.push(params)
        return answer(params)
      },
    }),
  }
})

import Persona from '../ai_persona.vue'

const picture = {
  status: 'success', run_id: 'run_pic',
  media_output: { run_id: 'run_pic', media_type: 'image', index: 0 },
}
const object = {
  status: 'success', run_id: 'run_obj',
  media_output: { run_id: 'run_obj', media_type: '3d', mesh_url: '/api/media/3d/run_obj' },
}
const made = async (params: any) => (params.output_config === 'hunyuan3d_text_to_3d' ? object : picture)

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

let w: VueWrapper<any> | null = null

async function open() {
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async (input: any) => {
    const url = String(input)
    if (url === '/api/media/image/run_pic/0') {
      return { ok: true, status: 200, blob: async () => new Blob(['png'], { type: 'image/png' }) } as unknown as Response
    }
    if (url.endsWith('/api/media/upload/image')) return json({ success: true, image_id: 'img-1', image_path: '/srv/uploads/img-1.png' })
    if (url.endsWith('/safety/quick')) return json({ safe: true })
    return json({})
  }))
  w = mount(Persona, { global: { plugins: [i18n] }, attachTo: document.body })
  await flushPromises()
  return w
}

/** The check is read off a real response body, which takes turns of the event loop. */
async function settled() {
  for (let i = 0; i < 12; i++) {
    await flushPromises()
    await new Promise(resolve => setTimeout(resolve, 0))
  }
}

async function ask(wrapper: VueWrapper<any>) {
  const line = wrapper.find('textarea')
  await line.setValue('Mach ein 3D-Objekt.')
  await line.trigger('keydown.enter')
  await settled()
}

describe('Contesting — a 3D object is made from a picture', () => {
  beforeEach(() => {
    runs.length = 0
    answer = made
  })
  afterEach(() => {
    w?.unmount()
    w = null
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('makes the picture from the same words, hands it to the 3D model and shows the object', async () => {
    reply = `Gut. [GENERATE: hunyuan3d_text_to_3d | ${PROMPT}]`
    const wrapper = await open()
    await ask(wrapper)
    expect(runs.map(r => [r.output_config, r.prompt, r.input_image])).toEqual([
      ['sd35_large', PROMPT, undefined],
      ['hunyuan3d_text_to_3d', PROMPT, '/srv/uploads/img-1.png'],
    ])
    expect(wrapper.find('model-viewer').attributes('src')).toBe('/api/media/3d/run_obj')
  })

  it('asks nothing of the 3D model where no picture came', async () => {
    reply = `Gut. [GENERATE: hunyuan3d_text_to_3d | ${PROMPT}]`
    answer = async () => ({ status: 'error' })
    const wrapper = await open()
    await ask(wrapper)
    expect(runs.map(r => r.output_config)).toEqual(['sd35_large'])
  })

  it('leaves every other medium as it is: one run, no picture before it', async () => {
    reply = `Gut. [GENERATE: ltx_video | ${PROMPT}]`
    const wrapper = await open()
    await ask(wrapper)
    expect(runs.map(r => [r.output_config, r.input_image])).toEqual([['ltx_video', undefined]])
  })
})
