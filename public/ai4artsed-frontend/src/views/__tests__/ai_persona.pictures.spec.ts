/**
 * Contesting makes a new picture from pictures standing on the page.
 *
 * The machine is told which pictures stand there, by their runs, and names the
 * ones it works from in its marker. The page hands them to the run, which
 * writes the adaption to them itself (adapt_to_pictures).
 *
 * Nothing here reaches the server: the chat stream and the generation stream
 * are stand-ins.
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

let reply = ''
const asked: any[] = []

// Only the chat is a stand-in: the check of the picture reads its answer with
// the real parser of the same module.
vi.mock('@/lib/sseStream', async (importActual) => ({
  ...(await importActual<typeof import('@/lib/sseStream')>()),
  sseEvents: async function* (_url: string, body: any) {
    asked.push(body)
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

let count = 0
const made = async (params: any) => {
  const run_id = `run_${++count}_ab`
  return {
    status: 'success', run_id,
    media_output: { run_id, media_type: 'image', index: 0 },
    adapted_prompt: params.adapt_to_pictures ? 'written to the pictures' : undefined,
  }
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

let w: VueWrapper<any> | null = null

async function open() {
  setActivePinia(createPinia())
  vi.stubGlobal('fetch', vi.fn(async (input: any) => {
    const url = String(input)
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
  await line.setValue('Weiter.')
  await line.trigger('keydown.enter')
  await settled()
}

async function says(wrapper: VueWrapper<any>, text: string) {
  reply = text
  await ask(wrapper)
}

const sent = (r: any) => Object.fromEntries(
  Object.entries(r).filter(([k, v]) => v !== undefined && /^(output_config|prompt|input_image\d*|adapt_to_pictures)$/.test(k)))

describe('Contesting — a picture is made from pictures on the page', () => {
  beforeEach(() => {
    runs.length = 0
    asked.length = 0
    count = 0
    answer = made
  })
  afterEach(() => {
    w?.unmount()
    w = null
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('offers it only while a picture stands on the page, and lists the pictures by their runs', async () => {
    const wrapper = await open()
    await says(wrapper, 'Gut. [GENERATE: sd35_large | a teapot]')
    expect(asked[0].draft_context).not.toContain('flux3_multi')
    await says(wrapper, 'Nein.')
    expect(asked[1].draft_context).toContain('flux3_multi — ')
    expect(asked[1].draft_context).toContain('- run_1_ab — a teapot')
  })

  it('hands the named pictures to the run, in the order of the marker', async () => {
    const wrapper = await open()
    await says(wrapper, 'Gut. [GENERATE: sd35_large | a teapot] [GENERATE: flux2 | a cat]')
    await says(wrapper, 'Beide. [GENERATE: flux3_multi | run_2_ab, run_1_ab | the cat of image 1 drinks from image 2 | at night]')
    expect(sent(runs[2])).toEqual({
      output_config: 'flux3_multi',
      prompt: 'the cat of image 1 drinks from image 2 | at night',
      input_image1: 'run_2_ab',
      input_image2: 'run_1_ab',
      adapt_to_pictures: true,
    })
    // The marker is not read out, and the back tells the two texts apart.
    expect(wrapper.text()).not.toContain('run_2_ab, run_1_ab')
    expect(wrapper.text()).toContain('written to the pictures')
  })

  it('takes the newest picture where the marker names none', async () => {
    const wrapper = await open()
    await says(wrapper, 'Gut. [GENERATE: sd35_large | a teapot] [GENERATE: flux2 | a cat]')
    await says(wrapper, 'Weiter. [GENERATE: flux3_multi | the same cat in snow]')
    expect(sent(runs[2])).toEqual({
      output_config: 'flux3_multi', prompt: 'the same cat in snow',
      input_image1: 'run_2_ab', adapt_to_pictures: true,
    })
  })

  it('leaves every other marker as it is', async () => {
    const wrapper = await open()
    await says(wrapper, 'Gut. [GENERATE: heartmula_standard | run_1_ab | la la || pop]')
    expect(sent(runs[0])).toEqual({ output_config: 'heartmula_standard', prompt: 'run_1_ab | la la || pop' })
  })
})
