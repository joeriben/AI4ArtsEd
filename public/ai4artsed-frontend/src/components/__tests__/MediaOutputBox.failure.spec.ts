/**
 * A picture that does not arrive says so in its card.
 *
 * On 2026-12-01 the database pool of ai4artsed03 ran out under a class, the
 * image requests of the Model Comparison failed, and every card showed an
 * empty <img>: in a card only its 1 px border was left, a line across a dark
 * plate. The card now asks the address once more and shows the picture if it
 * comes, or a line with the cause where it does not.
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

function answer(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

beforeEach(() => {
  setActivePinia(createPinia())
  i18n.global.locale.value = 'en'
  vi.stubGlobal('URL', Object.assign(URL, {
    createObjectURL: vi.fn(() => 'blob:picture'),
    revokeObjectURL: vi.fn(),
  }))
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('a picture that the browser could not load', () => {
  it('stands after all when the second request brings it', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(new Blob(['png']), { status: 200 })))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('img.output-image').attributes('src')).toBe('blob:picture')
    expect(w.find('.image-failure').exists()).toBe(false)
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
    expect(line.startsWith('This picture did not arrive: ')).toBe(true)
    expect(line).not.toContain('safety_blocked')
    expect(w.find('img.output-image').exists()).toBe(false)
  })

  it('names status and answer of the server otherwise', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => answer(404, { error: 'Run run_x not found' })))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('.image-failure').text()).toBe('This picture did not arrive: HTTP 404: Run run_x not found')
  })

  it('says that the service did not answer when no answer came', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch') }))
    const w = card()
    await w.get('img.output-image').trigger('error')
    await flushPromises()

    expect(w.get('.image-failure').text()).toBe(
      `This picture did not arrive: ${i18n.global.t('generationError.causeUnreachable')}`,
    )
  })

  it('says the browser cannot show the file when the picture that came fails as well', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(new Blob(['not a png']), { status: 200 })))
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
