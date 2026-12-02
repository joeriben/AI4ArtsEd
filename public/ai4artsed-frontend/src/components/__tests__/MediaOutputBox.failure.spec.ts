/**
 * When loading a picture fails, its card states the failure and its cause.
 *
 * On 2026-12-01 the database pool of ai4artsed03 ran out under a class, the
 * image requests of the Model Comparison failed, and every card showed an
 * empty <img>: in a card only its 1 px border was left, a line across a dark
 * plate. The card now loads the address again (UCD-615 Stage 3: up to three
 * loads while the server answers 503, a line while it loads) and shows the
 * picture if the load brings one, or a line with the cause where it does not.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import i18n from '@/i18n'

vi.mock('@google/model-viewer', () => ({}))

import MediaOutputBox from '../MediaOutputBox.vue'

const URL_OF_RUN = '/api/media/image/run_x/0'

function card() {
  return mount(MediaOutputBox, {
    props: { outputImage: URL_OF_RUN, mediaType: 'image', frame: 'card', actions: 'none', isExecuting: false, progress: 0 },
    global: { plugins: [i18n] },
  })
}

function answer(status: number, body: unknown, headers: Record<string, string> = {}) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...headers } })
}

/* The body is a string: Node's Response does not read jsdom's Blob and would
   send the text "[object Blob]" instead. */
function picture(bytes = 'png', type = 'image/png') {
  return new Response(bytes, { status: 200, headers: { 'Content-Type': type } })
}

/** A fetch that answers only when its signal aborts it. */
function silentFetch() {
  return vi.fn((_: string, init?: RequestInit) => new Promise<Response>((_resolve, reject) => {
    init?.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')))
  }))
}

const FAILED = 'The browser could not load the image: '

beforeEach(() => {
  setActivePinia(createPinia())
  i18n.global.locale.value = 'en'
  vi.stubGlobal('URL', Object.assign(URL, {
    createObjectURL: vi.fn(() => 'blob:picture'),
    revokeObjectURL: vi.fn(),
  }))
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('a picture that the browser could not load', () => {
  it('stands after all when the second request brings it', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => picture()))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('img.output-image').attributes('src')).toBe('blob:picture')
    expect(w.find('.image-failure').exists()).toBe(false)
    expect(w.find('.image-loading').exists()).toBe(false)
  })

  it('says that it loads while the second request runs', async () => {
    let bring: (res: Response) => void = () => {}
    vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>((resolve) => { bring = resolve })))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('.image-loading').text()).toBe(i18n.global.t('mediaOutput.loadingImage'))
    expect(w.find('img.output-image').exists()).toBe(false)
    expect(w.find('.image-failure').exists()).toBe(false)

    bring(picture())
    await flushPromises()
    expect(w.find('.image-loading').exists()).toBe(false)
    expect(w.get('img.output-image').attributes('src')).toBe('blob:picture')
  })

  it('hands the picture that is shown to a click', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => picture()))
    const w = card()
    await w.get('img.output-image').trigger('click')
    expect(w.emitted('image-click')?.[0]).toEqual([URL_OF_RUN])

    await w.get('img.output-image').trigger('error')
    await flushPromises()
    await w.get('img.output-image').trigger('click')
    expect(w.emitted('image-click')?.[1]).toEqual(['blob:picture'])
  })

  it('loads again after 1 s and 2 s while the server answers 503', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] })
    const fetch = vi.fn()
      .mockResolvedValueOnce(answer(503, { error: 'busy' }))
      .mockResolvedValueOnce(answer(503, { error: 'busy' }))
      .mockResolvedValueOnce(picture())
    vi.stubGlobal('fetch', fetch)
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()
    expect(fetch).toHaveBeenCalledTimes(1)
    expect(w.find('.image-loading').exists()).toBe(true)

    await vi.advanceTimersByTimeAsync(999)
    expect(fetch).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()
    expect(fetch).toHaveBeenCalledTimes(2)

    await vi.advanceTimersByTimeAsync(1999)
    expect(fetch).toHaveBeenCalledTimes(2)
    expect(w.find('.image-loading').exists()).toBe(true)
    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()
    expect(fetch).toHaveBeenCalledTimes(3)

    expect(w.get('img.output-image').attributes('src')).toBe('blob:picture')
    expect(w.find('.image-loading').exists()).toBe(false)
  })

  it('waits as long as Retry-After says, held to 250..3000 ms', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] })
    const fetch = vi.fn()
      .mockResolvedValueOnce(answer(503, { error: 'busy' }, { 'Retry-After': '0' }))
      .mockResolvedValueOnce(answer(503, { error: 'busy' }, { 'Retry-After': '120' }))
      .mockResolvedValueOnce(picture())
    vi.stubGlobal('fetch', fetch)
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    await vi.advanceTimersByTimeAsync(249)
    expect(fetch).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()
    expect(fetch).toHaveBeenCalledTimes(2)

    await vi.advanceTimersByTimeAsync(2999)
    expect(fetch).toHaveBeenCalledTimes(2)
    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()
    expect(fetch).toHaveBeenCalledTimes(3)
    expect(w.get('img.output-image').attributes('src')).toBe('blob:picture')
  })

  it('states the 503 after the third load answers it as well', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] })
    const fetch = vi.fn(async () => answer(503, { error: 'busy' }))
    vi.stubGlobal('fetch', fetch)
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()
    await vi.advanceTimersByTimeAsync(1000)
    await flushPromises()
    await vi.advanceTimersByTimeAsync(2000)
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(3)
    expect(w.get('.image-failure').text()).toBe(`${FAILED}HTTP 503: busy`)
    expect(w.find('.image-loading').exists()).toBe(false)
  })

  it('gives a load up after 15 s', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] })
    vi.stubGlobal('fetch', silentFetch())
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()
    await vi.advanceTimersByTimeAsync(14_999)
    expect(w.find('.image-loading').exists()).toBe(true)
    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()

    expect(w.get('.image-failure').text()).toBe(`${FAILED}${i18n.global.t('generationError.causeUnreachable')}`)
  })

  it('stops loading when the card goes', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] })
    const fetch = vi.fn(async () => answer(503, { error: 'busy' }))
    vi.stubGlobal('fetch', fetch)
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()
    w.unmount()
    await vi.advanceTimersByTimeAsync(5000)
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(1)
  })

  it('says the browser cannot display an answer that is not an image', async () => {
    const fetch = vi.fn(async () => picture('<!doctype html>', 'text/html'))
    vi.stubGlobal('fetch', fetch)
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(1)
    expect(w.get('.image-failure').text()).toBe(i18n.global.t('mediaOutput.imageUnreadable'))
    expect(URL.createObjectURL).not.toHaveBeenCalled()
  })

  it('says the browser cannot display an empty file', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => picture('')))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('.image-failure').text()).toBe(i18n.global.t('mediaOutput.imageUnreadable'))
  })

  it('says the refusal in the platform sentence when the server withheld it', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => answer(403, {
      error: 'safety_blocked',
      detail: 'unchecked',
      safety_block: { checkpoint: 'result', reason_key: 'image_unchecked', word: 'unchecked', field: 'image' },
    })))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    const line = w.get('.image-failure').text()
    expect(line.startsWith(FAILED)).toBe(true)
    expect(line).not.toContain('safety_blocked')
    expect(w.find('img.output-image').exists()).toBe(false)
  })

  it('names status and answer of the server otherwise', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => answer(404, { error: 'Run run_x not found' })))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('.image-failure').text()).toBe(`${FAILED}HTTP 404: Run run_x not found`)
  })

  it('says that the service did not answer when no answer came', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch') }))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('.image-failure').text()).toBe(
      `${FAILED}${i18n.global.t('generationError.causeUnreachable')}`,
    )
  })

  it('says the browser cannot display the loaded file when it fails in the <img> as well', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => picture('not a png')))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('.image-failure').text()).toBe(i18n.global.t('mediaOutput.imageUnreadable'))
  })

  it('starts afresh for the next picture', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => answer(404, { error: 'gone' })))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()
    expect(w.find('.image-failure').exists()).toBe(true)

    await w.setProps({ outputImage: '/api/media/image/run_y/0' })
    expect(w.find('.image-failure').exists()).toBe(false)
    expect(w.get('img.output-image').attributes('src')).toBe('/api/media/image/run_y/0')
  })
})
