/**
 * The loader of a layer's content (lib/layerPiece.ts): a window from before
 * a build reloads once at the layer's address; on the page that reload
 * opens, a piece still missing is given up; and a mark lives one page load.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { defineComponent, h } from 'vue'

vi.mock('../../router', () => ({ STALE_CHUNK: /dynamically imported module/i }))

const missing = () => Promise.reject(new Error('Failed to fetch dynamically imported module: /assets/AdminView-x.js'))
const there = () => Promise.resolve(defineComponent({ render: () => h('p', 'piece') }))

let assign: ReturnType<typeof vi.fn>
let gaveUp: ReturnType<typeof vi.fn>
const realLocation = window.location

/** A page load: the module reads its marks anew. */
async function pageLoad() {
  vi.resetModules()
  return (await import('../layerPiece')).layerPiece
}

/** The piece inside a page, as App.vue holds it; a piece given up goes to
 *  the error handler of the app. */
function host(piece: ReturnType<Awaited<ReturnType<typeof pageLoad>>>) {
  return mount(defineComponent({ render: () => h(piece) }), {
    global: { config: { errorHandler: gaveUp } },
  })
}

beforeEach(() => {
  sessionStorage.clear()
  assign = vi.fn()
  gaveUp = vi.fn()
  Object.defineProperty(window, 'location', { configurable: true, value: { ...realLocation, assign } })
  vi.spyOn(console, 'error').mockImplementation(() => {})
  vi.spyOn(console, 'warn').mockImplementation(() => {})
})

afterEach(() => {
  Object.defineProperty(window, 'location', { configurable: true, value: realLocation })
  vi.restoreAllMocks()
})

describe('layerPiece', () => {
  it('reloads once at the address, and gives the piece up on the page the reload opens', async () => {
    host((await pageLoad())(missing, '/admin'))
    await flushPromises()
    expect(assign).toHaveBeenCalledWith('/admin')
    expect(gaveUp).not.toHaveBeenCalled()

    const reloaded = await pageLoad()
    expect(sessionStorage.getItem('layer-reload:/admin')).toBeNull()
    host(reloaded(missing, '/admin'))
    await flushPromises()
    expect(assign).toHaveBeenCalledTimes(1)
    expect(gaveUp).toHaveBeenCalledTimes(1)
  })

  it('reloads again for a later build once the piece has loaded', async () => {
    sessionStorage.setItem('layer-reload:/admin', '1')
    const layerPiece = await pageLoad()
    const wrapper = host(layerPiece(there, '/admin'))
    await flushPromises()
    expect(wrapper.text()).toBe('piece')
    host(layerPiece(missing, '/admin'))
    await flushPromises()
    expect(assign).toHaveBeenCalledWith('/admin')
  })

  it('lets a mark live one page load only', async () => {
    sessionStorage.setItem('layer-reload:/admin', '1')
    await pageLoad()
    const later = await pageLoad()
    host(later(missing, '/admin'))
    await flushPromises()
    expect(assign).toHaveBeenCalledWith('/admin')
  })
})
