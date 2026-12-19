/**
 * Together makes a new picture from pictures of the conversation.
 *
 * generate_media names the pictures in image_refs; the page hands them to the
 * run as they are, by run or by upload, and the run writes the adaption to them
 * itself (adapt_to_pictures). A picture sent with a message and a medium pulled
 * back onto the table keep a name a later turn can use.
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

const UPLOAD = '0f0e0d0c-1111-4222-8333-444455556666'
const asked: any[] = []
let offered: any[] = []

// Only the chat is a stand-in: the check of the picture reads its answer with
// the real parser of the same module.
vi.mock('@/lib/sseStream', async (importActual) => ({
  ...(await importActual<typeof import('@/lib/sseStream')>()),
  sseEvents: async function* (_url: string, body: any) {
    asked.push(body)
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

const made = async () => ({
  status: 'success', run_id: 'run_new',
  media_output: { run_id: 'run_new', media_type: 'image', index: 0 },
  adapted_prompt: 'written to the pictures',
})

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

let w: VueWrapper<any> | null = null

async function open() {
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async (input: any) => {
    const url = String(input)
    if (url.endsWith('/api/media/upload/image')) return json({ success: true, image_id: UPLOAD, image_path: `/srv/uploads/${UPLOAD}.png` })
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
  await line.setValue('Mach daraus eine Bronze.')
  await line.trigger('keydown.enter')
  await settled()
}

describe('Together — a picture is made from pictures of the conversation', () => {
  beforeEach(() => {
    runs.length = 0
    asked.length = 0
    answer = made
    offered = []
  })
  afterEach(() => {
    w?.unmount()
    w = null
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('hands the named pictures to the run and shows both texts on the back', async () => {
    offered = [{
      config_id: 'flux3_multi', prompt: 'the cat as a bronze', motivation: null,
      intent_id: 'intent-1', image_refs: ['run_cat', UPLOAD],
    }]
    const wrapper = await open()
    await ask(wrapper)
    expect(runs).toHaveLength(1)
    expect(runs[0]).toMatchObject({
      output_config: 'flux3_multi', prompt: 'the cat as a bronze',
      input_image1: 'run_cat', input_image2: UPLOAD, adapt_to_pictures: true,
    })
    expect(wrapper.text()).toContain('the cat as a bronze')
    expect(wrapper.text()).toContain('written to the pictures')
  })

  it('sends a run from words alone as before', async () => {
    offered = [{ config_id: 'flux3', prompt: 'a cat', motivation: null, intent_id: 'intent-2' }]
    const wrapper = await open()
    await ask(wrapper)
    expect(runs[0].adapt_to_pictures).toBeUndefined()
    expect(runs[0].input_image1).toBeUndefined()
  })

  it('keeps the name of a picture sent with an earlier message', async () => {
    const wrapper = await open()
    const input = wrapper.find('input[type="file"]')
    Object.defineProperty(input.element, 'files', {
      value: [new File(['jpg'], 'cat.jpg', { type: 'image/jpeg' })], configurable: true,
    })
    await input.trigger('change')
    await settled()
    await ask(wrapper)
    expect(asked[0].image_path).toBe(`/srv/uploads/${UPLOAD}.png`)
    expect(asked[0].context.sent_pictures).toEqual([UPLOAD])
    await ask(wrapper)
    expect(asked[1].image_path).toBeUndefined()
    expect(asked[1].context.sent_pictures).toEqual([UPLOAD])
  })
})
