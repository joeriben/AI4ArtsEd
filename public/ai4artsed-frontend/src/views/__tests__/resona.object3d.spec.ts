/**
 * A 3D object offered on Together is made from a picture.
 *
 * The 3D model has no text path: it reads a picture. On 2026-12-15 every 3D offer
 * of Together ended in "No image provided for 3D generation", because the page
 * sent the model the words alone. The Flow has made the picture first since
 * 2026-08-12 (finishRun in x2x_flow.vue); these tests hold the same order here:
 * the picture, on a card of its own, then the object from that picture.
 *
 * Nothing here reaches the server: the chat stream and the generation stream
 * are stand-ins, and fetch answers the upload and the check.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'
import { useSafetyEventStore } from '@/stores/safetyEvent'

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
let offered: any[] = []

// Only the chat is a stand-in: the check of the picture reads its answer with
// the real parser of the same module.
vi.mock('@/lib/sseStream', async (importActual) => ({
  ...(await importActual<typeof import('@/lib/sseStream')>()),
  sseEvents: async function* () {
    yield {
      type: 'done', reply: 'Kommt.', thinking: null, context_used: false, run_id: null,
      generated_media: offered, generated_graphs: [], generated_compositions: [],
      evidence_violations: [], broke_off: null,
    }
  },
}))

vi.mock('@/composables/useCanvasRunStream', () => ({
  startCanvasRun: () => ({ done: new Promise(() => {}), runId: null, lastEventIndex: -1, cancel() {} }),
  fetchCanvasPartial: async () => null,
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

import Resona from '../resona.vue'

const picture = {
  status: 'success', run_id: 'run_pic',
  media_output: { run_id: 'run_pic', media_type: 'image', index: 0 },
}
const object = {
  status: 'success', run_id: 'run_obj',
  media_output: { run_id: 'run_obj', media_type: '3d', mesh_url: '/api/media/3d/run_obj' },
}
const made = async (params: any) => (params.output_config === 'trellis2_image_to_3d' ? object : picture)

let uploadAnswer: { body: unknown; status: number }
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
    if (url.endsWith('/api/media/upload/image')) return json(uploadAnswer.body, uploadAnswer.status)
    if (url.endsWith('/safety/quick')) return json({ safe: true })
    return json({})
  }))
  w = mount(Resona, { global: { plugins: [i18n] }, attachTo: document.body })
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
  const line = wrapper.find('textarea.write-line')
  await line.setValue('Mach daraus ein 3D-Objekt.')
  await line.trigger('keydown.enter')
  await settled()
}

describe('Together — a 3D object is made from a picture', () => {
  beforeEach(() => {
    runs.length = 0
    answer = made
    uploadAnswer = { body: { success: true, image_id: 'img-1', image_path: '/srv/uploads/img-1.png' }, status: 200 }
    offered = [{ config_id: 'trellis2_image_to_3d', prompt: PROMPT, motivation: null, intent_id: 'intent-3d' }]
  })
  afterEach(() => {
    w?.unmount()
    w = null
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('makes the picture from the same words and hands it to the 3D model', async () => {
    const wrapper = await open()
    await ask(wrapper)
    expect(runs.map(r => [r.output_config, r.prompt, r.input_image])).toEqual([
      ['sd35_large', PROMPT, undefined],
      ['trellis2_image_to_3d', PROMPT, '/srv/uploads/img-1.png'],
    ])
    // The object stands on its card as a model. Until 2026-12-15 the card was
    // never told where the mesh lies and said "3D model generated" over nothing.
    expect(wrapper.find('model-viewer').attributes('src')).toBe('/api/media/3d/run_obj')
  })

  it('asks nothing of the 3D model where no picture came', async () => {
    answer = async () => ({ status: 'error' })
    const wrapper = await open()
    await ask(wrapper)
    expect(runs.map(r => r.output_config)).toEqual(['sd35_large'])
  })

  it('stops at a refused picture and says so in the safety window', async () => {
    uploadAnswer = {
      body: {
        success: false, error: 'refused',
        safety_block: { checkpoint: 'intake', field: 'image', reason_key: 'image_content', reason: 'refused' },
      },
      status: 403,
    }
    const wrapper = await open()
    const reported = vi.spyOn(useSafetyEventStore(), 'reportBlock')
    await ask(wrapper)
    expect(runs.map(r => r.output_config)).toEqual(['sd35_large'])
    expect(reported).toHaveBeenCalledTimes(1)
    expect(reported.mock.calls[0]![0]?.reason_key).toBe('image_content')
  })

  it('makes no object once the conversation was left', async () => {
    let finish: (r: any) => void = () => {}
    answer = () => new Promise(resolve => { finish = resolve })
    const wrapper = await open()
    await ask(wrapper)
    expect(runs).toHaveLength(1)
    ;(wrapper.vm as any).$.setupState.clearBoardStateOnly()
    finish(picture)
    await settled()
    expect(runs.map(r => r.output_config)).toEqual(['sd35_large'])
  })

  it('leaves every other medium as it is: one run, no picture before it', async () => {
    offered = [{ config_id: 'ltx_video', prompt: PROMPT, motivation: null, intent_id: 'intent-v' }]
    const wrapper = await open()
    await ask(wrapper)
    expect(runs.map(r => [r.output_config, r.input_image])).toEqual([['ltx_video', undefined]])
  })
})
